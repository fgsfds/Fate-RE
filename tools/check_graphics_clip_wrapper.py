"""Compare the graphics clipping wrapper with bounded clip and draw callbacks."""
import argparse
import hashlib
import random
import struct
from pathlib import Path

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE, UC_HOOK_MEM_WRITE
from unicorn import x86_const as r

from compare_exe import TARGET_SHA256
import verify_c_leaf as verify

CODE, ORIGINAL, CLIP, DRAW = 0x100000, 0x71c64, 0x7376b, 0x71d0f
STACK, STOP = 0x500800, 0x3ff000
CONTEXT = '17cd4cfb13c3f5c285d13c9ffaba06ed65762cd847307ba9d7bb11b80da875b0'
ARGUMENTS = (r.UC_X86_REG_EAX, r.UC_X86_REG_EDX, r.UC_X86_REG_EBX, r.UC_X86_REG_ECX)
SAVED = (r.UC_X86_REG_ESI, r.UC_X86_REG_EDI, r.UC_X86_REG_EBP)
SAVED_VALUES = (0x12345678, 0x87654321, 0x11223344)


def bind_object(blob):
    segments, publics, names, _, fixes = verify.parsed_leaf_object(blob)
    if publics != ((1, 0, 'draw_clipped_patterned_line_'),):
        raise ValueError('Unexpected clipping wrapper public')
    code = bytearray(segments[1]['data'])
    if hashlib.sha256(code).hexdigest() != CONTEXT:
        raise ValueError('Clipping wrapper compiler context differs')
    for fix in fixes:
        if fix.segment != 1 or fix.width != 4 or fix.target[0] != 2 or fix.displacement:
            raise ValueError('Unexpected clipping wrapper relocation')
        name = names[fix.target[1]]
        if fix.relative:
            target = {'clip_graphics_line_': CLIP, 'dispatch_device_line_': DRAW}[name]
            value = (target - (CODE + fix.offset + 4)) & 0xffffffff
        else:
            value = verify.DATA_OFFSETS[name]
        code[fix.offset:fix.offset+4] = struct.pack('<I', value)
    return bytes(code)


def run(image, code, start, points, clipped, pattern, color, reject, mutate):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, 0x600000)
    cpu.mem_write(0, image[0x25600:0x25600+0x80000])
    cpu.mem_write(CODE, code)

    def put(address, fmt, *values):
        cpu.mem_write(address, struct.pack(fmt, *values))

    def read(address, fmt):
        return struct.unpack(fmt, cpu.mem_read(address, struct.calcsize(fmt)))[0]

    put(STACK, '<I', STOP)
    put(verify.DATA_OFFSETS['_line_pattern'], '<H', pattern)
    put(verify.DATA_OFFSETS['_drawing_color'], '<H', color & 65535)
    for reg, value in zip(ARGUMENTS, points):
        cpu.reg_write(reg, value & 0xffffffff)
    for reg, value in zip(SAVED, SAVED_VALUES):
        cpu.reg_write(reg, value)
    cpu.reg_write(r.UC_X86_REG_ESP, STACK)
    calls = []

    def callback(machine, address, _size, _user):
        if address == CLIP:
            pointers = [machine.reg_read(reg) for reg in ARGUMENTS]
            calls.append(('clip', tuple(read(p, '<h') for p in pointers)))
            if not reject:
                for pointer, value in zip(pointers, clipped):
                    put(pointer, '<H', value & 65535)
            if mutate:
                put(verify.DATA_OFFSETS['_line_pattern'], '<H', pattern ^ 0x55aa)
                put(verify.DATA_OFFSETS['_drawing_color'], '<H', (color + 1) & 65535)
            for reg in ARGUMENTS[1:]:
                machine.reg_write(reg, 0x12345678)
            machine.reg_write(ARGUMENTS[0], int(reject))
        elif address == DRAW:
            sp = machine.reg_read(r.UC_X86_REG_ESP)
            calls.append(('draw', tuple(machine.reg_read(reg) for reg in ARGUMENTS),
                          read(sp+4, '<I'), read(sp+8, '<I')))
        else:
            return
        sp = machine.reg_read(r.UC_X86_REG_ESP)
        ret = read(sp, '<I')
        machine.reg_write(r.UC_X86_REG_ESP, sp+4)
        machine.reg_write(r.UC_X86_REG_EIP, ret)

    def check_write(_cpu, _access, address, size, _value, _user):
        if not STACK-0x100 <= address < address+size <= STACK+4:
            raise ValueError(f'Unexpected clipping wrapper write at {address:#x}')

    cpu.hook_add(UC_HOOK_CODE, callback)
    cpu.hook_add(UC_HOOK_MEM_WRITE, check_write)
    cpu.emu_start(start, STOP, count=2000)
    assert cpu.reg_read(r.UC_X86_REG_EIP) == STOP
    assert cpu.reg_read(r.UC_X86_REG_ESP) == STACK+4
    assert tuple(cpu.reg_read(reg) for reg in SAVED) == SAVED_VALUES
    return cpu.reg_read(r.UC_X86_REG_EAX), calls


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('reference', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    image = args.reference.read_bytes()
    if hashlib.sha256(image).hexdigest() != TARGET_SHA256:
        raise ValueError('Unknown reference executable')
    code = bind_object(args.object.read_bytes())
    cases = []
    for pattern in (0, 1, 0x8000, 0xaaaa, 0xffff, 0x1234):
        for points, clipped in (((0, 0, 10, 10), (0, 0, 10, 10)),
                                ((0, 0, 10, 10), (1, -3, 9, 8)),
                                ((-32768, 32767, 0, 0), (32767, -32768, 1, 2)),
                                ((7, 9, 5, 3), (7, 8, 5, 3))):
            for reject in (False, True):
                for mutate in (False, True):
                    cases.append((points, clipped, pattern, -3, reject, mutate))
    rng = random.Random(551)
    def points():
        return tuple(rng.randrange(-32768, 32768) for _ in range(4))
    for _ in range(600):
        cases.append((points(), points(), rng.randrange(65536), rng.randrange(-32768, 32768),
                      False, bool(rng.randrange(2))))
    for case in cases:
        assert run(image, code, ORIGINAL, *case) == run(image, code, CODE, *case), case
    print(f'PASS: {len(cases)} graphics clipping wrapper cases')


if __name__ == '__main__':
    main()
