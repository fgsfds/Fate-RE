"""Exercise the compiled EGA and DAC paths with simulated INT 10h results."""
import argparse
from hashlib import sha256
from pathlib import Path
import struct

from unicorn import Uc, UC_ARCH_X86, UC_HOOK_CODE, UC_HOOK_INTR, UC_MODE_32
from unicorn import x86_const as r

from compare_exe import TARGET_SHA256
from verify_c_leaf import CODE_OFFSETS, DATA_OFFSETS, FUNCTION_ADDRESSES, LEAVES
from verify_c_suite import production_binder

READ = 'read_palette_entry_'
WRITE = 'write_palette_entry_'
LEGACY = FUNCTION_ADDRESSES['find_legacy_palette_index_']
STACK, STOP = 0x180000, 0x190000
BITS = bytes([0, 8, 1, 9])
PRIOR = 0x2468ac
INDEX = 0x8a


def exercise(address, code, adapter, mode, rgb, legacy, read):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, 0x300000)
    cpu.mem_write(address, code)
    cpu.mem_write(LEGACY, b'\xc3')
    cpu.mem_write(DATA_OFFSETS['_ega_component_bits'], BITS)
    cpu.mem_write(DATA_OFFSETS['_adapter_class'], struct.pack('<H', adapter))
    cpu.mem_write(DATA_OFFSETS['_video_mode'], struct.pack('<H', mode))
    cpu.mem_write(STACK, struct.pack('<I', STOP))
    cpu.reg_write(r.UC_X86_REG_ESP, STACK)
    cpu.reg_write(r.UC_X86_REG_EAX, 0x1234800f if read else INDEX)
    cpu.reg_write(r.UC_X86_REG_EDX, rgb)
    saved = {r.UC_X86_REG_EBX: PRIOR, r.UC_X86_REG_ECX: 0xabcdef12,
             r.UC_X86_REG_ESI: 0xfedcba, r.UC_X86_REG_EDI: 0x123456,
             r.UC_X86_REG_EBP: 0x98765432}
    for reg, value in saved.items():
        cpu.reg_write(reg, value)
    red, green, blue = rgb & 255, (rgb >> 8) & 255, (rgb >> 16) & 255
    interrupts, searches = [], []

    def bios(uc, number, _):
        if number != 0x10:
            raise ValueError('Unexpected palette interrupt')
        interrupts.append(tuple(uc.reg_read(reg) for reg in
                                (r.UC_X86_REG_EAX, r.UC_X86_REG_EBX,
                                 r.UC_X86_REG_CX, r.UC_X86_REG_DX)))
        uc.reg_write(r.UC_X86_REG_EBP if read else r.UC_X86_REG_BP, 0xabcd)
        if read:
            uc.reg_write(r.UC_X86_REG_ECX, 0xfedc0000 | green << 8 | blue)
            uc.reg_write(r.UC_X86_REG_EDX, 0x12340000 | red << 8 | 0x77)

    def search(uc, pc, size, _):
        searches.append(uc.reg_read(r.UC_X86_REG_EAX))
        uc.reg_write(r.UC_X86_REG_EAX, legacy)

    cpu.hook_add(UC_HOOK_INTR, bios)
    cpu.hook_add(UC_HOOK_CODE, search, begin=LEGACY, end=LEGACY)
    cpu.emu_start(address, STOP, count=100)
    dac = adapter in (4, 6, 7)
    expected, requests = [], []
    if read:
        saved[r.UC_X86_REG_EAX] = rgb if dac else (0 if adapter == 5 else PRIOR)
        saved[r.UC_X86_REG_EDX] = rgb
        if dac:
            expected.append((0x1015, 0xffff800f, 0xef12, 0x800f))
    elif dac:
        expected.append((0x1010, INDEX, (green << 8) | blue, red << 8))
    elif adapter == 5:
        if mode in (13, 14):
            requests.append(rgb)
            color = legacy if legacy <= 7 else legacy | 16
        else:
            color = 4 * BITS[red >> 4] + 2 * BITS[green >> 4] + BITS[blue >> 4]
        expected.append((0x1000, (color << 8) + INDEX, 0, 0))
    if (interrupts, searches) != (expected, requests):
        raise ValueError(f'Adapter {adapter}, mode {mode}, RGB {rgb:#x}: '
                         f'{interrupts}, {searches} instead of {expected}, {requests}')
    saved[r.UC_X86_REG_EIP] = STOP
    saved[r.UC_X86_REG_ESP] = STACK + 4
    for reg, value in saved.items():
        if cpu.reg_read(reg) != value:
            raise ValueError(f'Palette register {reg} returned {cpu.reg_read(reg):#x}, expected {value:#x}')


def check(exe, obj):
    if sha256(exe).hexdigest() != TARGET_SHA256:
        raise ValueError('Wrong reference executable')
    bind = production_binder(DATA_OFFSETS, FUNCTION_ADDRESSES, CODE_OFFSETS)
    cache, cases = {}, 0
    for name in (READ, WRITE):
        raw, size = LEAVES[name]
        address = raw - 0x25600
        code, _ = bind(obj, name, address, cache)
        if code != exe[raw:raw + size]:
            raise ValueError(f'{name} differs from the demo')
        for adapter in (3, 4, 5, 6, 7, 8):
            for mode, rgb, legacy in ((13, 0x2e0311, 7), (14, 0x08172f, 8),
                                      (15, 0x3e1227, 0), (16, 0x002f1f, 0)):
                exercise(address, bytes(code), adapter, mode, rgb, legacy, name == READ)
                cases += 1
    return cases


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    print(f'PASS: {check(args.executable.read_bytes(), args.object.read_bytes())} palette BIOS cases')
