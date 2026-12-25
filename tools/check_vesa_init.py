"""Verify the VBE mode probe, selection, page tables and shared return."""
import argparse
from dataclasses import dataclass
from pathlib import Path
from struct import pack, pack_into, unpack

from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from unicorn import UC_HOOK_CODE

from check_runtime_copy_interiors import mutate_code, mutate_external
from check_start_hook import image
from differential import Contract, Machine, Region
from le_fixups import read_le_fixups
from verify_c_leaf import (
    DATA_OFFSETS, FUNCTION_ADDRESSES, LEAVES, bind_leaf_details, parsed_leaf_object,
    verify_leaf_relocations,
)

NAME = 'initialize_vesa_mode_'
ENTRY, LENGTH, RETURN = 0x43d0c, 0x42b, 0x50347
DATA, STACK, STOP = 0x80000, 0xe000, 0x3ff000
BIOS_LIST, SERVICE_TABLE = 0x71012, 0x71334
SOFTWARE, MAPPED, VIDEO = 0x352000, 0x380000, 0xe1000000


def address(name):
    return DATA + DATA_OFFSETS['_' + name]


def bind(obj, entry=ENTRY, *, loaded=False, offsets=DATA_OFFSETS, control=False):
    targets = {key: value + DATA for key, value in offsets.items()} if loaded else offsets
    return bind_leaf_details(obj, 'split_' + NAME if control else NAME,
                             targets, address=entry, functions=FUNCTION_ADDRESSES)


def verify(executable, obj, group, pointers, offsets=DATA_OFFSETS):
    control, sites = bind(obj, offsets=offsets, control=True)
    code, refs = bind(group, offsets=offsets)
    verify_leaf_relocations(code, refs, pointers, ENTRY)
    raw = ENTRY + 0x25600
    if (len(refs) != 59 or len(code) != LENGTH + 5 or code != executable[raw:raw + LENGTH + 5]
            or sites != refs or code[:LENGTH] != control):
        raise ValueError('VESA mode code, shared jump or LE count differs')
    jump = code[LENGTH:]
    if jump[:1] != b'\xe9' or ENTRY + LENGTH + 5 + unpack('<i', jump[1:])[0] != RETURN:
        raise ValueError('Unexpected VESA return target')
    # Both former C spans must still be present, including the old inline
    # multiply and flag load that Watcom now generates from expressions.
    for start, size in ((0xb2, 27), (0x37b, 38)):
        if code[start:start + size] != executable[raw + start:raw + start + size]:
            raise ValueError('VESA predecessor bytes changed')
    private = parsed_leaf_object(obj)[0][1]['data'][LENGTH:]
    scanner, _ = bind_leaf_details(group, 'ceilspritescan_', DATA_OFFSETS,
                                  address=FUNCTION_ADDRESSES['ceilspritescan_'], functions=FUNCTION_ADDRESSES)
    if (len(private) != 6 or private != scanner[-6:] or
            private != executable[RETURN + 0x25600:RETURN + 0x25606]):
        raise ValueError('Private and shared register restores differ')
    return private


@dataclass(frozen=True)
class Mode:
    width: int = 640
    height: int = 480
    pages: int = 2
    bank: int = 64
    linear: bool = False
    cached: bool = False
    interface: bool = True
    failure: str = ''


def exercise(loaded, entry, body, case, visited):
    # Use a low stack so the runtime div routine can save and reload ES
    # under Unicorn's default segment descriptors.
    contract = Contract(entry, STOP, STACK, cleanup=4, stack_scratch=384,
                        preserved=('ebx', 'ecx', 'esi', 'edi', 'ebp'))
    regions = [Region(name, address(name), size) for name, size in (
        ('vesa_probe_attempted', 1), ('vesa_pm_set_window', 8),
        ('vesa_controller_info', 512), ('vesa_mode_list', 32),
        ('linear_page_addresses', 256), ('page_offsets', 256), ('framebuffer', 6),
        ('skip_bank_switch', 4), ('bank_shift', 4), ('video_pitch', 4),
        ('linear_framebuffer_enabled', 4), ('video_width', 4), ('video_height', 4),
        ('display_page_bytes', 4), ('draw_page_address', 4), ('video_page_count', 4),
        ('use_software_framebuffer', 4))]
    machine = Machine(contract, body, regions)
    machine.add_code(RETURN, loaded[RETURN:RETURN + 6])
    machine.cpu.hook_add(UC_HOOK_CODE, lambda cpu, pc, size, _: visited.add(pc - entry),
                         begin=entry, end=entry+len(body)-1)
    for name in ('strncpy_', 'strncmp_', 'query_vesa_mode_', 'div_'):
        raw, size = LEAVES[name]
        pos = raw - 0x25600
        machine.add_code(pos, loaded[pos:pos + size])
    for name in ('vesa_request_signature', 'vesa_reply_signature'):
        start = address(name)
        machine.write(start, loaded[start:start + 5])

    # Each rejected candidate tests a different filter. The final word
    # terminates the list or names the first matching mode.
    modes = list(range(0x100, 0x107))
    if case.failure == 'missing':
        modes.pop()
    if case.failure == 'empty':
        modes.clear()
    mode_list = pack('<' + 'H' * (len(modes) + 1), *modes, 0xffff)
    machine.write(BIOS_LIST, mode_list)
    machine.write(SERVICE_TABLE, pack('<hh', -6, 94))
    machine.write(address('software_framebuffer'), pack('<I', SOFTWARE))
    machine.write(address('mapped_video_base'), pack('<I', MAPPED))
    machine.write(address('bank_shift'), pack('<I', 0x55))
    machine.write(address('vesa_pm_set_window'), pack('<II', 7, 11))
    if case.cached:
        machine.write(address('vesa_probe_attempted'), b'\x01')
        machine.write(address('vesa_mode_list'), mode_list)
    pitch = case.width + 16

    def info(m):
        regs, dst, size = (m.register(r) for r in ('eax', 'edx', 'ebx'))
        ax, _, mode = unpack('<3H', m.read(regs, 6))
        if ax == 0x4f00:
            assert not case.cached and dst == address('vesa_controller_info') and size == 512
            assert m.read(dst, 4) == b'VBE2'
            m.record('probe')
            m.write(dst, b'FAIL' if case.failure == 'signature' else b'VESA')
            m.write(dst + 14, pack('<I', 0x71000012))
            ok = case.failure != 'status'
        else:
            assert ax == 0x4f01 and size == 256 and mode in modes
            m.record('query', mode)
            record = bytearray(256)
            flags = 1 | (0x80 if case.linear else 0)
            pack_into('<H2xH', record, 0, flags, case.bank)
            pack_into('<hhh', record, 16, pitch, case.width + (mode == 0x104),
                      case.height + (mode == 0x105))
            record[24], record[25], record[27] = 1 + (mode == 0x103), 8 + (mode == 0x102), 4 + (mode == 0x101)
            record[29] = case.pages - 1
            pack_into('<I', record, 40, VIDEO)
            m.write(dst, record)
            ok = mode != 0x100
        m.write(regs, pack('<H', 0x4f if ok else 0x014f))
        return {'eax': 0xabab, 'ebx': 0x7887, 'edx': 0xcdcd}

    def interrupt(m):
        regs = m.register('edx')
        assert m.register('eax') == 0x10 and regs == m.register('ebx')
        ax, bx, cx, dx = unpack('<4H', m.read(regs, 8))
        if ax == 0x4f02:
            m.record('set', bx)
        else:
            assert (ax, bx, cx, dx) == (0x4f0a, 0, 0, 0)
            m.record('interface')
            m.write(regs + 10, pack('<H', 0x334))
            m.write(m.register('ecx'), pack('<H', 0x7100))
        m.write(regs, pack('<H', 0x4f if case.interface else 0x14f))
        return {'eax': 0x4f, 'ebx': 0xabab, 'edx': 0xcdcd}

    def display(m):
        fmt = unpack('<I', m.read(m.register('esp') + 4, 4))[0]
        if fmt == address('vesa_not_supported_message'):
            m.record('unsupported')
        else:
            assert fmt == address('vesa_mode_not_found_message')
            m.record('missing', *unpack('<II', m.read(m.register('esp') + 8, 8)))

    def mapping(m):
        m.record('map', m.register('eax'))
        return {'eax': 0x12340, 'edx': 0x4f}

    for name, callback in (
        ('get_vesa_mode_info_', info), ('dpmi_real_mode_interrupt_', interrupt),
        ('dpmi_real_mode_far_call_', interrupt), ('map_video_memory_', mapping),
        ('printf_', display), ('exit_', lambda m: m.record('exit', m.register('eax'))),
    ):
        machine.stub(FUNCTION_ADDRESSES[name], callback)

    result = machine.run(dict(eax=case.width, edx=case.height, ebx=0x11111111,
                              ecx=0x22222222, esi=0x33333333, edi=0x44444444, ebp=0x55555555))
    calls = [] if case.cached else [('probe',)]
    assert result.memory['vesa_probe_attempted'] == b'\x01'
    if case.failure in ('status', 'signature'):
        assert result.calls == tuple(calls + [('unsupported',)])
        assert result.memory['video_width'] == bytes(4)
        return result
    assert result.memory['vesa_mode_list'].startswith(mode_list)
    assert result.memory['video_width'] == pack('<I', case.width)
    assert result.memory['video_height'] == pack('<I', case.height)
    calls.extend(('query', mode) for mode in modes)
    if case.failure in ('empty', 'missing'):
        assert result.calls == tuple(calls + [('missing', case.width, case.height), ('exit', 0)])
        return result
    calls.extend([('set', 0x4106 if case.linear else 0x106), ('interface',)])
    if case.linear:
        calls.append(('map', VIDEO))
    assert result.calls == tuple(calls)
    count = min(64, case.pages) if case.linear else 1
    direct = (case.width, case.height) == (320, 200) and case.pages >= 2
    software = count == 1 if case.linear else not direct
    size = 0x10000 if direct and not case.linear else case.height * pitch
    draw = MAPPED if case.linear else (SOFTWARE if software else 0xa0000)
    shift = {64 >> i: i for i in range(7)}.get(case.bank, 0x55)
    for name, value in (
        ('video_pitch', pitch), ('video_page_count', count), ('display_page_bytes', size),
        ('draw_page_address', draw), ('use_software_framebuffer', software),
        ('skip_bank_switch', software), ('linear_framebuffer_enabled', case.linear),
        ('bank_shift', 0x55 if case.linear else shift),
    ):
        assert result.memory[name] == pack('<I', value), (case, name, value, result.memory[name])
    services = (SERVICE_TABLE - 6, SERVICE_TABLE + 94) if case.interface else (7, 11)
    assert result.memory['vesa_pm_set_window'] == pack('<II', *services)
    pages = [MAPPED + size * i for i in range(count)] if case.linear else []
    assert result.memory['framebuffer'] == (pack('<IH', 0x12340, 0x4f) if case.linear else bytes(6))
    assert result.memory['linear_page_addresses'] == b''.join(pack('<I', n) for n in pages).ljust(256, b'\0')
    positions = [divmod(size * i, pitch) for i in range(count)]
    assert result.memory['page_offsets'] == b''.join(pack('<HH', x, y) for y, x in positions).ljust(256, b'\0')
    return result


def check(executable, obj, group):
    pointers = read_le_fixups(executable)['pointers']
    private = verify(executable, obj, group, pointers)
    loaded = image(executable)
    relocated = 0x340000
    placements = [(ENTRY, loaded[ENTRY:ENTRY + LENGTH + 5]),
                  (ENTRY, bind(group, loaded=True)[0]),
                  (relocated, bind(group, relocated, loaded=True)[0]),
                  (relocated, bind(obj, relocated, loaded=True, control=True)[0] + private)]
    visited = [set() for _ in placements]
    cases = [Mode(failure=reason) for reason in ('status', 'signature', 'empty', 'missing')]
    # Cover each default edge of Watcom's binary search as well as all
    # seven supported granularities. Invalid sizes leave bank_shift alone.
    cases.extend(Mode(bank=n, cached=n < 8) for n in (64, 32, 16, 8, 4, 2, 1, 0, 3, 12, 48))
    cases.extend(Mode(320, 200, pages=n, interface=False) for n in (1, 2))
    cases.extend(Mode(pages=n, linear=True, cached=n == 1) for n in (1, 2, 63, 64, 65, 256))
    for case in cases:
        results = [exercise(loaded, *p, case, seen) for p, seen in zip(placements, visited)]
        assert all(r == results[0] for r in results), case
    decoder = Cs(CS_ARCH_X86, CS_MODE_32)
    for (_, body), seen in zip(placements, visited):
        expected = {i.address for i in decoder.disasm(body, 0)}
        assert seen == expected, (sorted(expected - seen), sorted(seen - expected))

    def reject(candidate, video=group, offsets=DATA_OFFSETS):
        try:
            verify(executable, candidate, video, pointers, offsets)
        except ValueError:
            return
        raise AssertionError('Accepted a VBE context, target or return mutation')

    code = parsed_leaf_object(obj)[0][1]['data']
    for offset in (0, 0xb2, 0x387, LENGTH - 1, LENGTH + 5):
        reject(mutate_code(obj, offset, code[offset] ^ 1))
    reject(mutate_external(obj, b'query_vesa_mode_', b'query_vesa_modX_'))
    code, publics, *_ = parsed_leaf_object(group)
    start = next(off for seg, off, name in publics if seg == 1 and name == NAME)
    for offset in (start, start + LENGTH, start + LENGTH + 1, RETURN - FUNCTION_ADDRESSES['ceilspritescan_']):
        reject(obj, mutate_code(group, offset, code[1]['data'][offset] ^ 1))
    reject(obj, mutate_external(group, b'query_vesa_mode_', b'query_vesa_modX_'))
    reject(obj, offsets=dict(DATA_OFFSETS, _vesa_mode_list=DATA_OFFSETS['_vesa_mode_list'] + 2))
    print(f'PASS: {LENGTH + 5} VESA bytes, 59 LE targets, {len(visited[0])} instructions, '
          f'{len(cases)} cases in {len(placements)} placements, 12 negatives')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path)
    parser.add_argument('group', type=Path)
    args = parser.parse_args()
    check(args.executable.read_bytes(), args.object.read_bytes(), args.group.read_bytes())
