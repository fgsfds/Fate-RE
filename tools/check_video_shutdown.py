"""Check PIT writes, resource release, and the shared return in video shutdown."""
import argparse
from pathlib import Path
from struct import pack

from unicorn import UC_HOOK_INSN
from unicorn.x86_const import UC_X86_INS_OUT

from check_start_hook import DS, image
from differential import BehaviorMismatch, Contract, Machine, Region
from le_fixups import read_le_fixups
from verify_c_leaf import bind_leaf_details, verify_leaf_relocations


ENTRY, FINISH, SIZE = 0x4b390, 0x4abbe, 236
STACK, STOP = 0x3e0000, 0x3ff000
OFFSETS = {
    '_video_backend': 0x2891db, '_shutdown_art_handle': 0x1418b,
    '_translucency_table': 0x140be, '_art_tile_cache': 0x1401d,
    '_software_framebuffer': 0x13ff0, '_horizon_reciprocals': 0x286ac4,
    '_horizon_aspect': 0x286aec, '_palookup': 0x203ca0,
}
FUNCTIONS = {
    'shutdown_video_backend_': 0x4476c, 'shutdown_close_art_': 0x41503,
    'kfree_': 0x44791, 'finish_video_shutdown_': FINISH,
}
DATA = {k: DS + v for k, v in OFFSETS.items()}
BUFFERS = ('_translucency_table', '_art_tile_cache', '_software_framebuffer',
           '_horizon_reciprocals', '_horizon_aspect')
SAVED = ('ebx', 'ecx', 'edx', 'esi', 'edi', 'ebp')


def exercise(body, address, tail, backend, handle, mask, banks):
    contract = Contract(address, STOP, STACK, 4, preserved=SAVED, stack_scratch=32,
                        instruction_limit=5000)
    areas = [Region(k, DATA[k], 4) for k in BUFFERS]
    areas.append(Region('banks', DATA['_palookup'], 256 * 4))
    machine = Machine(contract, body, areas)
    machine.add_code(FINISH, tail)
    machine.write(DATA['_video_backend'], bytes([backend]))
    machine.write(DATA['_shutdown_art_handle'], pack('<i', handle))

    def output(_cpu, port, width, value, _user):
        machine.record('out', port, width, value)

    def release(m):
        m.record('free', m.register('eax'))
        return {'eax': 0xfee1dead}

    def close(m):
        m.record('close', m.register('eax'))
        return {'eax': 0xabcd0000}

    def stop_backend(m):
        m.record('backend')
        return {'eax': 0xabcd1234}

    machine.cpu.hook_add(UC_HOOK_INSN, output, None, 1, 0, UC_X86_INS_OUT)
    machine.stub(FUNCTIONS['kfree_'], release)
    machine.stub(FUNCTIONS['shutdown_close_art_'], close)
    machine.stub(FUNCTIONS['shutdown_video_backend_'], stop_backend)
    prefix = [('out', 0x43, 1, 0x36), ('out', 0x40, 1, 0xff), ('out', 0x40, 1, 0xff)]
    if backend == 1:
        prefix.append(('backend',))
    if handle != -1:
        prefix.append(('close', handle & 0xffffffff))
    releases = []
    for i, key in enumerate(BUFFERS):
        value = 0x100000 + 32 * i if mask & (1 << i) else 0
        machine.write(DATA[key], pack('<I', value))
        if value:
            releases.append(('free', value))
    values = [0x150000 + 64 * i if i in banks else 0 for i in range(256)]
    machine.write(DATA['_palookup'], pack('<256I', *values))
    releases.extend(('free', v) for v in values if v)

    initial = {k: 0xcccc0000 + i for i, k in enumerate(SAVED)}
    result = machine.run(initial)
    if result.calls != tuple(prefix + releases) or any(any(v) for v in result.memory.values()):
        raise BehaviorMismatch('Unexpected PIT, backend, file, buffer or palette cleanup')
    machine.calls.clear()
    if machine.run(initial).calls != tuple(prefix):
        raise BehaviorMismatch('Repeated shutdown released an allocation twice')


def check(exe, obj):
    mapped = image(exe)
    original = bytes(mapped[ENTRY:ENTRY + SIZE])
    tail = bytes(mapped[FINISH:FINISH + 7])
    if tail != bytes.fromhex('5d5f5e5a595bc3'):
        raise ValueError('Unexpected register restore')
    raw, refs = bind_leaf_details(obj, 'shutdown_video_engine_', OFFSETS, address=ENTRY, functions=FUNCTIONS)
    start = ENTRY + 0x25600
    if raw != exe[start:start + SIZE] or len(refs) != 14:
        raise ValueError('Unexpected shutdown code or fixups')
    verify_leaf_relocations(raw, refs, read_le_fixups(exe)['pointers'], ENTRY)
    cases = [(0, -1, 0, ()), (1, 0, 0x1f, range(256)), (2, 27, 0x15, (0, 42, 255)),
             (255, -2, 0x0a, (1, 254))]
    placements = [(original, ENTRY)]
    for address in (ENTRY, 0x350000):
        code, _ = bind_leaf_details(obj, 'shutdown_video_engine_', DATA, address=address, functions=FUNCTIONS)
        if address == ENTRY and code != original:
            raise ValueError('Unexpected loaded shutdown code')
        placements.append((code, address))
    for code, address in placements:
        for case in cases:
            exercise(code, address, tail, *case)

    # Wrong port, missing second byte, inverted branches, stale pointer, zero loop limit.
    for offset, replacement in ((0x0c, 0x42), (0x1c, 0x90), (0x27, 0x74),
                                (0x37, 0x75), (0x54, 0x05), (0xe2, 0)):
        damaged = bytearray(original)
        damaged[offset] = replacement
        try:
            exercise(bytes(damaged), ENTRY, tail, *cases[1])
        except BehaviorMismatch:
            continue
        raise AssertionError(f'Accepted mutation at {offset:#x}')
    print('PASS: video shutdown, 12 call pairs, 256 palette banks, 14 LE fields, 6 negatives')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    check(args.executable.read_bytes(), args.object.read_bytes())
