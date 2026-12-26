"""Check startup arguments and actual help calls, including the shared menu epilogue.

The five string routines and print/exit are modeled. Letting exit return
exercises the otherwise unreachable cleanup and the remaining option scan.
"""
import argparse
from pathlib import Path
from struct import pack, unpack

import bind_video_setup as video
from check_runtime_copy_interiors import mutate_code
from check_start_hook import image, DS
from differential import Contract, Machine, Region
from le_fixups import read_le_fixups
from match_objects import read_object
from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES, verify_leaf_relocations

ARGV, BUFFER, STACK, STOP = 0x320000, 0x321000, 0x3ff000, 0x3fff00
PRESERVE = ('ebx', 'ecx', 'edx', 'esi', 'edi', 'ebp')
OPTIONS = (b'VIDMODE', b'?', b'HELP')
HELP = (b'\n', b'FATE command line options:\n', b'\n',
        b'     /VIDMODE          configure video mode\n',
        b'     /?                help screen\n',
        b'     /HELP             help screen\n', b'\n')
CASES = (
    ((), b'', 0, 0),
    ((b'foo.map',), b'FOO', 0, 0),
    ((b'castle', b'other.map'), b'CASTLE', 0, 0),
    ((b'foo.bar.MAP',), b'FOO', 0, 0),
    ((b'bar.map.bak',), b'BAR', 0, 0),
    ((b'.map',), b'.MAP', 0, 0),
    ((b'level.mApX', b'-VidMode'), b'LEVEL', 1, 0),
    ((b'level.mA', b'-foo'), b'LEVEL.MA', 0, 0),
    ((b'/vidmode', b'station.map', b'/VIDMODE'), b'STATION', 1, 0),
    ((b'/help',), b'', 0, 1),
    ((b'-?', b'/HELP', b'last.map', b'-vidmode'), b'LAST', 1, 2),
    ((b'/H', b'/', b'-', b'/vidmodeX', b'-help!'), b'', 0, 0),
    ((b'', b'next', b'/hElP'), b'NEXT', 0, 1),
    ((b'\x80test.map', b'-?'), b'\x80TEST', 0, 1),
    ((b'-HeLp', b'/?', b'/help', b'odd'), b'ODD', 0, 3),
)


def address(name):
    return DS + DATA_OFFSETS['_' + name]


def run(memory, base, group, args, initial):
    flag = address('video_setup_pending')
    contract = Contract(base + video.PARSER, STOP, STACK, cleanup=4, preserved=PRESERVE,
                        stack_scratch=64, instruction_limit=4000)
    machine = Machine(contract, group[video.PARSER:],
                      [Region('map', BUFFER, 128), Region('video', flag, 4)])
    # Admit only the shared pops/RET at the end of the menu, then help.
    machine.add_code(base + video.HELP - 7, group[video.HELP - 7:video.PARSER])
    machine.write(DS, memory[DS:DS + 0x13000])
    machine.write(flag, pack('<I', initial))
    machine.write(BUFFER, b'\xcc' * 128)
    vector = (b'FATE.EXE', *args)
    for index, arg in enumerate(vector):
        target = ARGV + 0x100 + 128 * index
        machine.write(target, arg + b'\0')
        machine.write(ARGV + 4 * index, pack('<I', target))
    machine.write(address('argument_count'), pack('<I', len(vector)))
    machine.write(address('argument_vector'), pack('<I', ARGV))

    def string(at):
        value, end, _ = machine.read(at, 128).partition(b'\0')
        assert end
        return value

    def callback(m, name):
        a, b = m.register('eax'), m.register('edx')
        result = 0xdeadbeef
        if name == 'stricmp_':
            left, right = string(a), string(b)
            m.record('compare', left, right)
            result = int(left.upper() != right.upper())
        elif name == 'strcpy_':
            assert a == BUFFER
            m.write(a, string(b) + b'\0')
            result = a
        elif name == 'strupr_':
            assert a == BUFFER
            m.write(a, string(a).upper() + b'\0')
            result = a
        elif name == 'strstr_':
            assert a == BUFFER and string(b) == b'.MAP'
            start = string(a).find(string(b))
            result = 0 if start < 0 else a + start
        elif name == 'strtok_':
            assert a == BUFFER and string(b) == b'.'
            token = string(a).lstrip(b'.')
            assert token
            result = a + len(string(a)) - len(token)
            if b'.' in token:
                m.write(result + token.index(b'.'), b'\0')
        elif name == 'print_video_text_':
            sp = m.register('esp')
            fmt, option, description = unpack('<3I', m.read(sp + 4, 12))
            line = string(fmt)
            if b'%' in line:
                line = line % (string(option), string(description))
            m.record('print', line)
        elif name == 'exit_':
            m.record('exit', a)
        return {'eax': result}

    for name in ('stricmp_', 'strcpy_', 'strupr_', 'strstr_', 'strtok_', 'print_video_text_', 'exit_'):
        machine.stub(video.relocated(FUNCTION_ADDRESSES[name], base), lambda m, n=name: callback(m, n))
    return machine.run(dict(eax=BUFFER, **{reg: 0x51a0f00d + i for i, reg in enumerate(PRESERVE)}))


def check(reference, blob):
    if not __debug__:
        raise RuntimeError("Assertions must remain enabled")
    memory = image(reference)
    code, data, refs, calls = video.bind(blob)
    pointers = read_le_fixups(reference)['pointers']
    verify_leaf_relocations(code, data | refs, pointers,
                            video.BASE, code_bindings=refs)
    assert sum(site >= video.PARSER for site in data) == 6
    assert sum(site >= video.PARSER for site in calls) == 6
    original = memory[video.BASE:video.BASE + video.SIZE]
    compiled = video.bind(blob, loaded=True)[0]
    assert compiled == original
    other = 0x340000
    relocated = video.bind(blob, loaded=True, base=other)[0]
    for args, expected, force, help_count in CASES:
        events = []
        for option in OPTIONS:
            for arg in args:
                if arg.startswith((b'/', b'-')):
                    events.append(('compare', arg[1:], option))
                    if arg[1:].upper() == option and option != b'VIDMODE':
                        events.extend(('print', line) for line in HELP)
                        events.append(('exit', 0))
        assert events.count(('exit', 0)) == help_count
        for initial in (0, 0x33221100):
            result = run(memory, video.BASE, original, args, initial)
            assert result.calls == tuple(events), (args, result.calls)
            assert result.memory['map'].split(b'\0', 1)[0] == expected, args
            assert result.memory['video'] == pack('<I', force or initial), args
            for base, group in ((video.BASE, compiled), (other, relocated)):
                assert run(memory, base, group, args, initial) == result

    # A valid OMF checksum must not mask a wrong dispatch guard or tail jump.
    raw = read_object(blob)[0][1]['data']
    first = next(site for site in sorted(refs) if site >= video.APPLY)
    assert code[first - 13:first - 10] == bytes.fromhex('83 f8 05')
    changes = ((video.MENU, 1, 'not an instruction entry'),
               (first - 1, 8, 'switch address form'),
               (first - 11, 1, 'bounds guard'),
               (video.SIZE - 4, 1, 'share the menu register restore'))
    for site, mask, diagnostic in changes:
        try:
            video.bind(mutate_code(blob, site, raw[site] ^ mask))
        except ValueError as error:
            assert diagnostic in str(error), (site, error)
            continue
        raise AssertionError(f'Accepted changed video group at {site:#x}')
    # A different, valid case label also needs to match the original LE target.
    first = video.MENU
    assert raw[first+1:first+4] == raw[first+5:first+8] and raw[first] != raw[first+4]
    wrong, d, r, _ = video.bind(mutate_code(blob, first, raw[first + 4]))
    try:
        verify_leaf_relocations(wrong, d | r, pointers,
                                video.BASE, code_bindings=r)
    except ValueError as error:
        assert 'LE relocation sites or targets differ' in str(error)
    else:
        raise AssertionError('A swapped case was accepted')
    print(f'PASS: {2 * len(CASES)} startup cases at three placements, help text and shared return, '
          'five rejected object mutations')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exe', type=Path)
    parser.add_argument('obj', type=Path)
    args = parser.parse_args()
    check(args.exe.read_bytes(), args.obj.read_bytes())
