"""Check display initialization, including the original shared graphics return."""
import argparse
from dataclasses import dataclass
from pathlib import Path
from struct import pack, unpack

from unicorn import UC_HOOK_INSN, UC_HOOK_INTR
from unicorn.x86_const import UC_X86_INS_IN, UC_X86_INS_OUT

from check_runtime_copy_interiors import mutate_code, mutate_external
from check_start_hook import image
from differential import Contract, Machine, Region
from le_fixups import read_le_fixups
from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES, bind_leaf_details, verify_leaf_relocations

NAME = 'initialize_video_mode_'
ENTRY, SIZE, TAIL = 0x4a480, 883, 0x4abbe
DATA, STACK, STOP = 0x80000, 0x3f8000, 0x3ff000


def addr(name):
    return DATA + DATA_OFFSETS['_' + name]


def bind(obj, entry=ENTRY, *, loaded=False, offsets=DATA_OFFSETS):
    values = {k: DATA + v for k, v in offsets.items()} if loaded else offsets
    return bind_leaf_details(obj, NAME, values, address=entry, functions=FUNCTION_ADDRESSES)


def verify(executable, obj, pointers, offsets=DATA_OFFSETS):
    code, fields = bind(obj, offsets=offsets)
    verify_leaf_relocations(code, fields, pointers, ENTRY)
    raw = ENTRY + 0x25600
    if len(fields) != 71 or code != executable[raw:raw + SIZE]:
        raise ValueError('Video initialization bytes or LE targets differ')


@dataclass(frozen=True)
class Case:
    backend: int
    stereo: int = 0
    chain: int = 0
    pages: int = 2
    picking: int = -1
    active: bool = False
    fail: bool = False


class ChainedModeFailure(Exception):
    """The exit service terminates a rejected chained mode."""


def exercise(loaded, entry, code, case):
    regs = ('eax', 'edx', 'ebx', 'ecx')
    contract = Contract(entry, STOP, STACK, cleanup=4, stack_scratch=72,
                        preserved=('ebx', 'ecx', 'edx', 'esi', 'edi', 'ebp'))
    scalars = ('qsetmode', 'room_eye', 'xdim', 'ydim', 'page', 'chainplace',
               'bytesperline', 'display_page_count', 'picking_x', 'picking_y')
    regions = [Region(name, addr(name), 4) for name in scalars]
    regions.extend([Region('message', addr('kensmessage'), 128),
                    Region('rows', addr('ylookup'), 401 * 4)])
    m = Machine(contract, code, regions)
    m.add_code(TAIL, loaded[TAIL:TAIL + 7])
    signature = loaded[addr('engine_signature'):addr('engine_signature') + 128]
    m.write(addr('engine_signature'), signature)
    for name, value in dict(
        xdim=640, ydim=400, qsetmode=200 if case.active else 350,
        stereomode_fate=case.stereo, picking_x=case.picking, picking_y=77,
        page=2, room_eye=1, chainplace=0x300000, bytesperline=704,
        numpages_fate=3, video_page_count=case.pages, display_page_count=9,
    ).items():
        m.write(addr(name), pack('<i', value))
    for name, value in (('current_brightness', 12), ('video_backend', case.backend), ('chainstat', case.chain)):
        m.write(addr(name), bytes([value]))

    def args(count):
        return tuple(m.register(reg) for reg in regs[:count])

    def bios(cpu, number, user):
        assert number == 0x10
        m.record('bios', *args(1))

    def write_port(cpu, port, width, value, user):
        m.record('out', port, width, value)

    def read_port(cpu, port, width, user):
        m.record('in', port, width)
        return 0xa0

    def mode_x(machine):
        m.record('mode-x', *args(2))
        return {'eax': -1 if case.fail else 0}

    def vesa(machine):
        m.record('vesa', *args(2))
        m.write(addr('bytesperline'), pack('<I', 688))

    def view(machine):
        left, top, right, bottom = args(4)
        m.record('view', left, top, right, bottom)
        m.write(addr('half_view_width'), pack('<I', (right + 1) // 2))
        m.write(addr('view_height'), pack('<I', bottom + 1))

    def diagnostic(machine):
        m.record('error', *unpack('<3I', m.read(m.register('esp') + 4, 12)))

    def terminate(machine):
        m.record('exit', *args(1))
        raise ChainedModeFailure

    for name, callback in (
        ('setxmode_', mode_x), ('initialize_vesa_mode_', vesa),
        ('stereoinit_', lambda _: m.record('stereo')),
        ('setvlinebpl_', lambda _: m.record('pitch', *args(1))),
        ('setview_', view), ('clearallviews_', lambda _: m.record('clear', *args(1))),
        ('setbrightness_', lambda _: m.record('brightness', *args(2))),
        ('printf_', diagnostic), ('exit_', terminate),
    ):
        m.stub(FUNCTION_ADDRESSES[name], callback)
    m.cpu.hook_add(UC_HOOK_INTR, bios)
    m.cpu.hook_add(UC_HOOK_INSN, write_port, None, 1, 0, UC_X86_INS_OUT)
    m.cpu.hook_add(UC_HOOK_INSN, read_port, None, 1, 0, UC_X86_INS_IN)
    try:
        result = m.run(dict(eax=0x12340123, edx=0x23450234, ebx=0x34560345,
                            ecx=0x45670456, esi=0x56780567, edi=0x67890678, ebp=0x789a0789))
    except ChainedModeFailure:
        assert case.fail and m.calls == [
            ('bios', 0x13), ('mode-x', 640, 400), ('bios', 3),
            ('error', addr('unsupported_chained_mode_message'), 640, 400), ('exit', 0)]
        return tuple(m.calls)

    assert not case.fail
    assert result.memory['qsetmode'] == pack('<I', 200)
    if case.active:
        assert not result.calls and result.memory['message'] == bytes(128)
        assert result.memory['rows'] == bytes(401 * 4)
        return result
    assert result.memory['message'] == signature

    b = case.backend
    stereo = case.stereo in (6, 7)
    width, height = (320, 200) if not stereo and 2 <= b <= 5 else (640, 400)
    pitch = width
    calls = []
    if stereo:
        calls.append(('bios', 0x13))
        if case.stereo == 6:
            calls.append(('stereo',))
    elif b == 0:
        calls.extend([('bios', 0x13), ('mode-x', width, height), ('out', 0x3c4, 1, 2)])
        if case.chain:
            pitch //= 4
    elif b == 1:
        calls.append(('vesa', width, height))
        pitch = 688
    elif 2 <= b <= 5:
        calls.append(('bios', 0x13))
        if b == 3:
            calls.append(('out', 0x3cd, 1, 0))
        if b == 4:
            calls.extend(('out', port, 2, value) for port, value in (
                (0x3ce, 0x050f), (0x3d4, 0x8529), (0x3c4, 0x4806), (0x3d4, 0x2f), (0x3ce, 9)))
        if b == 5:
            calls.extend([('out', 0x3d4, 2, 0x4838), ('out', 0x3d4, 2, 0xa539),
                          ('out', 0x3d4, 1, 0x31), ('in', 0x3d5, 1),
                          ('out', 0x3d5, 1, 0xa9), ('out', 0x3d4, 2, 0x35)])
    else:
        pitch = 704
    calls.extend([('pitch', pitch), ('view', 0, 0, width - 1, height - 1),
                  ('clear', 0), ('brightness', 12, addr('palette'))])
    assert result.calls == tuple(calls), (case, result.calls, calls)
    rows = b''.join(pack('<I', i * pitch) for i in range(height + 1))
    assert result.memory['rows'] == rows.ljust(401 * 4, b'\0')
    count = 3 if case.chain else 1
    if b == 1:
        count = min(case.pages, 8)
    if b >= 3:
        count = 4
    for name, value in {
        'room_eye': 0 if stereo else 1, 'page': 2 if stereo else 0,
        'chainplace': 0xa0000 if b == 0 and not stereo else 0x300000,
        'bytesperline': pitch, 'display_page_count': count, 'xdim': width, 'ydim': height,
        'picking_x': case.picking if case.picking >= 0 else width // 2,
        'picking_y': 77 if case.picking >= 0 else height // 2,
    }.items():
        assert result.memory[name] == pack('<I', value), (case, name, result.memory[name], value)
    return result


def check(executable, obj):
    pointers = read_le_fixups(executable)['pointers']
    verify(executable, obj, pointers)
    loaded = image(executable)
    relocated = 0x340000
    placements = [(ENTRY, loaded[ENTRY:ENTRY + SIZE]), (ENTRY, bind(obj, loaded=True)[0]),
                  (relocated, bind(obj, relocated, loaded=True)[0])]
    cases = [Case(0, active=True), Case(0, fail=True)]
    cases.extend(Case(b, chain=chain, picking=3 if chain else -1) for b in (0, 2, 3, 4, 5, 255) for chain in (0, 1))
    cases.extend(Case(1, pages=n, chain=1) for n in (1, 7, 8, 9, 16))
    cases.extend(Case(b, stereo=s) for b in (0, 1, 5) for s in (6, 7))
    for case in cases:
        original, compiled, moved = (exercise(loaded, *p, case) for p in placements)
        assert original == compiled == moved, case

    def reject(candidate, offsets=DATA_OFFSETS):
        try:
            verify(executable, candidate, pointers, offsets)
        except ValueError:
            return
        raise AssertionError('Video initialization mutation accepted')

    for pos in (0x10, 0x16, 0x2a4, 0x2bc, 0x36e):
        reject(mutate_code(obj, pos, executable[ENTRY + 0x25600 + pos] ^ 1))
    reject(mutate_external(obj, b'finish_restored_view_', b'finish_restored_viex_'))
    reject(obj, dict(DATA_OFFSETS, _ylookup=DATA_OFFSETS['_ylookup'] + 4))
    print(f'PASS: {SIZE} video initialization bytes, 71 LE targets, '
          f'{len(cases)} cases at {len(placements)} placements, 7 negatives')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    check(args.executable.read_bytes(), args.object.read_bytes())
