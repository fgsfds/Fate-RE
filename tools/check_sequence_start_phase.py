"""Verify the sequence starter at two placements and check its effects."""
from dataclasses import dataclass
from pathlib import Path
import struct

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE, UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE
from unicorn.x86_const import (
    UC_X86_REG_EAX as AX, UC_X86_REG_EBX as BX, UC_X86_REG_ECX as CX,
    UC_X86_REG_EDX as DX, UC_X86_REG_ESI as SI, UC_X86_REG_EDI as DI,
    UC_X86_REG_EBP as BP, UC_X86_REG_ESP as SP, UC_X86_REG_EIP as IP,
)

from check_start_hook import image
import argparse
from hashlib import sha256
from check_start_sequence import (ADDRESS, DATA, FUNCTIONS, SIZE, MOVE_PUBLIC, bind, check as check_dependencies,
                                  fixtures, placed as bind_placement, verified_placement)
from verify_init_object_sequences import compiled_descriptors
from verify_c_leaf import TARGET_SHA256,verify_leaf_relocations
from le_fixups import read_le_fixups
from verify_c_leaf import parsed_leaf_object

SPRITE = 44
SPRITE_ADDRESS = 0x2840a0 + SPRITE * 44
ROW_BASE = 0xe807c
ACTIVE_COUNT, ACTIVE_LIST, ERROR = 0xfdee0, 0xe7a3c, 0xe7e3c
OVERFLOW_TEXT = 0x801b0
STACK, RETURN, PRIVATE = 0x3ff000, 0x3fff00, 0x380000
POSITION = (-1900117, 0x43210203, -991)
ERROR_SEED = b"error canary\0".ljust(16, b".")
FORMAT_RESULT = b"fixture\0" + ERROR_SEED[8:]

@dataclass(frozen=True)
class Case:
    name: str
    sequence: int = 28
    count: int = 0
    entries: tuple = ()
    sounds: tuple = (0, 11, 12, 13, 14, 15, 16, -17)
    roll: int = 0x7fff
    reported_count: int | None = None

CASES = (
    Case("no sequence", sequence=0, count=6, sounds=(14,) * 8),
    Case("duplicate in second live slot", count=3, entries=((1, 41), (2, SPRITE)),
         sounds=(14,) * 8),
    Case("slot zero excluded and first sound slot disables selection", count=0,
         entries=((0, SPRITE),)),
    Case("signed alternate sample and signed position", count=3, entries=((1, 87), (3, 19)),
         sounds=(9, 11, 12, 13, 14, 15, 16, -17)),
    Case("selected zero sample is issued", sounds=(22, 0, 13, 14, 15, 16, 17, 18), roll=1),
    Case("last valid slot", count=510),
    Case("modeled overflow report returns into slot 512", count=511,
         sounds=(9, 11, 12, 13, 14, 15, 16, 17)),
    Case("modeled overflow report changes count before returning", count=511, reported_count=510),
)

def initial(case):
    active = [0] * 512
    for index, sprite in case.entries:
        active[index] = sprite
    source = bytearray(b"\xb7" * 44)
    struct.pack_into("<3i", source, 0, *POSITION)
    struct.pack_into("<H", source, 38, case.sequence * 256 + 0xa5)
    return active, bytes(source)

def scalar(case):
    active, sprite = initial(case)
    count, error = case.count, ERROR_SEED
    calls = []
    if case.sequence and SPRITE not in active[1:count + 1]:
        if case.sounds[0]:
            calls.extend([["random", case.roll],
                          ["sound", case.sounds[case.roll % 8], *POSITION[:2], 2]])
        count += 1
        if count >= 512:
            calls.extend([["format", count, ERROR, OVERFLOW_TEXT], ["report", count, ERROR]])
            error = FORMAT_RESULT
            if case.reported_count is not None:
                count = case.reported_count
        if count == 512:
            error = struct.pack("<h", SPRITE) + error[2:]
        else:
            active[count] = SPRITE
    return count, active, error, sprite, calls

def signed_dword(raw):
    return raw if raw < 0x80000000 else raw - 0x100000000

def execute(memory, case, entry, installed, code):
    uc = Uc(UC_ARCH_X86, UC_MODE_32)
    uc.mem_map(0, len(memory))
    uc.mem_write(0, memory)
    if code is not None:
        uc.mem_write(installed, code)

    def put(fmt, address, *values):
        uc.mem_write(address, struct.pack("<" + fmt, *values))

    def read(fmt, address):
        fmt = "<" + fmt
        return struct.unpack(fmt, uc.mem_read(address, struct.calcsize(fmt)))

    active, source = initial(case)
    put("512h", ACTIVE_LIST, *active)
    put("h", ACTIVE_COUNT, case.count)
    put("60h", ROW_BASE + case.sequence * 120, *([0] * 52), *case.sounds)
    uc.mem_write(SPRITE_ADDRESS, source)
    uc.mem_write(ERROR, ERROR_SEED)

    names = {FUNCTIONS[symbol]: kind for symbol, kind in
             (("sequence_random_", "random"), ("sequence_sound_", "sound"),
              ("format_sequence_error_", "format"), ("report_sequence_error_", "report"))}
    unexpected = {FUNCTIONS[symbol] for symbol in
                  ("sequence_spawn_", "sequence_move_", "sequence_append_movement_")}
    calls = [];callback_returns=[];return_reads=[]
    for address in names:uc.mem_write(address,b"\xc3")

    def hook(emu, address, size, user):
        assert address not in unexpected
        kind = names.get(address)
        if kind is None:
            return
        esp = emu.reg_read(SP)
        ret=read("I",esp)[0]
        assert emu.mem_read(ret-5,5)==b"\xe8"+struct.pack("<i",address-ret)
        callback_returns.append((esp,ret))
        if kind == "random":
            calls.append([kind, case.roll])
            emu.reg_write(AX, case.roll)
        elif kind == "sound":
            calls.append([kind, *(signed_dword(emu.reg_read(r)) for r in (AX, DX, BX, CX))])
            for register, poison in ((AX, 0x11223344), (DX, 0x44556677),
                                     (BX, 0x55778899), (CX, 0x99aabbcc)):
                emu.reg_write(register, poison)
        elif kind == "format":
            calls.append([kind, read("h", ACTIVE_COUNT)[0], *read("II", esp + 4)])
            emu.mem_write(ERROR, FORMAT_RESULT)
            emu.reg_write(AX, 7)
        else:
            calls.append([kind, read("h", ACTIVE_COUNT)[0], emu.reg_read(AX)])
            if case.reported_count is not None:
                put("h", ACTIVE_COUNT, case.reported_count)
            emu.reg_write(AX, 0x12345678)
        # All four modeled callees leave caller stack arguments in place.
        # A real RET executes; the reporter returning is deliberate instrumentation.

    def stack_read(emu,access,address,width,value,_):
        if emu.reg_read(IP) in names:
            assert width==4
            return_reads.append((address,read("I",address)[0]))
    uc.hook_add(UC_HOOK_MEM_READ,stack_read,begin=STACK-0x200,end=STACK)
    uc.hook_add(UC_HOOK_CODE, hook)
    preserved = {BX: 0x2f5f7311, CX: 0x3b5e4945, DX: 0xcae43312,
                 SI: 0x441cb524, DI: 0xc02e166a, BP: 0x27b2f3e4}
    for register, value in preserved.items():
        uc.reg_write(register, value)
    uc.reg_write(AX, 0x0ad30000 | SPRITE)
    uc.reg_write(SP, STACK)
    uc.mem_write(STACK-0x300,bytes((i*47+19)&255 for i in range(0x100)))
    lower=bytes(uc.mem_read(STACK-0x300,0x100))
    uc.mem_write(STACK+4,bytes((i*59+13)&255 for i in range(0x100)))
    upper=bytes(uc.mem_read(STACK+4,0x100))
    put("I", STACK, RETURN)
    uc.emu_start(entry, RETURN, count=100000)
    assert uc.reg_read(IP) == RETURN and uc.reg_read(SP) == STACK + 4, case.name
    assert {r: uc.reg_read(r) for r in preserved} == preserved, case.name
    assert callback_returns==return_reads
    assert bytes(uc.mem_read(STACK-0x300,0x100))==lower
    assert bytes(uc.mem_read(STACK+4,0x100))==upper
    return (read("h", ACTIVE_COUNT)[0], list(read("512h", ACTIVE_LIST)),
            bytes(uc.mem_read(ERROR, 16)), bytes(uc.mem_read(SPRITE_ADDRESS, 44)), calls)


def check_position_stream(memory,placed,compiled):
    """Check the selected C streams against explicit scalar/register/frame effects."""
    from unicorn.x86_const import UC_X86_REG_EFLAGS as FLAGS
    registers=(AX,BX,CX,DX,SI,DI,BP)
    cases=0
    for index in (0,1,44,2047,4094,4095):
        for variant in range(8):
            sprite=0x2840a0+44*index
            sector=(-32768 if variant==0 else -1 if variant==1 else (variant*149+index)%1024)
            xyz=(-2147483648 if variant&1 else 2147483647,
                 -1900117+index,0x43210203 if variant&2 else -991)
            for name,entry,size,selected in (
                ('position',0x1221f,51,placed[0x1221f-ADDRESS:0x12252-ADDRESS]),
                ('shade',0x12143,14,placed[0x12143-ADDRESS:0x12151-ADDRESS]),
                ('descriptor',0x121bd,8,placed[0x121bd-ADDRESS:0x121c5-ADDRESS])):
                for stream in ('original','placed','selected-C'):
                    uc=Uc(UC_ARCH_X86,UC_MODE_32);uc.mem_map(0,len(memory));uc.mem_write(0,memory)
                    source=bytearray((i*37+variant)&255 for i in range(44))
                    struct.pack_into('<3i',source,0,*xyz);struct.pack_into('<h',source,24,sector)
                    uc.mem_write(sprite,bytes(source))
                    frame=bytearray((i*59+variant)&255 for i in range(0x100))
                    struct.pack_into('<I',frame,0,0x9a7f0000|index)
                    uc.mem_write(STACK,bytes(frame))
                    initial={r:(0x17283940+i*0x112233)&0xffffffff for i,r in enumerate(registers)}
                    for register,value in initial.items():uc.reg_write(register,value)
                    uc.reg_write(SP,STACK);uc.reg_write(FLAGS,0xad7)
                    start=PRIVATE if stream=='selected-C' else entry
                    if stream!='original':
                        uc.mem_write(start,compiled[name] if stream=='selected-C' else selected)
                    reads=[];writes=[]
                    uc.hook_add(UC_HOOK_MEM_READ,lambda u,a,p,w,v,d:reads.append((p,w)))
                    uc.hook_add(UC_HOOK_MEM_WRITE,lambda u,a,p,w,v,d:writes.append((p,w,v&((1<<(8*w))-1))))
                    uc.emu_start(start,start+size,count=40)
                    assert uc.reg_read(IP)==start+size and uc.reg_read(SP)==STACK
                    expected=dict(initial);expected_frame=bytearray(frame);expected_source=bytearray(source)
                    if name=='position':
                        expected.update({AX:xyz[2]&0xffffffff,DX:STACK+4,BX:sector&0xffffffff,
                                         CX:(initial[CX]&0xffff0000)|(sector&0xffff)})
                        struct.pack_into('<3i',expected_frame,4,*xyz)
                        assert reads==[(STACK,2),(sprite,4),(sprite+24,2),(sprite+4,4),(sprite+8,4)]
                        assert writes==[(STACK+4,4,xyz[0]&0xffffffff),(STACK+8,4,xyz[1]&0xffffffff),(STACK+12,4,xyz[2]&0xffffffff)]
                    elif name=='shade':
                        expected[AX]=index*44;expected_source[16]=0xc0
                        assert reads==[(STACK,2)] and writes==[(sprite+16,1,0xc0)]
                    else:
                        struct.pack_into('<I',expected_frame,32,4)
                        assert reads==[] and writes==[(STACK+32,4,4)]
                    assert {r:uc.reg_read(r) for r in registers}==expected,(name,stream,index,variant)
                    assert bytes(uc.mem_read(STACK,0x100))==expected_frame
                    assert bytes(uc.mem_read(sprite,44))==expected_source
                    # IMUL defines only CF/OF; the following MOV/LEA preserve them.
                    if name!='descriptor':assert uc.reg_read(FLAGS)&0x801==0
                    else:assert uc.reg_read(FLAGS)==0xad7
            cases+=1
    return cases

def context_controls(primary, movement, *, alternate=False):
    """Re-encode the real OMF records, then damage one property per case."""
    from dataclasses import replace
    from check_encounter_actor import rewrite_fixup
    from check_encounter_spawn import move_zero_public
    from check_ripple_stack import mutate_public_byte
    from check_ripple_control import rename_external

    public, blob, first, length = ((MOVE_PUBLIC, movement, 879, 1030) if alternate else
                                   ('start_sequence_', primary, 853, SIZE))
    _, _, externals, _, fixups = parsed_leaf_object(blob)
    assert len(fixups) == (63 if alternate else 64) and sum(f.relative for f in fixups) == 14
    clean, changed = rewrite_fixup(blob, lambda f: False, lambda f: f)
    assert not changed and bind(clean, public=public) == bind(blob, public=public)
    checks = 0

    def reject(damaged, reason):
        nonlocal checks
        try:
            if alternate:
                bind_placement(primary, damaged)
            else:
                bind_placement(damaged, movement)
        except ValueError as error:
            assert reason in str(error), str(error)
        else:
            raise AssertionError('Sequence OMF mutation escaped ' + reason)
        checks += 1

    for site in (0, 5, 17, 30, 31, *range(first - 1, first + 7), length - 1):
        reject(mutate_public_byte(blob, public, site), 'context digest')
    reject(move_zero_public(blob, public, shift=length), 'literal prefix')
    reject(rename_external(blob, b'sequence_move_', b'sequence_movx_'), 'fixup records')
    for fix in fixups:
        # An identical-looking literal or displacement cannot replace a FIXUPP.
        bad, changed = rewrite_fixup(blob, lambda f: f.offset == fix.offset,
                                     lambda f: replace(f, relative=not f.relative))
        assert changed
        reject(bad, 'fixup records')
        reject(mutate_public_byte(blob, public, fix.offset), 'context digest')
    for relative, name in ((True, 'sequence_move_'), (False, '_start_sequence_count')):
        index = externals.index(name)
        for change in (lambda f: replace(f, target=(2, index)),
                       lambda f: replace(f, displacement=f.displacement + 1),
                       lambda f: replace(f, frame=(5, None))):
            bad, changed = rewrite_fixup(
                blob, lambda f: f.relative == relative and f.target != (2, index), change)
            assert changed
            reject(bad, 'fixup records')
    return checks


def main(exe, build):
    if not __debug__:
        raise RuntimeError('Assertions must remain enabled')
    reference = exe.read_bytes()
    assert sha256(reference).hexdigest() == TARGET_SHA256
    blob = (build/'startseq.obj').read_bytes()
    moves = (build/'seqmove.obj').read_bytes()
    owner = reference[ADDRESS + 0x25600:ADDRESS + 0x25600 + SIZE]
    assert sha256(owner).hexdigest() == 'a3eb1412de15a73667cfd1f93625647f672f9c20c6a1f5fc69c19fda0fab5225'
    raw, fields = bind(blob)
    assert len(raw) == SIZE and len(fields) == 50
    assert raw[:853] == owner[:853] and raw[859:] == owner[859:]
    alternate, alternate_fields = bind(moves, True, PRIVATE, public=MOVE_PUBLIC)
    assert len(alternate) == 1030 and len(alternate_fields) == 49
    assert alternate[879:885] == owner[853:859] == bytes.fromhex('8b54240c89e8')
    assert raw[853:859] == bytes.fromhex('89e88b54240c')
    pointers = read_le_fixups(reference)['pointers']
    verify_leaf_relocations(raw, fields, pointers, ADDRESS, code_bindings={})
    memory = image(reference)
    placed = verified_placement(reference, blob, moves, loaded=True)
    assert placed == memory[ADDRESS:ADDRESS + SIZE]
    full, _ = bind(blob, True, PRIVATE)
    relocated, _ = bind_placement(blob, moves, True, PRIVATE)
    for base, body in ((ADDRESS, placed), (PRIVATE, full), (PRIVATE, relocated)):
        for fix in parsed_leaf_object(blob)[4]:
            if fix.relative:
                i = fix.offset
                name = parsed_leaf_object(blob)[2][fix.target[1]]
                assert body[i - 1] == 0xe8
                assert base + i + 4 + struct.unpack_from('<i', body, i)[0] == FUNCTIONS[name]
            else:
                assert struct.unpack_from('<I', body, fix.offset)[0] == fields[fix.offset] + 0x80000
    # The speed layout shares the same call targets. Its DATA sites are
    # private, so compare to its symbolic OMF records, never to game offsets.
    segments, _, externals, _, fixes = parsed_leaf_object(moves)
    for fix in fixes:
        assert (fix.segment, fix.target[0], fix.width, fix.frame) == (1, 2, 4, (1, 2))
        name = externals[fix.target[1]]
        i = fix.offset
        if fix.relative:
            assert alternate[i - 1] == 0xe8
            assert PRIVATE + i + 4 + struct.unpack_from('<i', alternate, i)[0] == FUNCTIONS[name]
        else:
            addend = struct.unpack_from('<I', segments[1]['data'], i)[0]
            target = (0x80000 + DATA[name] + addend + fix.displacement) & 0xffffffff
            assert struct.unpack_from('<I', alternate, i)[0] == alternate_fields[i] == target
    checks = context_controls(blob, moves) + context_controls(blob, moves, alternate=True)
    compiled_streams = {
        name: full[entry - ADDRESS:entry - ADDRESS + size]
        for name, entry, size in (('position', 0x1221f, 51), ('shade', 0x12143, 14),
                                  ('descriptor', 0x121bd, 8))
    }
    assert check_position_stream(memory, placed, compiled_streams) == 48
    for name, before, after in (('position', bytes.fromhex('0fbfd9'), bytes.fromhex('0fb7d9')),
                                ('descriptor', bytes.fromhex('2420'), bytes.fromhex('241c'))):
        changed = dict(compiled_streams)
        assert changed[name].count(before) == 1
        changed[name] = changed[name].replace(before, after)
        try:
            check_position_stream(memory, placed, changed)
        except AssertionError:
            checks += 1
        else:
            raise AssertionError('Scalar fixture accepted ' + name + ' semantic mutation')
    for case in CASES:
        expected = scalar(case)
        for entry, code in ((ADDRESS, None), (PRIVATE, full), (PRIVATE, alternate), (PRIVATE, relocated), (ADDRESS, placed)):
            observed = execute(memory, case, entry, entry, code)
            assert observed == expected, (case.name, observed[-1], expected[-1])
    result = check_dependencies(exe, build/'startseq.obj', build/'advance.obj',
                                build/'add.obj', build/'initseq.obj')
    assert not result['c_candidate_exact'] and result['compiler_bytes'] == SIZE
    assert result['exact_code'] and result['assembly_bytes'] == 0
    descriptors = compiled_descriptors((build/'initseq.obj').read_bytes())
    advance, append = (build/'advance.obj').read_bytes(), (build/'add.obj').read_bytes()
    # Run the longer speed layout at two private addresses. At the original
    # address it would overwrite the first thirteen bytes of advancement.
    other, _ = bind(moves, True, PRIVATE + 0x2000, public=MOVE_PUBLIC)
    for entry, code in ((ADDRESS, placed), (PRIVATE, relocated),
                        (PRIVATE, alternate), (PRIVATE + 0x2000, other)):
        rows = fixtures(reference, blob, advance, append, descriptors, code, address=entry)
        assert rows == result['cases'] and len(rows) == 30
    print('PASS: 1017 compiler bytes from two complete C layouts. '
          f'50 DATA sites, 14 calls, {checks} negative controls, 48 position cases, '
          '8 scalar cases, 30 original/compiled/placed/relocated comparisons. '
          'Callbacks modeled with real returns. No gameplay or fatal exit exercised.')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exe',type=Path);parser.add_argument('build',type=Path)
    args = parser.parse_args()
    main(args.exe, args.build)
