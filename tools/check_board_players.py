"""Exercise the complete player loop against ordered state access and owner registers."""
from struct import pack,unpack
from check_fwrite_advance import subtraction_flags
from unicorn import Uc,UC_ARCH_X86,UC_MODE_32,UC_HOOK_MEM_READ,UC_HOOK_MEM_WRITE,UC_MEM_WRITE
from unicorn.x86_const import *

BASE=0x27bdc;END=0x27d05;DATA=0x80000;STACK=0x3ff000
FIELDS={'x':0x5ad9c,'y':0x5ad5c,'z':0x5ad1c,'angle':0x6308c,'sector':0x5acfc,
        'status':0x6319c,'height':0x5ae1c,'state_a':0x630bc,'state_b':0x62edc,
        'previous_sector':0x5acdc,'mode':0x62f1c,'horizon':0x62f8c,'sprite':0x62f2c,
        'old_x':0x2caac,'old_y':0x2caec,'old_z':0x2ca6c,'short_a':0x6304c,
        'short_b':0x6317c,'old_horizon':0x2ca2c,'old_height':0x2cb2c,'old_angle':0x209fc,
        'presentation':0x287e90,'minimum':0x7ded8}
SHORT={'angle','sector','previous_sector','sprite','short_a','short_b','old_angle','presentation','minimum'}


def exercise(code,width,values):
    memory=bytearray(b'\xa5'*0x290000)
    def size(name):return 1 if name=='mode' else (2 if name in SHORT else 4)
    def address(name,index=0):return FIELDS[name]+size(name)*index
    for name,value in zip(('x','y','z','angle','sector'),values):
        n=size(name);memory[address(name):address(name)+n]=(value&((1<<(8*n))-1)).to_bytes(n,'little')
    memory[FIELDS['presentation']:FIELDS['presentation']+2]=pack('<H',width)
    before=bytes(memory);events=[];index=0
    def read(name):
        at=address(name);n=size(name);v=int.from_bytes(memory[at:at+n],'little');events.append(('r',DATA+at,n,v));return v
    def write(name,i,v):
        at=address(name,i);n=size(name);v&=(1<<(8*n))-1;memory[at:at+n]=v.to_bytes(n,'little');events.append(('w',DATA+at,n,v))
    def put_index(v):events.append(('w',STACK+4,4,v))
    def get_index(v):events.append(('r',STACK+4,4,v))
    put_index(0)
    for i in range(16):
        get_index(i)
        x=read('x');angle=read('angle')
        for name,v in (('status',1000),('x',x),('angle',angle),('state_a',0),('height',768),('state_b',0)):write(name,i,v)
        y=read('y');sector=read('sector')
        for name,v in (('y',y),('sector',sector),('previous_sector',sector),('mode',3),('horizon',100)):write(name,i,v)
        w=read('presentation');write('sprite',i,0xffff);z=read('z');write('minimum',0,w+1)
        write('old_x',i,read('x'));y=read('y');write('z',i,z);write('old_y',i,y)
        z=read('z');write('short_a',i,0);write('old_z',i,z)
        horizon=read('horizon');write('short_b',i,0);write('old_horizon',i,horizon)
        height=read('height');write('old_height',i,height);write('old_angle',i,read('angle'));put_index(i+1)
    get_index(16)
    cpu=Uc(UC_ARCH_X86,UC_MODE_32);cpu.mem_map(0,0x400000);cpu.mem_write(BASE,code);cpu.mem_write(DATA,before)
    frame=b'\x93'*28;cpu.mem_write(STACK,frame)
    regs=(UC_X86_REG_EAX,UC_X86_REG_EBX,UC_X86_REG_ECX,UC_X86_REG_EDX,UC_X86_REG_ESI,UC_X86_REG_EDI,UC_X86_REG_EBP)
    for reg,value in zip(regs,(0x1234aabb,0,501,0xffffffff,4096,0xffffffff,4096)):cpu.reg_write(reg,value)
    cpu.reg_write(UC_X86_REG_ESP,STACK);cpu.reg_write(UC_X86_REG_EFLAGS,0x202)
    actual=[]
    def access(machine,kind,at,n,value,_data):
        if DATA<=at<DATA+len(memory) or at==STACK+4:
            value=value if kind==UC_MEM_WRITE else int.from_bytes(machine.mem_read(at,n),'little')
            actual.append(('w' if kind==UC_MEM_WRITE else 'r',at,n,value))
    cpu.hook_add(UC_HOOK_MEM_READ|UC_HOOK_MEM_WRITE,access)
    cpu.emu_start(BASE,END,count=2000)
    assert cpu.reg_read(UC_X86_REG_EIP)==END
    assert actual==events,'Ordered player memory accesses differ'
    assert cpu.mem_read(DATA,len(memory))==memory,'Player memory/canaries differ'
    assert tuple(cpu.reg_read(r) for r in regs)==(16,768,0,15,1000,0xffffffff,0)
    assert cpu.reg_read(UC_X86_REG_ESP)==STACK
    assert cpu.mem_read(STACK,28)==frame[:4]+pack('<I',16)+frame[8:]
    assert cpu.reg_read(UC_X86_REG_EFLAGS)&0x8d5==subtraction_flags(16,16,0)


def projections(memory):
    registers=(UC_X86_REG_EAX,UC_X86_REG_EBX,UC_X86_REG_ECX,UC_X86_REG_EDX,UC_X86_REG_ESI,UC_X86_REG_EDI,UC_X86_REG_EBP,UC_X86_REG_ESP)
    cases=0
    # Entry, instruction size and expected partial-register operation.
    for at, size, op in (
        (0x27c5d, 6, 'mode'),
        (0x27c71, 8, 'sprite'),
        (0x27c6a, 7, 'width'),
        (0x27c79, 1, 'next_width'),
        (0x27ce3, 6, 'angle'),
        (0x27ce9, 8, 'old_angle'),
        (0x27cf1, 2, 'index'),
    ):
        code = memory[at:at + size]
        tests=(0,1,0x7fffffff,0x80000000,0xffffffff) if op in ('next_width','index') else (0,1,0x12345678,0xffff0000,0xffffffff)
        if op=='sprite':tests=(0,1,32767,0xffff8000,0xffffffff)
        for index in (0,1,15):
            for value in tests:
                cpu=Uc(UC_ARCH_X86,UC_MODE_32);cpu.mem_map(0,0x400000)
                cpu.mem_write(at, code)
                state={r:(0x11223344+i*0x1010101)&0xffffffff for i,r in enumerate(registers)};state[UC_X86_REG_ESP]=STACK
                before=b'\xa5'*0x290000;expected=bytearray(before);cpu.mem_write(DATA,before)
                initial_flags=0xad7 if index==0 else 0xad6
                flags=initial_flags
                if op=='mode':
                    state[UC_X86_REG_EAX]=index;state[UC_X86_REG_ECX]=value;expected[0x62f1c+index]=(value>>8)&255
                elif op=='sprite':
                    state[UC_X86_REG_EAX]=index;state[UC_X86_REG_EDI]=value;offset=0x62f2c+index*2;expected[offset:offset+2]=pack('<H',value&0xffff)
                elif op in ('width','angle'):
                    reg=UC_X86_REG_EBX if op=='width' else UC_X86_REG_EAX;state[reg]=value
                    offset=0x287e90 if op=='width' else 0x6308c;low=(index*4091+0x8001)&0xffff
                    cpu.mem_write(DATA+offset,pack('<H',low));expected[offset:offset+2]=pack('<H',low)
                elif op=='old_angle':
                    state[UC_X86_REG_EDX]=index;state[UC_X86_REG_EAX]=value;offset=0x209fc+index*2;expected[offset:offset+2]=pack('<H',value&0xffff)
                elif op=='next_width':state[UC_X86_REG_EBX]=value
                elif op=='mode_high':state[UC_X86_REG_ECX]=value
                elif op=='index':state[UC_X86_REG_EDX]=value
                else:raise AssertionError(op)
                final=dict(state)
                if op in ('width','angle'):final[reg]=(value&0xffff0000)|low
                elif op=='index':final[UC_X86_REG_EAX]=value
                elif op=='mode_high':final[UC_X86_REG_ECX]=(value&0xffff00ff)|0x300
                elif op=='next_width':
                    result=(value+1)&0xffffffff;final[UC_X86_REG_EBX]=result
                    flags=(flags&~0x8d4)|(4 if (result&255).bit_count()%2==0 else 0)|(16 if (value&15)==15 else 0)|(64 if result==0 else 0)|(128 if result&0x80000000 else 0)|(2048 if value==0x7fffffff else 0)
                for reg,v in state.items():cpu.reg_write(reg,v)
                cpu.reg_write(UC_X86_REG_EFLAGS,initial_flags);cpu.emu_start(at,at+len(code),count=3)
                assert all(cpu.reg_read(r)==v for r,v in final.items()),op
                assert cpu.reg_read(UC_X86_REG_EFLAGS)&0x8d5==flags&0x8d5,op
                assert cpu.mem_read(DATA,len(expected))==expected,op
                cases+=1
    return cases


def check(memory, reject):
    native = memory[BASE:END]
    for width in (0, 1, 99, 32767, 32768, 65534, 65535):
        for values in ((-12345, 67890, -8192, 1536, 17), (0, 0, 0, -32768, -1),
                       (-2147483648, 2147483647, -1, 32767, 0)):
            exercise(native, width, values)
    assert projections(memory) == 105
    wrong = bytearray(native)
    wrong[0x27c26 - BASE + 1] = 0x14
    reject(exercise, bytes(wrong), 0, (-12345, 67890, -8192, 1536, 17))
    bad = bytearray(memory)
    bad[0x27c5d + 1] = 0x88
    reject(projections, bytes(bad))
