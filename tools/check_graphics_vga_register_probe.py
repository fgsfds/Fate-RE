"""Compare VGA register probing with modeled port responses."""
import argparse
import hashlib
from pathlib import Path
import struct

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE, UC_HOOK_INSN
from unicorn import x86_const as r
from compare_exe import TARGET_SHA256
from verify_c_leaf import parsed_leaf_object


def check(image, obj):
    if hashlib.sha256(image).hexdigest() != TARGET_SHA256:
        raise ValueError('Unexpected executable')
    segments, publics, _, _, fixups = parsed_leaf_object(obj)
    code = bytes(segments[1]['data'])
    if (publics != ((1, 0, 'probe_vga_registers_'),) or fixups
            or hashlib.sha256(code).hexdigest() != '80a4d0cd001ef0c81ab567ab4154474c8e4e4f6814046d05178fbf118508bd6c'):
        raise ValueError('Unexpected VGA probe object')
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, 0x400000)
    cpu.mem_write(0x7311f, image[0x7311f+0x25600:0x731c8+0x25600])
    cpu.mem_write(0x100000, code)
    events, state = [], {}
    def port_in(machine, port, size, _):
        if size != 1:
            raise ValueError('Unexpected port width')
        if port == 0x3d5:
            value = state['id'] << 4 if state['index'] == 0x30 else state['crtc']
        elif port == 0x3cd:
            value = state['bank']
        else:
            raise ValueError(f'Unexpected input port {port:#x}')
        events.append(('in', port, value))
        return value
    def port_out(machine, port, size, value, _):
        if size != 1:
            raise ValueError('Unexpected port width')
        value &= 255
        events.append(('out', port, value))
        if port == 0x3d4:
            state['index'] = value
        elif port == 0x3d5:
            if state['index'] == 0x33 and (state['crtc_writable'] or value == 0x22):
                state['crtc'] = value
        elif port == 0x3cd:
            if value == 0x77 or value == 0x55 and state['bank_mode'] >= 1 or value == 0xaa and state['bank_mode'] == 2:
                state['bank'] = value
        else:
            raise ValueError(f'Unexpected output port {port:#x}')
    stop = 0
    def exit_hook(machine, address, size, _):
        if address == stop:
            machine.emu_stop()
    cpu.hook_add(UC_HOOK_INSN, port_in, None, 1, 0, r.UC_X86_INS_IN)
    cpu.hook_add(UC_HOOK_INSN, port_out, None, 1, 0, r.UC_X86_INS_OUT)
    cpu.hook_add(UC_HOOK_CODE, exit_hook)
    cases = 0
    for ident in range(16):
        for bank_mode in range(3):
            for writable in (False, True):
                results = []
                for start in (0x7311f, 0x100000):
                    events.clear()
                    state.update(id=ident, index=0, crtc=0x22, bank=0x77,
                                 bank_mode=bank_mode, crtc_writable=writable)
                    cpu.mem_write(0x301000, struct.pack('<I', 0x110000))
                    cpu.reg_write(r.UC_X86_REG_ESP, 0x301000)
                    stop = 0x110000 if start == 0x100000 else (0x731c8 if ident not in (8, 9, 10) and bank_mode != 2 else 0x73262)
                    cpu.emu_start(start, 0x110001, count=300)
                    if cpu.reg_read(r.UC_X86_REG_EIP) != stop:
                        raise ValueError('VGA probe did not exit')
                    result = (0 if stop == 0x731c8 else cpu.reg_read(r.UC_X86_REG_EAX))
                    results.append((result, tuple(events), state['bank'], state['crtc']))
                if results[0] != results[1]:
                    raise ValueError(f'VGA probe differs for {ident}, {bank_mode}, {writable}')
                if ident in (8, 9, 10):
                    expected = 11
                elif bank_mode != 2:
                    expected = 0
                else:
                    expected = 6 if writable else 5
                result, _, bank, crtc = results[1]
                if (result, bank, crtc) != (expected, 0x77, 0x22):
                    raise ValueError(f'Unexpected result or register restore for {ident}, {bank_mode}, {writable}')
                cases += 1
    return cases


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    print(f'PASS: {check(args.executable.read_bytes(), args.object.read_bytes())} VGA cases')
