"""Check the sample phase in the complete ripple object."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import pack

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
from unicorn.x86_const import *
from ripple_fixture import BASE, SOURCE, Ripple

ENTRY, END, STACK, STOP = 0x2EC1C, 0x2EC50, 0x3FF000, 0x3FFF00
TEXTURE = 0x380000
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--exe', type=Path, required=True)
parser.add_argument('--build', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
args = parser.parse_args()
reference = args.exe.read_bytes()
unit = Ripple(reference, args.build)
relocations = unit.sites(ENTRY, END)
cpu = Uc(UC_ARCH_X86, UC_MODE_32)
cpu.mem_map(0, len(unit.memory))
cpu.mem_write(0, unit.memory)
cpu.mem_write(BASE, unit.loaded)
patterns = (
    (0, 0, 0, 0, 0, 0),
    (127, 127, 1, 1, 1, 255),
    (0, 0, 0xffffffff, 0xfffffffe, 0xff, 0),
    (127, 0, 0xffffffff, 0x80000000, 0x8055017f, 213),
    (13, 127, 0xffffff80, 0xffffffff, 0xfffffff8, 5),
    (127, 127, 0x8000007f, 0xdeadbe80, 0xabcdef80, 0xfa),
)
count = 0
for radius in range(1, 11):
    for sample in range(128):
        offset = radius*512 + sample*4
        for origin_x, origin_y, raw_x, raw_y, amplitude, initial in patterns:
            stack_words = pack('<5I', STOP, 0xcafebabe, amplitude, origin_x, 0xdeadbeef)
            cpu.mem_write(STACK, stack_words)
            cpu.mem_write(0xdaedc+offset, pack('<I', raw_x))
            cpu.mem_write(0xdeedc+offset, pack('<I', raw_y))
            for reg, value in ((UC_X86_REG_EDI,radius), (UC_X86_REG_ESI,sample),
                    (UC_X86_REG_EDX,TEXTURE), (UC_X86_REG_EBP,origin_y),
                    (UC_X86_REG_ESP,STACK), (UC_X86_REG_EAX,0xabcdef01),
                    (UC_X86_REG_EBX,0x87654321), (UC_X86_REG_ECX,0xdeadbeef)):
                cpu.reg_write(reg, value)
            texture = bytearray(b'\xa7'*16384)
            x, y = (origin_x+raw_x)&127, (origin_y+raw_y)&127
            index = x*128+y
            texture[index] = initial
            cpu.mem_write(TEXTURE-1, b'\x5a'+texture+b'\x5a')
            cpu.emu_start(ENTRY, END, count=80)
            assert cpu.reg_read(UC_X86_REG_EIP) == END
            assert cpu.reg_read(UC_X86_REG_ECX) == TEXTURE+index
            assert cpu.reg_read(UC_X86_REG_EBX) == y
            assert cpu.reg_read(UC_X86_REG_EAX) == ((index&~255) | (amplitude&255))
            assert cpu.reg_read(UC_X86_REG_ESP) == STACK
            for reg, value in ((UC_X86_REG_EDI,radius), (UC_X86_REG_ESI,sample),
                    (UC_X86_REG_EDX,TEXTURE), (UC_X86_REG_EBP,origin_y)):
                assert cpu.reg_read(reg) == value
            assert cpu.mem_read(STACK,len(stack_words)) == stack_words
            texture[index] = (initial+amplitude)&255
            assert cpu.mem_read(TEXTURE-1,16386) == b'\x5a'+texture+b'\x5a'
            count += 1
report = {
    'status': 'PASS', 'cases': count, 'exact_code_bytes': END-ENTRY,
    'exact_data_relocations': relocations,
    'object_sha256': sha256(unit.blob).hexdigest(),
    'source_sha256': sha256(SOURCE.read_bytes()).hexdigest(),
}
output = json.dumps(report, indent=2)
args.output.write_text(output+'\n')
print(output)
