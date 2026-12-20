"""Check menu rendering with text, sprite drawing and strlen stubs."""
import argparse
from itertools import product
from pathlib import Path
from struct import pack, unpack, pack_into
from differential import Machine, Contract, Region, REGISTERS
from unicorn import UC_HOOK_CODE, UcError, Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_MEM_WRITE
from unicorn.x86_const import UC_X86_REG_EIP
from le_fixups import read_le_fixups, pointer_range

ENTRY, TABLE, GROUP_SIZE = 0x38ac0, 0x38aa4, 1560
DS, HEAP, STACK, STOP = 0x80000, 0x320000, 0x3f0000, 0x3fff00
TEXT, TILE, LENGTH, RETURN = 0x386d3, 0x57181, 0x60381, 0x386cd
WIDTHS, HEIGHTS, PLAIN_HEIGHTS = (5,7,9), (11,17,23), (13,21,29)
IDENTITIES = dict(options=0x174010,difficulty=0x1745d0,demo=0x17455c,
                  help=0x17456c,confirm=0x173fe8,controller=0x1740d0,
                  mouse=0x1745bc,mouse_buttons=0x1745b0,audio=0x1745e8,
                  limits=0x174608,extra_help=0x174580,keys=0x1741e0,pause=0x174028)
TITLES = dict(options=0x823,difficulty=0x82f,demo=0x82e,help=0x830,
              confirm=0x832,controller=0x833,mouse=0x833,mouse_buttons=0x833)
s32 = lambda n: (n&0xffffffff)-(0x100000000 if n&0x80000000 else 0)
s16 = lambda n: (n&0xffff)-(0x10000 if n&0x8000 else 0)
u32 = lambda n: n&0xffffffff

def row(kind=0,font=1,caption=b'ABC',**changes):
    r=dict(kind=kind,font=font,caption=caption,flags=1,value=0,limit=10,x=-17,y=23)
    r.update(changes)
    return r

def cases():
    result=[]
    def add(name,rows=None,**changes):
        c=dict(name=name,rows=rows or [row()],selected=0,heading=0,identity=None,
               editing=0,phase=0,width=101)
        c.update(changes)
        result.append(c)
    add('seven_types',[row(k,1+(k%2),bytes([65+k])*(k+1)) for k in range(7)],selected=3)
    add('font_zero_plain',[row(0,0)])
    add('font_zero_other',[row(k,0) for k in range(1,7)],selected=4)
    add('unknown_types',[row(7),row(0xffff,2),row(0x8002)],selected=0x43210000)
    add('disabled',[row(flags=0),row(1,flags=0),row(5,flags=2)],selected=1,editing=1,phase=2)
    add('all_disabled',[row(flags=0),row(2,flags=0)],selected=1)
    add('toggle_values',[row(1,value=0),row(1,2,value=-1)],selected=1)
    add('sliders',[row(2,limit=0,value=77),row(2,limit=10,value=-5),
                   row(2,limit=-8,value=5)],selected=2)
    add('pause_spacing',[row(),row()],identity='pause')
    for ident in ('audio','limits','extra_help','keys'):
        add('start_'+ident,identity=ident)
    for ident in (*TITLES,None):
        add('title_'+str(ident),heading=0x820,identity=ident)
    for heading in (0x874,0x875,0x876,-1):
        add('heading_'+str(heading),heading=heading)
    for phase in (-3,1,2,0x7fffffff):
        add('cursor_'+str(phase),editing=1,phase=phase)
    add('cursor_edit_not_one',editing=2,phase=2)
    add('zero_count',count=0)
    add('negative_count',count=-1)
    add('disabled_first_font_zero',[row(font=0,flags=0),row(6,2)],selected=1)
    return result

def initial_y(case):
    if case['rows'][0]['font']==0:
        return 0
    ident=case['identity']
    if ident in ('audio','limits'):
        return 16
    if ident in ('extra_help','keys'):
        return 200-(3 if ident=='extra_help' else 2)*HEIGHTS[1]-(HEIGHTS[1]//4)
    return 100

def expected(case,advances=None):
    calls=[]
    advances=[] if advances is None else advances
    def tile(x,y,zoom,number,shade=0,flags=0x12):
        calls.append(('tile',s32(x<<16),s32(y<<16),zoom,0,number,shade,0,flags,0,0,639,399))
    heading=s16(case['heading'])
    if heading:
        tile(0,75 if heading in (0x820,0x874,0x875) else 0,65536,heading,flags=0x92)
    if heading==0x820:
        tile(0,75,65536,TITLES.get(case['identity'],0x822),flags=0x92)
    y=initial_y(case)
    changes=[]
    for i,r in enumerate(case['rows'][:max(0,case.get('count',len(case['rows'])))]):
        if not r['flags']:
            advances.append((i,y,False))
            continue
        font,kind,text=r['font'],r['kind'],r['caption']
        shade=-1 if case['selected']==i else 8
        changed=dict(y=s16(y)) if font else {}
        def draw(x,at_y,caption=text):
            calls.append(('text',x,at_y,shade,caption,font))
        if case['editing']==1 and case['selected']==i and case['phase']>=2:
            tile(164,y-2,16384,0x2a2,-32)
        if kind not in range(1,7):
            if font==0:
                draw(r['x'],r['y'])
            else:
                draw(160-(len(text)*WIDTHS[font]//2),y)
                step=PLAIN_HEIGHTS[font]
                y+=step-(step//8 if case['identity']=='pause' else 0)
        else:
            if kind in (2,3,4):
                x=160-(len(text)*WIDTHS[font]//2)
            elif kind in (1,5):
                x=32+WIDTHS[font]
            else:
                x=320-len(text)*WIDTHS[font]-WIDTHS[font]
            changed['x']=s16(x)
            draw(x,y)
            if kind==1:
                text=b'ON ' if r['value'] else b'OFF'
                draw(288-len(text)*WIDTHS[font]-WIDTHS[font],y,text)
            if kind==2:
                y+=HEIGHTS[font]
                x=160-(case['width']//2)
                tile(x,y,65536,0x876)
                if r['limit']:
                    spacing=abs(case['width']-8)//abs(r['limit'])
                    if (case['width']-8<0)!=(r['limit']<0):
                        spacing=-spacing
                    x=s32(x+spacing*r['value'])
                tile(x+3,y+1,65536,0x877)
            y+=HEIGHTS[font]
        changes.append((i,changed))
        advances.append((i,y,kind not in range(1,7)))
    return calls,changes

def linked_body(executable):
    code=bytearray(executable[TABLE+0x25600:TABLE+0x25600+GROUP_SIZE])
    assert len(code)==GROUP_SIZE
    for offset,target in pointer_range(read_le_fixups(executable)['pointers'],TABLE,GROUP_SIZE).items():
        code[offset:offset+4]=pack('<I',target)
    return bytes(code)

def exercise(code,case,*,unit=None,visited=None):
    m=Machine(Contract(ENTRY,STOP,STACK,8),code,
              (Region('entries',HEAP,0x2000),Region('menu_y',DS+0x12ddc,4)),code_address=TABLE)
    m.add_code(RETURN,bytes.fromhex('5d5f5ec20400'))
    m.write(HEAP,b'\xa5'*0x2000)
    rows=DS+IDENTITIES[case['identity']] if case['identity'] else HEAP
    pointers=[]
    for i,r in enumerate(case['rows']):
        address=HEAP+0x400+i*0x40
        caption=HEAP+0x1000+i*0x40
        pointers.append(address)
        m.write(caption,r['caption']+b'\0')
        m.write(address,pack('<BHIiihhh',r['flags'],r['kind'],caption,
                             r['value'],r['limit'],r['x'],r['y'],r['font']))
    m.write(rows,pack('<'+'I'*len(pointers),*pointers))
    m.write(DS+0x12ddc,pack('<I',0x76543210))
    for address,values in ((0x12df4,WIDTHS),(0x12e00,HEIGHTS),(0x12e0c,PLAIN_HEIGHTS)):
        m.write(DS+address,pack('<3i',*values))
    m.write(DS+0x1314e,bytes([case['editing']]))
    m.write(DS+0x12de4,pack('<i',case['phase']))
    m.write(DS+0x1f310c,pack('<h',case['width']))
    m.write(DS+0x287e8c,pack('<ii',400,640))
    m.write(DS+0xcef,b'ON \0OFF\0')
    advances=[]
    expect_calls,changes=expected(case,advances)
    expected_memory=bytearray(m.read(HEAP,0x2000))
    for i,fields in changes:
        for name,value in fields.items():
            pack_into('<h',expected_memory,0x400+i*0x40+(15 if name=='x' else 17),value)
    actual=[]
    def string(address):
        output=bytearray()
        for offset in range(64):
            value=m.read(address+offset,1)[0]
            if value==0:
                return bytes(output)
            output.append(value)
        raise AssertionError('unterminated fixture caption')
    def length(machine):
        return {'eax':len(string(machine.register('eax')))}
    changed=dict(eax=0x12345678,ebx=0x23456789,ecx=0x3456789a,edx=0x456789ab)
    def text(machine):
        font=unpack('<i',machine.read(machine.register('esp')+4,4))[0]
        actual.append(('text',s32(machine.register('eax')),s32(machine.register('edx')),
                       s32(machine.register('ebx')),string(machine.register('ecx')),font))
        return changed
    def tile(machine):
        args=tuple(s32(machine.register(r)) for r in ('eax','edx','ebx','ecx'))
        args+=unpack('<8i',machine.read(machine.register('esp')+4,32))
        actual.append(('tile',*args))
        return changed
    observed_advances=[]
    def advance(machine):
        position=len(observed_advances)
        assert position<len(advances),case['name']
        index,y,plain=advances[position]
        esp=machine.register('esp')
        assert esp==STACK-(48 if unit=='mnfocus' else 44),(case['name'],'continuation ESP',hex(esp))
        assert unpack('<i',machine.read(esp+0x1c,4))[0]==index
        # Only the focus pass spills the row height. The grouped pass
        # keeps it in ESI. The linked renderer always uses EDI.
        if unit=='mnfocus':
            actual_y=unpack('<I',machine.read(esp+0x20,4))[0]
        else:
            actual_y=machine.register('esi' if unit=='mnreturn' else 'edi')
        assert actual_y==u32(y),(case['name'],'continuation Y',index)
        if plain and unit is None:
            assert machine.register('ebp')==HEAP+0x1000+index*0x40,(case['name'],'caption EBP')
            if case['rows'][index]['font']:
                assert machine.register('esi')==rows,(case['name'],'rows ESI')
        observed_advances.append(index)
        return {}
    # Observe the original loop increment without adding a call or return word.
    if unit is None:
        m.stubs[0x390a0]=advance
    else:
        # The last index increment follows all branch-specific advances.
        last=code.rfind(bytes.fromhex('ff44241c'))
        assert last>=len(code)-32,unit
        m.stubs[TABLE+last]=advance
    if visited is not None:
        def trace(_cpu,address,size,_context):
            visited.update(range(address-ENTRY,address-ENTRY+size))
        m.cpu.hook_add(UC_HOOK_CODE,trace,begin=ENTRY,end=TABLE+len(code)-1)
    m.stub(LENGTH,length)
    for address,callback,cleanup in ((TEXT,text,4),(TILE,tile,32)):
        m.add_code(address,b'\xc2'+pack('<H',cleanup))
        m.stubs[address]=callback
    m.run(dict(eax=u32(case['selected']),edx=0x76540000|(case.get('count',len(pointers))&0xffff),
               ebx=0xabc00000|(case['heading']&0xffff),ecx=0x89abcdef,
               esi=0x11223344,edi=0x55667788,ebp=0x99aabbcc,eflags=0x202),(rows,))
    assert actual==expect_calls,(case['name'],actual,expect_calls)
    assert len(observed_advances)==len(advances),case['name']
    assert m.read(DS+0x12ddc,4)==pack('<i',initial_y(case)),case['name']
    assert m.read(HEAP,0x2000)==expected_memory,case['name']

def check_row_layout(code):
    """Check every row identity and signed/wrapped arithmetic, including the shared entry."""
    cpu=Uc(UC_ARCH_X86,UC_MODE_32)
    cpu.mem_map(0,0x400000)
    cpu.mem_write(TABLE,code)
    sentinels=dict(eax=0x12345678,ebx=0x23456789,ecx=0x3456789a,
                   edx=0x456789ab,esi=0x56789abc,edi=0xdeadbeef,
                   ebp=HEAP,esp=STACK,eflags=0x202)
    samples=(-0x80000000,-0x7fffffff,-1025,-1024,-17,-8,-7,-5,-4,-3,-2,-1,
             0,1,2,3,4,5,7,8,11,17,23,32,127,1024,0x7ffffffe,0x7fffffff)
    def forbidden_write(_cpu,_access,_address,_size,_value,_data):
        raise AssertionError('row layout wrote memory')
    hook=cpu.hook_add(UC_HOOK_MEM_WRITE,forbidden_write)
    checks=0
    def run(start,state,expected):
        for name,value in state.items():
            cpu.reg_write(REGISTERS[name],u32(value))
        cpu.emu_start(start,0x38c99,count=50)
        assert cpu.reg_read(UC_X86_REG_EIP)==0x38c99
        assert all(cpu.reg_read(REGISTERS[name])==u32(value)
                   for name,value in expected.items()),(hex(start),state,expected)
    try:
        for height in samples:
            cpu.mem_write(DS+0x12e04,pack('<i',height))
            for identity in ('audio','limits','extra_help','keys','options',None):
                state=dict(sentinels,ebp=DS+IDENTITIES[identity] if identity else HEAP)
                result={k:v for k,v in state.items() if k!='eflags'}
                if identity in ('audio','limits'):
                    result['edi']=16
                elif identity in ('extra_help','keys'):
                    factor=3 if identity=='extra_help' else 2
                    base=200-factor*height
                    result.update(eax=u32(base-height//4),edx=u32(base),edi=u32(base-height//4))
                else:
                    result['edi']=100
                run(0x38c3a,state,result)
                checks+=1
            for factor in (2,3):
                state=dict(sentinels,eax=u32(factor*height),edx=200,edi=u32(height//4))
                base=200-factor*height
                result={k:v for k,v in state.items() if k!='eflags'}
                result.update(eax=u32(base-height//4),edx=u32(base),edi=u32(base-height//4))
                run(0x38c74,state,result)
                checks+=1
    finally:
        cpu.hook_del(hook)
    return checks

def check_slider_spacing(code):
    """Check signed division and wrapped offsets without calls or frame writes."""
    cpu=Uc(UC_ARCH_X86,UC_MODE_32)
    cpu.mem_map(0,0x400000)
    cpu.mem_write(TABLE,code)
    entry=HEAP+0x100
    sentinels=dict(eax=0x12345678,ebx=0x23456789,ecx=0x3456789a,
                   edx=0x456789ab,esi=0,edi=0x56789abc,ebp=entry,
                   esp=STACK,eflags=0x202)
    def forbidden_write(*_args):
        raise AssertionError('slider spacing wrote memory')
    hook=cpu.hook_add(UC_HOOK_MEM_WRITE,forbidden_write)
    checks=0
    try:
        for width,limit,x,value in product(
                (-32768,-32767,-8,0,1,8,9,32767),
                (0,1,-1,2,-2,37,-37,0x7fffffff,-0x80000000),
                (-0x80000000,-31,0,0x7fffffff),
                (-0x80000000,-1001,0,1,0x7fffffff)):
            cpu.mem_write(DS+0x1f310c,pack('<h',width))
            cpu.mem_write(entry+7,pack('<ii',value,limit))
            expected={k:v for k,v in sentinels.items() if k!='eflags'}
            expected['esi']=u32(x)
            if limit:
                numerator=width-8
                quotient=abs(numerator)//abs(limit)
                if (numerator<0)!=(limit<0):
                    quotient=-quotient
                remainder=numerator-quotient*limit
                delta=u32(quotient*value)
                expected.update(eax=delta,ebx=u32(limit),edx=u32(remainder),esi=u32(x+delta))
            for register,number in dict(sentinels,esi=u32(x)).items():
                cpu.reg_write(REGISTERS[register],number)
            cpu.emu_start(0x38f4b,0x38f6b,count=20)
            assert cpu.reg_read(UC_X86_REG_EIP)==0x38f6b
            actual={k:cpu.reg_read(REGISTERS[k]) for k in expected}
            assert actual==expected,(width,limit,x,value,actual,expected)
            checks+=1
    finally:
        cpu.hook_del(hook)
    return checks

def check_renderers(build):
    """Execute each complete compiler pass before trusting its selected runs."""
    import menu_renderer as layout
    from bind_melee_group import bind_switch_groups
    from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES, bind_leaf_details

    checked=0
    for unit,(public,length,_) in layout.PUBLICS.items():
        blob=(build/(unit+'.obj')).read_bytes()
        before=layout.PRECEDING.get(unit,())
        start=layout.TABLE_OFFSETS.get(unit,0)
        # Check the complete private code, prefix, and symbolic fixups.
        bind_leaf_details(blob,public,DATA_OFFSETS,address=ENTRY,
                          functions=FUNCTION_ADDRESSES,code_bindings={})
        ends=[off for _,off in before[1:]]+[start]
        tables=[(off,0,end,name) for (name,off),end in zip(before,ends)]
        tables.append((start,layout.SIZE,None,public))
        full,_,_,_=bind_switch_groups(
            blob,base=TABLE-start,loaded=True,tables=tables,
            data_targets=DATA_OFFSETS,call_targets=FUNCTION_ADDRESSES)
        code=full[start:]
        assert len(code)==length+layout.SIZE,unit
        visited=set()
        for case in cases():
            exercise(code,case,unit=unit,visited=visited)
        required={i for _,key,_,off,count in layout.placements() if key==unit
                  for i in range(off,off+count)}
        assert required<=visited,(unit,sorted(required-visited))
        checked+=1
    return checked


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe',type=Path,required=True)
    parser.add_argument('--build',type=Path,help='also exercise all complete compiler passes')
    args=parser.parse_args()
    code=linked_body(args.exe.read_bytes())
    renderers=check_renderers(args.build) if args.build else 0
    arithmetic_checks=check_row_layout(code)
    spacing_checks=check_slider_spacing(code)
    for case in cases():
        exercise(code,case)
    named={case['name']:case for case in cases()}
    for address,before,after,name in (
        (0x38b41,b'\x23',b'\x24','title_options'),
        (TABLE+8,pack('<I',0x38eac),pack('<I',0x38e1d),'seven_types'),
        (0x38ce5,b'\x11',b'\x0f','seven_types'),
        (0x38da9,b'\xe9',b'\xe8','font_zero_plain'),
    ):
        offset=address-TABLE
        assert code[offset:offset+len(before)]==before,hex(address)
        altered=code[:offset]+after+code[offset+len(before):]
        try:
            exercise(altered,named[name])
        except AssertionError:
            continue
        raise AssertionError(f'menu entry mutation survived at {address:#x}')
    for address,before,after in ((0x38c6c,2,1),(0x38c91,0xc0,0xd0)):
        offset=address-TABLE
        assert code[offset]==before
        altered=code[:offset]+bytes([after])+code[offset+1:]
        try:
            check_row_layout(altered)
        except AssertionError:
            continue
        raise AssertionError(f'row arithmetic mutation survived at {address:#x}')
    for address,before,after in (
        (0x38f4f,b'\x74',b'\x75'),  # reverse the zero-limit guard
        (0x38f64,b'\xfb',b'\xf3'),  # signed IDIV becomes unsigned DIV
    ):
        offset=address-TABLE
        assert code[offset:offset+1]==before,hex(address)
        mutated=bytearray(code)
        mutated[offset:offset+1]=after
        try:
            check_slider_spacing(bytes(mutated))
        except (AssertionError,UcError):
            continue
        raise AssertionError(f'slider spacing mutation survived at {address:#x}')
    print(f'PASS: {len(cases())} menu cases, {renderers} complete C renderers, {arithmetic_checks} row-layout checks, {spacing_checks} slider-spacing checks and eight mutations; renderer/text/strlen stubbed')

if __name__=='__main__':
    main()
