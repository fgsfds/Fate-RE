"""Check compiled PCM high-byte loads, register preservation and bounded reads."""
import argparse
from pathlib import Path
from hashlib import sha256
from struct import pack, pack_into
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_MEM_READ
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
    UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP, UC_X86_REG_ESP,
    UC_X86_REG_EIP, UC_X86_REG_EFLAGS,
)
from bind_pcm_byte_sections import (
    OWNERS, HELPERS, BYTE_SECTIONS, OWNER_SECTIONS, bind_section, verify_context,
)
from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES, bind_leaf_details, verify_leaf_relocations
from le_fixups import read_le_fixups
from compare_exe import TARGET_SHA256
PRIVATE = 0x10000
CALLER = 0x10100
SOURCE_PAGE, SOURCE_END = 0x21000, 0x22000
STACK_PAGE, STACK = 0x30000, 0x30800
REGISTERS = dict(eax=UC_X86_REG_EAX, ebx=UC_X86_REG_EBX, ecx=UC_X86_REG_ECX,
                 edx=UC_X86_REG_EDX, esi=UC_X86_REG_ESI, edi=UC_X86_REG_EDI,
                 ebp=UC_X86_REG_EBP, esp=UC_X86_REG_ESP, flags=UC_X86_REG_EFLAGS)
OPERATIONS = {
    'pcm_left_byte_': ('eax', 0), 'pcm_right_byte_': ('ebx', 1),
    'pcm_swapped_left_byte_': ('eax', 1), 'pcm_swapped_right_byte_': ('ebx', 0),
}
CASES = (
    (0xace0784d, 0x761235c1, b'\x00\xff', 0x8d7),
    (0x2156c3a5, 0xd95080b6, b'\x80\x7f', 0x202),
    (0xff817f00, 0x1234ff00, b'\x7f\x80', 0xa83),
    (0x2581ffff, 0xe3057fff, b'\xff\x00', 0xad6),
)


def checksum(data):
    return sha256(data).hexdigest()


def run(code, wrapper_name, address, case, normal=False):
    old_eax, old_ebx, pcm, flags = case
    dest, offset = OPERATIONS[wrapper_name]
    data = pcm[:offset + 1]
    source = SOURCE_END - len(data)
    guard = b'pcm guard' + data
    uc = Uc(UC_ARCH_X86, UC_MODE_32)
    uc.mem_map(address & ~0xfff, 0x1000)
    uc.mem_map(SOURCE_PAGE, 0x1000)
    uc.mem_map(STACK_PAGE, 0x1000)
    uc.mem_write(SOURCE_END - len(guard), guard)
    uc.mem_write(address, code)
    stack_start = STACK - 32
    stack = bytearray(b'\xa6' * 64)
    uc.mem_write(stack_start, bytes(stack))
    start, stop = address, address + len(code)
    if normal:
        assert address == PRIVATE and code[-1] == 0xc3
        start, stop = CALLER, CALLER + 5
        uc.mem_write(CALLER, b'\xe8' + pack('<i', address - stop))
        stack[28:32] = pack('<I', stop)

    values = dict(eax=old_eax, ebx=old_ebx, ecx=0x4373c464, edx=0x511d8c94,
                  esi=source, edi=0xe53cda21, ebp=0xa1236c65, esp=STACK, flags=flags)
    for name, value in values.items():
        uc.reg_write(REGISTERS[name], value)
    expected = values.copy()
    expected[dest] = (values[dest] & 0xffff00ff) | (data[offset] << 8)
    reads = []
    uc.hook_add(UC_HOOK_MEM_READ,
                lambda _uc, _kind, addr, size, _value, _context: reads.append((addr, size)),
                begin=SOURCE_PAGE, end=SOURCE_END - 1)
    uc.emu_start(start, stop, count=10)
    actual = {name: uc.reg_read(reg) for name, reg in REGISTERS.items()}
    assert actual == expected, (wrapper_name, normal, expected, actual)
    assert reads == [(source + offset, 1)], (wrapper_name, normal, reads)
    assert uc.reg_read(UC_X86_REG_EIP) == stop
    assert uc.mem_read(SOURCE_END - len(guard), len(guard)) == guard
    assert uc.mem_read(stack_start, len(stack)) == stack
    return dict(old_eax=old_eax, old_ebx=old_ebx, sample_data=data.hex(), reads=reads,
                registers=actual, stop=stop)


DIRECT = {
    0x6d075: ('mix_swapped_stereo_to_mono_signed_8_', 'pcm_swapped_right_byte_'),
    0x6d077: ('mix_swapped_stereo_to_mono_signed_8_', 'pcm_swapped_left_byte_'),
    0x6d783: ('mix_scaled_swapped_stereo_to_stereo_signed_8_', 'pcm_swapped_right_byte_'),
    0x6d785: ('mix_scaled_swapped_stereo_to_stereo_signed_8_', 'pcm_swapped_left_byte_'),
}


def check(executable, owner, helpers):
    assert checksum(executable)==TARGET_SHA256
    pointers=read_le_fixups(executable)['pointers']
    raw,_,_=verify_context(helpers)
    verify_context(owner)
    private=placed=mutations=0
    for public,(start,size,_) in HELPERS.items():
        code=raw[start:start+size]
        for case in CASES:
            run(code,public,PRIVATE,case,True);private+=1
        changed=bytearray(code[:-1]);changed[1]^=0x20 # AL/BL instead of AH/BH.
        try:run(bytes(changed),public,PRIVATE,CASES[0])
        except AssertionError:mutations+=1
        else:raise AssertionError('Wrong destination byte was not rejected')
    mixed=bytearray(executable);total=fields=0
    for symbol,(_,begin,end,address) in OWNER_SECTIONS.items():
        body,refs=bind_section(owner,symbol,address,{})
        assert body==executable[address+0x25600:address+0x25600+end-begin]
        verify_leaf_relocations(body,refs,pointers,address,code_bindings={});fields+=len(refs)
        mixed[address+0x25600:address+0x25600+len(body)]=body;total+=len(body)
    for symbol,(public,begin,end,address) in BYTE_SECTIONS.items():
        body,refs=bind_section(helpers,symbol,address,{})
        assert not refs
        verify_leaf_relocations(body,refs,pointers,address,code_bindings={})
        assert body==executable[address+0x25600:address+0x25600+len(body)]
        mixed[address+0x25600:address+0x25600+len(body)]=body;total+=len(body)
        for case in CASES:
            run(body,public,address,case);placed+=1
    for address,(public,primitive) in DIRECT.items():
        _,size,_=HELPERS[primitive];base=OWNERS[public][2]
        code,refs=bind_leaf_details(owner,public,DATA_OFFSETS,address=base,
                                   functions=FUNCTION_ADDRESSES)
        verify_leaf_relocations(code,refs,pointers,base)
        body=code[address-base:address-base+size-1]
        assert body==raw[HELPERS[primitive][0]:HELPERS[primitive][0]+size-1]
        for case in CASES:
            run(body,primitive,address,case);placed+=1
    assert bytes(mixed)==executable
    assert (total,fields,private,placed,mutations)==(6976,480,16,164,4)
    print(f'PASS: {total} exact mixed PCM bytes/{fields} LE targets; {private} private and {placed} placed byte/register/boundary cases; {mutations} mutations')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable',type=Path)
    parser.add_argument('owner',type=Path)
    parser.add_argument('helpers',type=Path)
    args=parser.parse_args()
    check(args.executable.read_bytes(),args.owner.read_bytes(),args.helpers.read_bytes())
