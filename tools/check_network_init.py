"""Exercise network setup, shutdown and IPX under bounded guest execution."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import pack, unpack

from unicorn import UC_HOOK_INTR

from bind_network_init import bind
from check_serial_init import BASE, DS, RAW, SIZE, STACK, STOP, put, reference_body
from differential import (Contract, Machine, Observation, Region, first_difference,
                          require_mutations_detected)
from le_fixups import read_le_fixups
from verify_c_leaf import verify_leaf_relocations


ENTRIES = {'init': 0x41542, 'stop': 0x4164f, 'ipx': 0x41694}
MEMORY = bytes(range(256)) * (0x191000 // 256)
ALLOCATED = 0x46e4
BAUD = (2400, 4800, 9600, 14400, 19200, 28800)


def cases():
    def case(name, entry='ipx', **overrides):
        values = dict(name=name, entry=entry, mode=5, players=1, settings=0xa3,
                      vector=0x12345678, present=255, error=0, socket=0x9abc,
                      priority=0xe3, address=bytes.fromhex('deadbeef010280fea35c'),
                      base=0x26450)
        values.update(overrides)
        return values

    return [
        case('online'), case('no_vector', vector=0), case('missing', present=0),
        case('busy', error=1), case('low_bytes', base=0x18000, socket=0x21,
                                    priority=0, address=bytes(range(10))),
        case('local', 'init', mode=0), case('initialize_ipx', 'init', mode=255),
        case('init_missing', 'init', present=254), case('init_busy', 'init', error=255),
        *(case(f'baud_{i}', 'init', mode=1 + i % 4, settings=0xf0 | i)
          for i in (*range(6), 15)),
        *(case(f'stop_{mode}_{players}', 'stop', mode=mode, players=players)
          for mode, players in ((5, 0), (255, -1), (0, 1), (1, 2), (4, 1), (5, 1), (255, 1))),
    ]


def initial(c):
    data = bytearray(MEMORY)
    put(data, 0x13ce0, c['players'], 2)
    put(data, 0x13cde, c['mode'] if c['entry'] == 'stop' else 42, 1)
    put(data, 0x13e64, c['socket'], 2)
    put(data, 0x18fe0c, c['priority'] if c['entry'] == 'ipx' else 0xface)
    put(data, 0x18fe28, 110)
    return data, bytearray(b'\xa5' * ALLOCATED)


def expected(c):
    data, low = initial(c)
    trace = []
    mode, sock, base = c['mode'], c['socket'], c['base']
    dx = sock if sock < 0x8000 else sock | 0xffff0000
    close = ('int', 0x7a, 0, 1, 0, dx)

    def result(status=0):
        regs = {'eax': status & 0xffffffff} if c['entry'] == 'ipx' else {}
        return Observation(regs, {'DS': bytes(data), 'low': bytes(low)}, tuple(trace))

    if c['entry'] == 'stop':
        if c['players'] > 0 and mode:
            trace.append(close if mode >= 5 else ('stop_serial',))
        return result()

    def finish(status):
        if c['entry'] == 'init':
            if status:
                trace.extend([('print', DS + (0x18cc if status == -1 else 0x18e2)),
                              ('exit', 0)])
            # The fixture's exit stub returns to exercise the remaining code.
            put(data, 0x13ce0, 1, 2)
        return result(status)

    if c['entry'] == 'init':
        data[0x13cde:0x13ce0] = bytes([mode, c['settings']])
        put(data, 0x19028a, 0, 2)
        data[0x18fd78:0x18fd98] = b'\xff' * 32
        data[0x186d48:0x186d88] = pack('<I', 0x7fffffff) * 16
        put(data, 0x18fe0c, c['priority'])
        trace.append(('crc',))
        if 1 <= mode <= 4:
            index = c['settings'] & 15
            speed = BAUD[index] if index < len(BAUD) else 110
            put(data, 0x18fe10, mode)
            put(data, 0x18fe28, speed)
            trace.append(('serial', mode, speed))
        if mode < 5:
            return finish(0)

    if not c['vector']:
        return finish(-1)
    trace.append(('int', 0x2f, 0x7a00, 0, 0, 0))
    if c['present'] != 255:
        return finish(-1)
    trace.append(('allocate', ALLOCATED))
    segment = base >> 4
    put(data, 0x18fdc0, base)
    put(data, 0x18fdec, segment)
    # Two ECB blocks, two headers, two payloads, scratch, callback, queue.
    for site, offset in ((0x18fde4, 0), (0x18fde0, 48), (0x18fdd4, 96),
                         (0x18fdac, 128), (0x18fda0, 160), (0x18fd98, 720),
                         (0x18fda4, 1280), (0x18fd9c, 1296), (0x18fdb0, 1376),
                         (0x18fdb8, 1760), (0x18fda8, 1762), (0x18fdb4, 1764)):
        put(data, site, base + offset)
    low[1376:1760] = data[0x13e66:0x13fe6]
    trace.extend([('copy', base + 1376, DS + 0x13e66, 384), close,
                  ('int', 0x7a, 255, 0, 0, dx)])
    if c['error']:
        return finish(-2)
    addr = c['address']
    trace.extend([('simulate', 0x7a, 0, 9, 0, 0, base + 1296, 0),
                  ('copy', DS + 0x18fdc4, base + 1296, 10)])
    low[1296:1306] = addr
    data[0x18fdc4:0x18fdd0] = addr + pack('<H', sock)
    peer = int.from_bytes(addr[6:8] + bytes([addr[8] ^ addr[9], c['priority']]), 'little')
    put(data, 0x18fe30, peer)
    trace.append(('connect', peer, DS + 0x18fdc4))
    for site, count in ((0x186d38, 16), (0x186e48, 16), (0x18f6d8, 32),
                        (0x18f6f8, 128), (0x186cb8, 128)):
        data[site:site + count] = bytes(count)
    low[1760:1764] = bytes(4)
    low[56] = 0
    low[96:126] = bytes(30)
    low[:48] = bytes(48)
    low[4:8] = pack('<HH', 1376, segment)
    low[10:12] = pack('<H', sock)
    low[34:48] = pack('<7H', 2, 96, segment, 30, 160, segment, 546)
    trace.append(('simulate', 0x7a, 0, 4, 0, 0, base, 0))
    return finish(0)


def exercise(body, c):
    entry = c['entry']
    saved = ('ebp', 'esi', 'ecx')
    if entry != 'init':
        saved += ('ebx', 'edx')
    if entry == 'stop':
        saved += ('edi',)
    contract = Contract(ENTRIES[entry], STOP, STACK, 4, preserved=saved,
                        results=('eax',) if entry == 'ipx' else (), wall_timeout_us=2000000)
    data, low = initial(c)
    # The separate UART fixture exercises the actual port I/O and its two
    # backwards branches. Here observe the call and arguments at that boundary.
    m = Machine(contract, body[:1324], [Region('DS', DS, len(data)),
                                      Region('low', c['base'], len(low))], code_address=BASE)
    m.write(DS, data)
    m.write(c['base'], low)
    m.write(0x1e8, pack('<I', c['vector']))

    def regs(*names):
        return tuple(m.register(name) for name in names)

    def interrupt(_cpu, number, _user):
        m.record('int', number, *regs('eax', 'ebx', 'ecx', 'edx'))
        if number == 0x2f:
            m.set_register('edi', 0x9876)
            m.set_register('eax', 0x7a00 | c['present'])
        elif number == 0x7a:
            m.set_register('eax', 0x12340000 | c['error'])
            for name in ('ebx', 'ecx', 'edx'):
                m.set_register(name, 0xaabbccdd)
        else:
            raise AssertionError(f'Unexpected interrupt {number:#x}')

    def allocate(cpu):
        cpu.record('allocate', cpu.register('eax'))
        return {'eax': c['base']}

    def copy(cpu):
        dst, src, count = regs('eax', 'edx', 'ebx')
        assert count in (10, 384)
        cpu.record('copy', dst, src, count)
        cpu.write(dst, cpu.read(src, count))
        return {'eax': dst, 'edx': 0xffffffff, 'ebx': 0xffffffff}

    def simulate(cpu):
        words = unpack('<3I', cpu.read(cpu.register('esp') + 4, 12))
        cpu.record('simulate', *regs('eax', 'edx', 'ebx', 'ecx'), *words)
        if cpu.register('ebx') == 9:
            cpu.write(words[1], c['address'])
        return dict(eax=0xdeadbeef, ebx=0x10203040, ecx=0x11223344, edx=0x55667788)

    def initialize_serial(cpu):
        cpu.record('serial', *(unpack('<I', cpu.read(DS + i, 4))[0] for i in (0x18fe10, 0x18fe28)))
        return {'eax': 0}

    m.stub(0x41a56, initialize_serial)
    m.stub(0x41cde, lambda cpu: cpu.record('stop_serial'))
    m.stub(0x42f1a, lambda cpu: cpu.record('crc'))
    m.stub(0x40bb4, lambda cpu: cpu.record('print', *unpack('<I', cpu.read(cpu.register('esp') + 4, 4))))
    m.stub(0x60353, lambda cpu: cpu.record('exit', cpu.register('eax')))
    m.stub(0x42fbb, allocate)
    m.stub(0x63245, copy)
    m.stub(0x42319, lambda cpu: cpu.record('connect', *regs('eax', 'edx')))
    m.add_code(0x42ffc, b'\xc2\x0c\x00')  # Three callee-popped arguments.
    m.stubs[0x42ffc] = simulate
    hook = m.cpu.hook_add(UC_HOOK_INTR, interrupt)
    try:
        return m.run(dict(eax=0x11880000 | c['mode'], ebx=0xffff0000 | c['priority'],
                          edx=0x43210000 | c['settings'], ecx=0x99887766, edi=0x76543210,
                          esi=0x11112222, ebp=0xcccccccc, eflags=0x202))
    finally:
        m.cpu.hook_del(hook)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe', type=Path, required=True)
    parser.add_argument('--build', type=Path, required=True)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    exe = args.exe.read_bytes()
    obj = (args.build / 'initnet.obj').read_bytes()
    reference = reference_body(exe)
    raw, data, code, calls = bind(obj)
    assert raw == exe[RAW:RAW + SIZE]
    verify_leaf_relocations(raw, data | code, read_le_fixups(exe)['pointers'], BASE, code_bindings=code)
    assert (len(data), len(code), len(calls)) == (147, 12, 18)
    candidate = bind(obj, loaded=True)[0]
    assert candidate == reference
    trials = {c['name']: c for c in cases()}
    for name, case in trials.items():
        want = expected(case)
        for source, body in (('original', reference), ('candidate', candidate)):
            diff = first_difference(want, exercise(body, case))
            assert not diff, f'{source} {name}: {diff}'
    mutations = []
    for name, case, site, original, changed in (
            ('wrong-priority-shift', 'online', 772, 24, 16),
            ('wrong-close-service', 'stop_5_1', 341, 1, 2),
            ('wrong-baud', 'baud_0', 147, 0x60, 0x61),
            ('wrong-driver-marker', 'missing', 406, 255, 0)):
        body = bytearray(reference)
        assert body[site] == original
        body[site] = changed
        mutations.append((name, bytes(body), trials[case]))
    detected = require_mutations_detected('network-init', reference, mutations, exercise)
    report = dict(fixture='network-init', status='PASS', inventory_eligible=False,
                  exact_verified=True, candidate_object_sha256=sha256(obj).hexdigest(),
                  candidate_bytes=SIZE, cases_passed=len(trials), cases=list(trials),
                  negative_controls_detected=detected)
    if args.output:
        args.output.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({k: v for k, v in report.items() if k != 'cases'}, indent=2))


if __name__ == '__main__':
    main()
