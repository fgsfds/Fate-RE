"""Exercise map setup resets, all sprite-tag slots and the original loader handoff."""
from struct import pack, unpack
from check_fwrite_advance import subtraction_flags
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE, UC_HOOK_MEM_WRITE
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
    UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP, UC_X86_REG_ESP,
    UC_X86_REG_EIP, UC_X86_REG_EFLAGS,
)
from verify_c_leaf import DATA_OFFSETS

BASE, PREFIX, DATA, STACK = 0x27a8c, 148, 0x80000, 0x3ff000
LOAD_MAP, FAILURE, SUCCESS = 0x49f89, 0x27b25, 0x27b5e
SPRITES, COUNT, STRIDE = DATA+0x2040a0, 4096, 44
SAVED = (UC_X86_REG_EBX,UC_X86_REG_ECX,UC_X86_REG_EDX,UC_X86_REG_ESI,UC_X86_REG_EDI,UC_X86_REG_EBP)
POISON = (0x10203040,0x20304050,0x30405060,0x40506070,0x50607080,0x60708090)


def exercise(code,status,filename,cleanup=8,post_extra=False,post_maps=False):
    cpu=Uc(UC_ARCH_X86,UC_MODE_32);cpu.mem_map(0,0x400000)
    cpu.mem_write(BASE,code)
    cpu.mem_write(LOAD_MAP,b'\xc2'+pack('<H',cleanup))
    cpu.mem_write(STACK-160,b'\x93'*200)
    cpu.mem_write(STACK,pack('<I',0x2000))
    name=b'levels/sector13.map\x00'
    cpu.mem_write(filename-8,b'leftleft'+name+b'edgeedge')
    initial=bytes((i*73+19)%251+1 for i in range(COUNT*STRIDE))
    expected=bytearray(initial)
    for i in range(COUNT): expected[i*STRIDE+38:i*STRIDE+44]=b'\0'*6
    cpu.mem_write(SPRITES-8,b'leftleft'+initial+b'edgeedge')
    map_tables=((DATA+0x7dab8,501),(DATA+0x709dc,4096))
    map_initial=[]
    if post_maps:
        for address,count in map_tables:
            data=bytes((i*13+41)%251+1 for i in range(count*2))
            cpu.mem_write(address-8,b'leftleft'+data+b'edgeedge')
            map_initial.append(data)
    globals_=[(0x3d00,8,((2,b'\0\0'),)),(0x3dfc,20,((8,b'\0'*4),)),
              (0x770b8,32,((8,b'\0'*4),(16,b'\0'*4))),
              (0x7f86c,17,((8,b'\0'),)),(0x287e70,20,((8,pack('<I',17)),))]
    final_globals=[]
    for offset,length,changes in globals_:
        data=bytearray(b'\xa5'*length);cpu.mem_write(DATA+offset,bytes(data))
        for at,value in changes: data[at:at+len(value)]=value
        final_globals.append((DATA+offset,bytes(data)))
    outputs=((0x5ad9c,pack('<i',-12345)),(0x5ad5c,pack('<i',67890)),
             (0x5ad1c,pack('<i',-8192)),(0x6308c,pack('<h',1536)),(0x5acfc,pack('<h',17)))
    for offset,value in outputs: cpu.mem_write(DATA+offset-8,b'leftleft'+b'\xa5'*len(value)+b'edgeedge')
    cpu.reg_write(UC_X86_REG_EAX,filename);cpu.reg_write(UC_X86_REG_ESP,STACK)
    for reg,value in zip(SAVED,POISON): cpu.reg_write(reg,value)
    cpu.reg_write(UC_X86_REG_EFLAGS,0xad7)
    writes=[]
    watched={DATA+0x7f874,DATA+0x3d02,DATA+0x287e78,DATA+0x3e04,
             DATA+0x770c8,DATA+0x770c0,DATA+0x3d03,STACK-48}
    def written(_m,_access,address,size,value,_data):
        if address in watched or SPRITES<=address<SPRITES+COUNT*STRIDE or (post_maps and any(a<=address<a+n*2 for a,n in map_tables)):
            writes.append((address,size,value))
    cpu.hook_add(UC_HOOK_MEM_WRITE,written)
    expected_writes=[(DATA+0x7f874,1,0),(DATA+0x3d02,1,0),(DATA+0x287e78,4,17),
                     (DATA+0x3e04,4,0),(DATA+0x770c8,4,0),(DATA+0x770c0,4,0),
                     (STACK-48,4,0),(DATA+0x3d03,1,0)]
    for i in range(COUNT):
        expected_writes.extend(((SPRITES+i*STRIDE+40,2,0),(SPRITES+i*STRIDE+38,2,0),
                                (STACK-48,4,i+1),(SPRITES+i*STRIDE+42,2,0)))
    calls=[]
    def called(machine,_address,_size,_data):
        assert machine.reg_read(UC_X86_REG_ESP)==STACK-64
        assert machine.mem_read(STACK-64,12)==pack('<3I',BASE+PREFIX,DATA+0x6308c,DATA+0x5acfc)
        args=tuple(machine.reg_read(r) for r in (UC_X86_REG_EAX,UC_X86_REG_EDX,UC_X86_REG_EBX,UC_X86_REG_ECX))
        assert args==(filename,DATA+0x5ad9c,DATA+0x5ad5c,DATA+0x5ad1c)
        assert writes==expected_writes
        assert machine.mem_read(SPRITES-8,len(expected)+16)==b'leftleft'+expected+b'edgeedge'
        calls.append(args)
        if status!=-1:
            for offset,value in outputs: machine.mem_write(DATA+offset,value)
            if post_extra:
                loaded=bytearray(expected)
                for i in range(COUNT):
                    loaded[i*STRIDE+38:i*STRIDE+44]=pack('<3H',i%1000+1,(i*11)%30000+1,((i*17)|0x8000)&0xffff)
                machine.mem_write(SPRITES,bytes(loaded))
                for i in range(COUNT): loaded[i*STRIDE+42:i*STRIDE+44]=b'\0\0'
                expected[:]=loaded
                expected_writes.append((STACK-48,4,0))
                for i in range(COUNT):
                    expected_writes.extend(((SPRITES+i*STRIDE+42,2,0),(STACK-48,4,i+1)))
                if post_maps:
                    for address,count in map_tables:
                        expected_writes.append((STACK-48,4,0))
                        for i in range(count):
                            expected_writes.extend(((address+2*i,2,0xffff),(STACK-48,4,i+1)))
        for reg,value in ((UC_X86_REG_EAX,status&0xffffffff),(UC_X86_REG_EBX,0xdead1111),
                          (UC_X86_REG_ECX,0xdead2222),(UC_X86_REG_EDX,0xdead3333)):
            machine.reg_write(reg,value)
        machine.reg_write(UC_X86_REG_EFLAGS,0x202)
    cpu.hook_add(UC_HOOK_CODE,called,begin=LOAD_MAP,end=LOAD_MAP)
    seams=[];restores=[]
    def actor_seam(machine,_address,_size,_data):
        assert tuple(machine.reg_read(r) for r in (UC_X86_REG_EAX,UC_X86_REG_ESI,UC_X86_REG_ECX,UC_X86_REG_EDX,UC_X86_REG_EDI,UC_X86_REG_EBP))==(4096,4096,501,501,0xffffffff,4095)
        assert machine.reg_read(UC_X86_REG_ESP)==STACK-52
        assert unpack('<I',machine.mem_read(STACK-48,4))[0]==501
        assert machine.reg_read(UC_X86_REG_EFLAGS)&0x8d5==subtraction_flags(501,500,1)
        seams.append(1)
    def actor_restore(machine,_address,_size,_data):
        assert machine.reg_read(UC_X86_REG_ESP)==STACK-56
        assert machine.mem_read(STACK-56,4)==pack('<I',0x27bdc)
        assert tuple(machine.reg_read(r) for r in (UC_X86_REG_EAX,UC_X86_REG_EBX,UC_X86_REG_ECX,UC_X86_REG_EDX,UC_X86_REG_ESI,UC_X86_REG_EDI,UC_X86_REG_EBP))==(4096,0,501,0xffffffff,4096,0xffffffff,4096)
        assert writes==expected_writes
        for address,count in map_tables:
            assert machine.mem_read(address-8,count*2+16)==b'leftleft'+b'\xff'*(count*2)+b'edgeedge'
        restores.append(1)
        machine.reg_write(UC_X86_REG_EAX,0x1234aabb)
        machine.reg_write(UC_X86_REG_EFLAGS,0x202)
    if post_maps:
        assert post_extra
        cpu.hook_add(UC_HOOK_CODE,actor_seam,begin=0x27baf,end=0x27baf)
        cpu.mem_write(0x26749,b'\xc3')
        cpu.hook_add(UC_HOOK_CODE,actor_restore,begin=0x26749,end=0x26749)
    maps_done=post_maps and status!=-1
    extra_done=post_extra and status!=-1
    stop=FAILURE if status==-1 else (0x27bdc if post_maps else (0x27b87 if post_extra else SUCCESS))
    cpu.emu_start(BASE,stop,count=160000)
    assert len(calls)==1 and cpu.reg_read(UC_X86_REG_EIP)==stop
    assert cpu.reg_read(UC_X86_REG_ESP)==STACK-52
    assert cpu.reg_read(UC_X86_REG_EAX)==(0x1234aabb if maps_done else (4096 if extra_done else status&0xffffffff))
    assert tuple(cpu.reg_read(r) for r in (UC_X86_REG_EBX,UC_X86_REG_ECX,UC_X86_REG_EDX))==((0,501,0xffffffff) if maps_done else (0xdead1111,0xdead2222,0 if extra_done else 0xdead3333))
    assert cpu.reg_read(UC_X86_REG_ESI)==(4096 if extra_done else filename)
    assert tuple(cpu.reg_read(r) for r in (UC_X86_REG_EDI,UC_X86_REG_EBP))==((0xffffffff,4096) if maps_done else (POISON[-2],4095 if extra_done else POISON[-1]))
    assert cpu.mem_read(STACK-52,28)==pack('<7I',0x93939393,4096,*([0x93939393]*5))
    assert cpu.mem_read(STACK-24,28)==pack('<7I',*reversed(POISON),0x2000)
    assert cpu.mem_read(STACK-160,96)==b'\x93'*96 and cpu.mem_read(STACK+4,36)==b'\x93'*36
    assert cpu.mem_read(filename-8,len(name)+16)==b'leftleft'+name+b'edgeedge'
    for address,expected_ in final_globals: assert cpu.mem_read(address,len(expected_))==expected_
    for offset,value in outputs:
        expected_value=value if status!=-1 else b'\xa5'*len(value)
        assert cpu.mem_read(DATA+offset-8,len(value)+16)==b'leftleft'+expected_value+b'edgeedge'
    assert writes==expected_writes
    assert cpu.mem_read(SPRITES-8,len(expected)+16)==b'leftleft'+expected+b'edgeedge'
    flags=subtraction_flags(4096,4096,0) if extra_done else subtraction_flags(status&0xffffffff,0xffffffff,(status+1)&0xffffffff)
    assert cpu.reg_read(UC_X86_REG_EFLAGS)&0x8d5==(0 if maps_done else flags)
    if post_maps:
        assert seams==([1] if maps_done else []) and restores==([1] if maps_done else [])
        for (address,count),before in zip(map_tables,map_initial):
            after=b'\xff'*(count*2) if maps_done else before
            assert cpu.mem_read(address-8,count*2+16)==b'leftleft'+after+b'edgeedge'


def exercise_mode(code):
    registers=(UC_X86_REG_EAX,UC_X86_REG_EBX,UC_X86_REG_ECX,UC_X86_REG_EDX,
               UC_X86_REG_ESI,UC_X86_REG_EDI,UC_X86_REG_EBP,UC_X86_REG_ESP)
    for value in (0,0x100,0xff00,0x12345678,0xffff0000,0xffffffff,0x8000,0x80ff):
        cpu=Uc(UC_ARCH_X86,UC_MODE_32);cpu.mem_map(0,0x400000)
        cpu.mem_write(BASE+0x3e,code)
        cpu.mem_write(DATA+0x3d03-8,b'leftleft'+b'\xa5'+b'edgeedge')
        state=(0xdeadabef,0x11223344,0x22334455,value,0x44556677,0x55667788,0x66778899,STACK)
        for reg,before in zip(registers,state): cpu.reg_write(reg,before)
        cpu.reg_write(UC_X86_REG_EFLAGS,0xad7)
        cpu.emu_start(BASE+0x3e,BASE+0x44,count=1)
        assert tuple(cpu.reg_read(reg) for reg in registers)==state
        assert cpu.reg_read(UC_X86_REG_EFLAGS)==0xad7
        assert cpu.mem_read(DATA+0x3d03-8,17)==b'leftleft'+bytes(((value>>8)&255,))+b'edgeedge'


STORES=(('board_actor_map_store_',0x27b97,'_actor_sprite_index',501,UC_X86_REG_EDX,UC_X86_REG_EDI),
        ('board_sprite_map_store_',0x27bbf,'_sprite_actor_index',4096,UC_X86_REG_ESI,UC_X86_REG_EDX))


def exercise_store(code,spec):
    _symbol,entry,name,count,index_reg,value_reg=spec
    registers=(UC_X86_REG_EAX,UC_X86_REG_EBX,UC_X86_REG_ECX,UC_X86_REG_EDX,
               UC_X86_REG_ESI,UC_X86_REG_EDI,UC_X86_REG_EBP,UC_X86_REG_ESP)
    for index in (0,1,count//2,count-1):
        for value in (0,1,32767,-32768,-1):
            cpu=Uc(UC_ARCH_X86,UC_MODE_32);cpu.mem_map(0,0x400000);cpu.mem_write(entry,code)
            address=DATA+DATA_OFFSETS[name]
            before=bytes((i*13+41)%251+1 for i in range(count*2));expected=bytearray(before)
            expected[index*2:index*2+2]=pack('<h',value)
            cpu.mem_write(address-8,b'leftleft'+before+b'edgeedge')
            state={r:0x11223344+i*0x1010101 for i,r in enumerate(registers)}
            state[index_reg]=index;state[value_reg]=value&0xffffffff;state[UC_X86_REG_ESP]=STACK
            for reg,initial in state.items():cpu.reg_write(reg,initial)
            cpu.reg_write(UC_X86_REG_EFLAGS,0xad7)
            cpu.emu_start(entry,entry+8,count=1)
            assert all(cpu.reg_read(reg)==initial for reg,initial in state.items())
            assert cpu.reg_read(UC_X86_REG_EFLAGS)==0xad7
            assert cpu.mem_read(address-8,count*2+16)==b'leftleft'+expected+b'edgeedge'


def check(memory, reject):
    native = memory[BASE:0x27bdc]
    for status in (-1, 0, 7):
        for filename in (0x3512ab, 0x36abf1):
            exercise(native, status, filename, post_extra=True, post_maps=True)
    reject(exercise, native, -1, 0x3512ab, cleanup=4)
    mode = native[0x3e:0x44]
    exercise_mode(mode)
    reject(exercise_mode, mode[:1] + b'\x25' + mode[2:])
    for spec in STORES:
        entry = spec[1]
        store = memory[entry:entry + 8]
        exercise_store(store, spec)
        change = 0x34 if spec == STORES[0] else 0x1c
        reject(exercise_store, store[:2] + bytes([change]) + store[3:], spec)
