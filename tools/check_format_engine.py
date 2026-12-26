"""Check the rebuilt printf driver with a recording writer."""
import argparse
from pathlib import Path
from struct import pack, unpack
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX, UC_X86_REG_EIP,
    UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP, UC_X86_REG_ESP, UC_X86_REG_DS,
    UC_X86_REG_ES, UC_X86_REG_SS, UC_X86_REG_GDTR,
)
from check_start_hook import image
from verify_c_leaf import FUNCTION_ADDRESSES, RADIX_ALPHABET

PATTERN, PAYLOAD, CURSOR, ARGS, COUNT = 0x390000,0x390100,0x390200,0x390300,0x390400
STACK, STOP, CALLBACK = 0x3ff000,0x3fff00,0x3fff10
CONVERT = FUNCTION_ADDRESSES['convert_format_value_']

def mirror_alphabets(cpu, memory):
    # CS starts at 0x10000 in DOS. Mirror both local CODE tables for flat CS.
    for symbol in ('utoa_', 'ultoa_'):
        end = FUNCTION_ADDRESSES[symbol]
        start = end - len(RADIX_ALPHABET)
        cpu.mem_write(start - 0x10000, memory[start:end])


def format_cpu(memory):
    cpu = Uc(UC_ARCH_X86,UC_MODE_32)
    cpu.mem_map(0,len(memory))
    cpu.mem_write(0,memory)
    cpu.mem_write(0x1000,pack('<QQQ',0,0x00cf9a000000ffff,0x00cf92000000ffff))
    cpu.reg_write(UC_X86_REG_GDTR,(0,0x1000,23,0))
    for reg in (UC_X86_REG_DS,UC_X86_REG_ES,UC_X86_REG_SS):
        cpu.reg_write(reg,0x10)
    return cpu


def check(memory, pattern, expected, *, converted=None, args=b'', stores=(), payload=b''):
    cpu = format_cpu(memory)
    for offset,data in ((PATTERN,pattern+b'\0'),(CURSOR,pack('<I',ARGS)),(ARGS,args),
                        (COUNT,b'\xa5'*32),(STACK,pack('<I',STOP)),(CALLBACK,b'\xc3'),(PAYLOAD,payload)):
        if data:
            cpu.mem_write(offset,data)
    output = bytearray()
    if converted is not None:
        cpu.mem_write(CONVERT, b'\xc3')
    else:
        mirror_alphabets(cpu, memory)
    conversions = iter(converted or ())

    def dword(address):
        return unpack('<I',cpu.mem_read(address,4))[0]

    def visit(cpu,address,size,context):
        if address == CALLBACK:
            state = cpu.reg_read(UC_X86_REG_EAX)
            output.append(cpu.reg_read(UC_X86_REG_EDX))
            cpu.mem_write(state+16,pack('<I',dword(state+16)+1))
        if address == CONVERT and converted is not None:
            state = cpu.reg_read(UC_X86_REG_EBX)
            kind = cpu.mem_read(state+21,1)
            want,text,prefix,zeros = next(conversions)
            assert kind==want
            length = len(text)//2 if want==b's' and cpu.mem_read(state+20,1)[0]&0x20 else len(text)
            spaced = max(0,dword(state+4)-length-len(prefix)-zeros)
            cpu.mem_write(state+4,pack('<III',spaced,length,zeros))
            cpu.mem_write(state+23,prefix+b'\0')
            cpu.mem_write(PAYLOAD,text+b'\0')
            cpu.reg_write(UC_X86_REG_EAX,PAYLOAD)
            cpu.reg_write(UC_X86_REG_EDX,0x10)

    cpu.hook_add(UC_HOOK_CODE,visit)
    for reg,val in ((UC_X86_REG_EAX,0x39a000),(UC_X86_REG_EDX,PATTERN),(UC_X86_REG_EBX,CURSOR),
                    (UC_X86_REG_ECX,CALLBACK),(UC_X86_REG_ESP,STACK)):
        cpu.reg_write(reg,val)
    preserved = (UC_X86_REG_ESI,UC_X86_REG_EDI,UC_X86_REG_EBP)
    for reg in preserved:
        cpu.reg_write(reg,0x12300000+reg)
    cpu.emu_start(FUNCTION_ADDRESSES['format_engine_'],STOP,count=20000)
    assert cpu.reg_read(UC_X86_REG_EIP)==STOP and cpu.reg_read(UC_X86_REG_ESP)==STACK+4
    assert cpu.reg_read(UC_X86_REG_ES)==0x10 and all(cpu.reg_read(r)==0x12300000+r for r in preserved)
    assert bytes(output)==expected and cpu.reg_read(UC_X86_REG_EAX)==len(expected),(pattern,output)
    assert next(conversions,None) is None
    assert dword(CURSOR)==ARGS+len(args)
    for offset,value in stores:
        assert cpu.mem_read(COUNT+offset,len(value))==value


def check_stream(memory, flags, *, allocate=False, error=None):
    """Run the real formatter, driver and private callback. Record just the stream I/O."""
    stream = 0x39a000
    cpu = format_cpu(memory)
    cpu.mem_write(stream + 8, pack('<II', 0 if allocate else PAYLOAD, flags))
    cpu.mem_write(PATTERN, b'ab\0')
    cpu.mem_write(CURSOR, pack('<I', ARGS))
    cpu.mem_write(STACK, pack('<I', STOP))
    calls = {FUNCTION_ADDRESSES[s]: s for s in ('__ioalloc_', 'fputc_', '__flush_')}
    for address in calls:
        cpu.mem_write(address, b'\xc3')

    expected = flags & ~0x30
    temporary = bool(flags & 0x400)
    events = []

    def visit(cpu, address, size, context):
        name = calls.get(address)
        if not name:
            return
        arg = cpu.reg_read(UC_X86_REG_EAX)
        state, = unpack('<I', cpu.mem_read(stream + 12, 4))
        if name == 'fputc_':
            assert cpu.reg_read(UC_X86_REG_EDX) == stream
            events.append((arg, state))
        else:
            assert arg == stream
            events.append((name, state))
            if name == '__ioalloc_':
                cpu.mem_write(stream + 8, pack('<I', PAYLOAD))
        if name == error:
            cpu.mem_write(stream + 12, pack('<I', state | 0x20))

    cpu.hook_add(UC_HOOK_CODE, visit)
    for reg, value in ((UC_X86_REG_EAX, stream), (UC_X86_REG_EDX, PATTERN),
                       (UC_X86_REG_EBX, CURSOR), (UC_X86_REG_ESP, STACK)):
        cpu.reg_write(reg, value)
    cpu.emu_start(FUNCTION_ADDRESSES['__fprtf_'], STOP, count=20000)
    assert cpu.reg_read(UC_X86_REG_EIP) == STOP and cpu.reg_read(UC_X86_REG_ESP) == STACK + 4
    active = (expected & ~0x400) | 0x100 if temporary else expected
    write_error = 0x20 if error == 'fputc_' else 0
    trace = [('__ioalloc_', expected)] if allocate else []
    trace.extend([(ord('a'), active), (ord('b'), active | write_error)])
    if temporary:
        trace.append(('__flush_', expected | write_error))
    assert events == trace, events
    assert cpu.reg_read(UC_X86_REG_EAX) == (0xffffffff if error else 2)
    assert cpu.mem_read(stream + 12, 4) == pack('<I', flags | (0x20 if error else 0))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("executable", type=Path)
    memory = image(parser.parse_args().executable.read_bytes())
    check(memory, b'',b'')
    check(memory, b'Fate DOS',b'Fate DOS')
    check(memory, b'hi%',b'hi')
    check(memory, b'%%!',b'%!',converted=((b'%',b'%',b'',0),))
    check(memory, b'%6d',b'    42',converted=((b'd',b'42',b'',0),))
    check(memory, b'%+08d',b'+0000042',converted=((b'd',b'42',b'+',0),))
    check(memory, b'%#8.4x',b'  0x002a',converted=((b'x',b'2a',b'0x',2),))
    check(memory, b'%-7s',b'hi     ',converted=((b's',b'hi',b'',0),))
    check(memory, b'%ws',b'ab',converted=((b's',b'a\0b\0',b'',0),))
    check(memory, b'abc%hn|%Fn|%ln|%Nn!',b'abc|||!',
          args=pack('<IIIII',COUNT,COUNT+4,0x10,COUNT+8,COUNT+12),
          stores=((0,pack('<H',3)+b'\xa5\xa5'),(4,pack('<III',4,5,6))))
    check(memory, b'%08d', b'-0000042', args=pack('<i', -42))
    check(memory, b'%12.10d', b'  0000000042', args=pack('<i', 42))
    check(memory, b'%*.*d', b'0042    ', args=pack('<iii', -8, 4, 42))
    check(memory, b'%*.*d', b'    42', args=pack('<iii', 6, -1, 42))
    check(memory, b'%#.5X', b'0X00ABC', args=pack('<I', 0xabc))
    check(memory, b'%o/%u', b'77/63', args=pack('<II', 63, 63))
    check(memory, b'%hd/%hu', b'-123/65413', args=pack('<II', 0xdeadff85, 0xdeadff85))
    check(memory, b'[%.0u]', b'[]', args=pack('<I', 0))
    check(memory, b'%8.3s', b'     Fat', args=pack('<I', PAYLOAD), payload=b'Fate\0')
    check(memory, b'%Fs', b'Fate', args=pack('<II', PAYLOAD, 0x10), payload=b'Fate\0')
    check(memory, b'%FP', b'0010:000ABCDE', args=pack('<II', 0xabcde, 0x10))
    check(memory, b'%hf', b'1.5000', args=pack('<I', 0x18000))
    check(memory, b'%.2hf', b'2.00', args=pack('<I', 0x1ffff))
    check(memory, b'%.3hf', b'-1.500', args=pack('<i', -0x18000))
    check(memory, b'%c%?', b'Z?', args=pack('<I', ord('Z')))
    check_stream(memory, 0x132)
    check_stream(memory, 0x412, allocate=True)
    check_stream(memory, 0x102, error='fputc_')
    check_stream(memory, 0x412, error='__flush_')
    print('PASS: 25 printf output, conversion and %n scenarios, 4 stream scenarios')
