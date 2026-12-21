"""Exercise editor mode changes, stereo setup and banked framebuffer copies."""
import argparse
from pathlib import Path
from struct import pack, unpack

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE, UC_HOOK_INSN, UC_HOOK_INTR
from unicorn import x86_const as r

from check_start_hook import DS, image
from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES, LEAVES, bind_leaf_details


MODES = ('qsetmode640350_', 'qsetmode640480_')
STEREO = ('stereoinit_', 'stereoblit_')
SOURCE, SCREEN, STACK, STOP = 0x410000, 0xa0000, 0x4ff000, 0x4fff00
PIXELS = bytes((i * 17 + (i >> 9)) & 255 for i in range(65536))
BLANK = b'\xa5' * 65536
REGS = (r.UC_X86_REG_EAX, r.UC_X86_REG_EDX, r.UC_X86_REG_EBX, r.UC_X86_REG_ECX)


def check(executable, build):
    original = image(executable)
    offsets = {name: DS + value for name, value in DATA_OFFSETS.items()}
    entries, bodies = {}, {}
    for symbols, filename in ((MODES, 'editor16.obj'), (STEREO, 'stereo.obj')):
        obj = (build / filename).read_bytes()
        for name in symbols:
            start, size = LEAVES[name]
            entry = entries[name] = start - 0x25600
            code, _ = bind_leaf_details(obj, name, offsets, address=entry, functions=FUNCTION_ADDRESSES)
            if code != original[entry:entry + size]:
                raise ValueError(f'Unexpected linked bytes for {name}')
            bodies[entry] = code

    for replacements in ({}, bodies):
        cpu = Uc(UC_ARCH_X86, UC_MODE_32)
        cpu.mem_map(0x10000, 0x4f0000)
        cpu.mem_write(0x10000, original[0x10000:])
        cpu.mem_write(SOURCE, PIXELS)
        for entry, code in replacements.items():
            cpu.mem_write(entry, code)
        events = []
        cases = 0

        def set_value(name, value):
            cpu.mem_write(offsets['_' + name], pack('<i', value))

        def value(name):
            return unpack('<i', cpu.mem_read(offsets['_' + name], 4))[0]

        def bios(machine, number, _):
            events.append(('bios', number, machine.reg_read(REGS[0])))

        def write(machine, port, width, data, _):
            events.append((port, width, data))

        def read(machine, port, width, _):
            events.append(('in', port, width))
            return pattern

        def timing(machine, address, size, _):
            # The timing routine has its own port fixture. Check this call's
            # four register and two stack arguments and perform its RET 8.
            sp = machine.reg_read(r.UC_X86_REG_ESP)
            after, arg5, arg6 = unpack('<III', machine.mem_read(sp, 12))
            events.append(('timing', *(machine.reg_read(reg) for reg in REGS), arg5, arg6))
            machine.reg_write(r.UC_X86_REG_ESP, sp + 12)
            machine.reg_write(r.UC_X86_REG_EIP, after)

        cpu.hook_add(UC_HOOK_INTR, bios)
        cpu.hook_add(UC_HOOK_INSN, write, None, 1, 0, r.UC_X86_INS_OUT)
        cpu.hook_add(UC_HOOK_INSN, read, None, 1, 0, r.UC_X86_INS_IN)
        address = FUNCTION_ADDRESSES['setverts_']
        cpu.hook_add(UC_HOOK_CODE, timing, begin=address, end=address)

        def run(name, expected, page=0):
            nonlocal cases
            cpu.mem_write(STACK, pack('<I', STOP))
            cpu.reg_write(r.UC_X86_REG_ESP, STACK)
            cpu.reg_write(r.UC_X86_REG_EAX, page)
            cpu.reg_write(r.UC_X86_REG_EDX, SOURCE)
            cpu.mem_write(SCREEN, BLANK)
            events.clear()
            cpu.emu_start(entries[name], STOP, count=25000)
            if cpu.reg_read(r.UC_X86_REG_EIP) != STOP or cpu.reg_read(r.UC_X86_REG_ESP) != STACK + 4:
                raise ValueError(f'Bad return from {name}')
            if events != expected:
                raise ValueError(f'Unexpected {name} port trace {events}')
            cases += 1

        def crtc(index, data, read_back=False):
            trace = [(0x3d4, 1, index)]
            if read_back:
                trace.append(('in', 0x3d5, 1))
            return trace + [(0x3d5, 1, data & 255)]

        for pattern in (0, 0x55, 0xaa, 255):
            run('stereoinit_', [('timing', 510, 487, 0, 479, 12, 479)] +
                crtc(0x38, 0x48) + crtc(0x39, 0xa5) + crtc(0x31, pattern | 9, True) +
                crtc(9, pattern & 0xfe, True))
            for height, name in zip((350, 480), MODES):
                tall = height == 480
                for current in (200, height):
                    for fps in (0, 7):
                        for key, number in (('qsetmode', current), ('stereofps', fps),
                                            ('pageoffset', -1), ('ydim16', -1)):
                            set_value(key, number)
                        trace = [('bios', 0x10, 0x12 if tall else 0x10)]
                        if tall:
                            trace += [(0x3d4, 2, 0x4f18)] + crtc(7, pattern | 16, True)
                            trace += crtc(9, pattern & 0xbf, True)
                        trace += [(0x3d4, 2, 0x2d0c if tall else 12), (0x3ce, 2, 0xf00),
                                  (0x3ce, 2, 0xf01)]
                        if tall:
                            trace += [(0x3ce, 2, 0x800), (0x3ce, 2, 0xff08)]
                        trace += [(0x3ce, 2, 0), (0x3ce, 2, 0xff08)]
                        run(name, [] if current == height else trace)
                        state = tuple(value(k) for k in ('qsetmode', 'stereofps', 'pageoffset', 'ydim16'))
                        expected = ((height, fps, -1, -1) if current == height else
                                    (height, int(bool(fps)), 92160 if tall else 0, 336 if tall else 350))
                        if state != expected:
                            raise ValueError(f'Unexpected mode state {state}')

        for page in (0, 7, 255):
            set_value('page', page)
            for width in (-1, 0, 1, 320):
                set_value('stereopixelwidth', width)
                for second in (0, 1):
                    expected, trace = bytearray(BLANK), []
                    if width >= 0:
                        if second:
                            trace = crtc(0x35, page + 1) + crtc(0x35, page + 2)
                            expected[16384:] = PIXELS[:49152]
                            expected[:14848] = PIXELS[49152:64000]
                        else:
                            trace = crtc(0x35, page)
                            expected[:64000] = PIXELS[width:width + 64000]
                    run('stereoblit_', trace, second)
                    if cpu.mem_read(SCREEN, 65536) != expected:
                        raise ValueError(f'Unexpected stereo copy for {page}, {width}, {second}')
    return cases


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('build', type=Path)
    args = parser.parse_args()
    print(f'PASS: {check(args.executable.read_bytes(), args.build)} editor and stereo video cases')
