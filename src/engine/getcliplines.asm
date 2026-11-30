; Collect wall and sprite clip lines for movement.
BITS 32

clipnum equ 0x289136
sqrtable equ 0x1dfa60
clipsectnum equ 0x28912e
clipsectorlist equ 0x195f50
sector equ 0x27c3a0
wall equ 0x2310a0
editstatus equ 0x14185
headspritesect equ 0x28891e
sprite equ 0x2040a0
tilesizy equ 0x1f4020
picanm equ 0x1ed3a0
sintable equ 0x2300a0
tilesizx equ 0x1f2020
rxi equ 0x1990b0
ryi equ 0x199110
nextspritesect equ 0x1f9ca0
rintersect equ 0x5272c
getflorzofslope equ 0x5df75
getceilzofslope equ 0x5de70
addclipline equ 0x53bed
clipinsideboxline equ 0x4c1b2
clipmove_return equ 0x52c82

; The remaining instructions retain their original virtual addresses.
getcliplines_branch_06c equ 0x52cf4
getcliplines_branch_07e equ 0x52d06
getcliplines_branch_092 equ 0x52d1a
getcliplines_test_wall_sector equ 0x52d76
getcliplines_process_wall equ 0x52dc1
getcliplines_branch_173 equ 0x52dfb
getcliplines_branch_189 equ 0x52e11
getcliplines_branch_19f equ 0x52e27
getcliplines_branch_1b5 equ 0x52e3d
getcliplines_branch_1fb equ 0x52e83
getcliplines_branch_207 equ 0x52e8f
getcliplines_branch_224 equ 0x52eac
getcliplines_branch_230 equ 0x52eb8
getcliplines_branch_259 equ 0x52ee1
getcliplines_branch_275 equ 0x52efd
getcliplines_branch_295 equ 0x52f1d
getcliplines_branch_30f equ 0x52f97
getcliplines_branch_371 equ 0x52ff9
getcliplines_branch_3da equ 0x53062
getcliplines_branch_3f6 equ 0x5307e
getcliplines_branch_44d equ 0x530d5
getcliplines_branch_4ae equ 0x53136
getcliplines_branch_4c5 equ 0x5314d
getcliplines_branch_4fb equ 0x53183
getcliplines_branch_509 equ 0x53191
getcliplines_branch_51e equ 0x531a6
getcliplines_branch_526 equ 0x531ae
getcliplines_advance_wall equ 0x531d3
getcliplines_test_wall equ 0x531df
getcliplines_start_sprite_sectors equ 0x531f6
getcliplines_get_sprite_head equ 0x53201
getcliplines_process_sprite equ 0x53216
getcliplines_branch_5b0 equ 0x53238
getcliplines_branch_5cd equ 0x53255
getcliplines_face_sprite equ 0x53283
getcliplines_branch_664 equ 0x532ec
getcliplines_branch_66b equ 0x532f3
getcliplines_branch_6a1 equ 0x53329
getcliplines_branch_6ec equ 0x53374
getcliplines_branch_72b equ 0x533b3
getcliplines_wall_sprite equ 0x533d7
getcliplines_branch_77d equ 0x53405
getcliplines_branch_784 equ 0x5340c
getcliplines_branch_7ba equ 0x53442
getcliplines_branch_816 equ 0x5349e
getcliplines_branch_97f equ 0x53607
getcliplines_branch_9b2 equ 0x5363a
getcliplines_branch_a13 equ 0x5369b
getcliplines_floor_sprite equ 0x536f7
getcliplines_branch_ac8 equ 0x53750
getcliplines_branch_b0a equ 0x53792
getcliplines_branch_b17 equ 0x5379f
getcliplines_branch_d4f equ 0x539d7
getcliplines_branch_de5 equ 0x53a6d
getcliplines_branch_dea equ 0x53a72
getcliplines_branch_e90 equ 0x53b18
getcliplines_add_sprite_clipline equ 0x53baa
getcliplines_advance_sprite equ 0x53baf
getcliplines_branch_f33 equ 0x53bbb
getcliplines_test_sprite_sector equ 0x53bcf
getcliplines_restore_stack equ 0x53be2

section .getcliplines_52c88 align=1 vstart=0x52c88 follows=.text
    push esi
    push edi
    push ebp
    sub esp, 0x74
    push eax
    push edx
    push ebx

section .getcliplines_52ca4 align=1 vstart=0x52ca4 follows=.getcliplines_52c88
    jl near getcliplines_restore_stack

section .getcliplines_52cf0 align=1 vstart=0x52cf0 follows=.getcliplines_52ca4
    jns short getcliplines_branch_06c

section .getcliplines_52cf4 align=1 vstart=0x52cf4 follows=.getcliplines_52cf0
    bsr ecx, eax

section .getcliplines_52cfa align=1 vstart=0x52cfa follows=.getcliplines_52cf4
    jge short getcliplines_branch_07e
    movzx eax, word [nosplit eax*2 + sqrtable]
    jmp short getcliplines_branch_092

section .getcliplines_52d0e align=1 vstart=0x52d0e follows=.getcliplines_52cfa
    movzx eax, word [nosplit eax*2 + sqrtable]
    sar cl, 1

section .getcliplines_52d83 align=1 vstart=0x52d83 follows=.getcliplines_52d0e
    jle near getcliplines_start_sprite_sectors

section .getcliplines_52dbc align=1 vstart=0x52dbc follows=.getcliplines_52d83
    jmp near getcliplines_test_wall

section .getcliplines_52df1 align=1 vstart=0x52df1 follows=.getcliplines_52dbc
    jge short getcliplines_branch_173

section .getcliplines_52df5 align=1 vstart=0x52df5 follows=.getcliplines_52df1
    jl near getcliplines_advance_wall

section .getcliplines_52e05 align=1 vstart=0x52e05 follows=.getcliplines_52df5
    jle short getcliplines_branch_189

section .getcliplines_52e0b align=1 vstart=0x52e0b follows=.getcliplines_52e05
    jl near getcliplines_advance_wall

section .getcliplines_52e1b align=1 vstart=0x52e1b follows=.getcliplines_52e0b
    jge short getcliplines_branch_19f

section .getcliplines_52e21 align=1 vstart=0x52e21 follows=.getcliplines_52e1b
    jg near getcliplines_advance_wall

section .getcliplines_52e31 align=1 vstart=0x52e31 follows=.getcliplines_52e21
    jle short getcliplines_branch_1b5

section .getcliplines_52e37 align=1 vstart=0x52e37 follows=.getcliplines_52e31
    jl near getcliplines_advance_wall

section .getcliplines_52e6d align=1 vstart=0x52e6d follows=.getcliplines_52e37
    jl near getcliplines_advance_wall

section .getcliplines_52e75 align=1 vstart=0x52e75 follows=.getcliplines_52e6d
    jle short getcliplines_branch_1fb

section .getcliplines_52e81 align=1 vstart=0x52e81 follows=.getcliplines_52e75
    jmp short getcliplines_branch_207

section .getcliplines_52e9c align=1 vstart=0x52e9c follows=.getcliplines_52e81
    jle short getcliplines_branch_224

section .getcliplines_52eaa align=1 vstart=0x52eaa follows=.getcliplines_52e9c
    jmp short getcliplines_branch_230

section .getcliplines_52ec7 align=1 vstart=0x52ec7 follows=.getcliplines_52eaa
    jge near getcliplines_advance_wall

section .getcliplines_52eda align=1 vstart=0x52eda follows=.getcliplines_52ec7
    jge short getcliplines_branch_259

section .getcliplines_52ee9 align=1 vstart=0x52ee9 follows=.getcliplines_52eda
    jne short getcliplines_branch_275

section .getcliplines_52ef6 align=1 vstart=0x52ef6 follows=.getcliplines_52ee9
    je short getcliplines_branch_275

section .getcliplines_52f09 align=1 vstart=0x52f09 follows=.getcliplines_52ef6
    jne short getcliplines_branch_295

section .getcliplines_52f16 align=1 vstart=0x52f16 follows=.getcliplines_52f09
    je short getcliplines_branch_295

section .getcliplines_52f1d align=1 vstart=0x52f1d follows=.getcliplines_52f16
    movsx edx, word [esi + 0xc]
    mov eax, edx
    shl eax, 2
    add eax, edx
    mov edi, sector
    shl eax, 3
    add edi, eax
    cmp word [editstatus], 0
    jne near getcliplines_branch_3da
    lea eax, [esp + 0x28]
    push eax
    lea eax, [esp + 0x24]
    push eax
    lea eax, [esp + 0x2c]
    push eax
    mov ebx, dword [esp + 0x70]
    push ebx
    mov ecx, dword [esp + 0x78]
    push ecx
    mov eax, dword [esp + 0x84]
    push eax
    mov edx, dword [esp + 0x8c]
    push edx
    mov ebx, dword [esp + 0x58]
    push 0
    mov ecx, dword [esp + 0x60]
    mov eax, dword [esp + 0x28]
    push ebx
    mov edx, dword [esp + 0x28]
    xor ebx, ebx
    call rintersect
    test eax, eax
    jne short getcliplines_branch_30f
    mov eax, dword [esp + 8]
    mov dword [esp + 0x24], eax
    mov eax, dword [esp + 4]
    mov dword [esp + 0x20], eax
    mov eax, dword [esp + 0x38]
    mov ebx, dword [esp + 0x20]
    mov edx, dword [esp + 0x24]
    movsx eax, word [nosplit eax*2 + clipsectorlist]
    call getflorzofslope
    mov ebx, dword [esp + 0x20]
    mov dword [esp + 0x28], eax
    mov edx, dword [esp + 0x24]
    movsx eax, word [esi + 0xc]
    call getflorzofslope
    mov edx, dword [esp + 0x28]
    sub edx, 0x100
    cmp eax, edx
    jge short getcliplines_branch_371
    mov dx, word [edi + 0xe]
    xor dh, dh
    and dl, 1
    movsx edx, dx
    test edx, edx
    jne short getcliplines_branch_371
    mov edx, dword [esp + 0xa0]
    dec edx
    mov ecx, dword [esp]
    sub eax, edx
    cmp eax, ecx
    jg short getcliplines_branch_371
    mov byte [esp + 0x7c], 1
    cmp byte [esp + 0x7c], 0
    jne short getcliplines_branch_3da
    mov eax, dword [esp + 0x38]
    mov ebx, dword [esp + 0x20]
    mov edx, dword [esp + 0x24]
    movsx eax, word [nosplit eax*2 + clipsectorlist]
    call getceilzofslope
    mov ebx, dword [esp + 0x20]
    mov dword [esp + 0x28], eax
    mov edx, dword [esp + 0x24]
    movsx eax, word [esi + 0xc]
    call getceilzofslope
    mov edx, dword [esp + 0x28]
    add edx, 0x100
    cmp eax, edx
    jle short getcliplines_branch_3da
    mov dx, word [edi + 0xc]
    xor dh, dh
    and dl, 1
    movsx edx, dx
    test edx, edx
    jne short getcliplines_branch_3da
    mov edx, dword [esp + 0x9c]
    dec edx
    mov edi, dword [esp]
    add eax, edx
    cmp eax, edi
    jl short getcliplines_branch_3da
    mov byte [esp + 0x7c], 1
    cmp byte [esp + 0x7c], 0
    je near getcliplines_branch_4fb
    mov eax, dword [esp + 0x40]
    mov edi, dword [esp + 0x98]
    test eax, eax
    jge short getcliplines_branch_3f6
    neg edi
    movsx eax, word [esp + 0x6c]
    mov ecx, dword [esp + 0x70]
    add eax, 0x8000
    mov edx, dword [esp + 0x70]
    mov dword [esp + 0x30], eax
    push eax
    mov eax, dword [esp + 0x78]
    add ecx, edi
    sub eax, edi
    sub edx, edi
    mov ebx, eax
    call addclipline
    mov ebx, dword [esp + 0x30]
    mov ecx, dword [esp + 0x64]
    mov eax, dword [esp + 0x68]
    mov edx, dword [esp + 0x64]
    push ebx
    add ecx, edi
    sub eax, edi
    sub edx, edi
    mov ebx, eax
    call addclipline
    mov ecx, dword [esp + 0x3c]
    mov edi, dword [esp + 0x98]
    test ecx, ecx
    jge short getcliplines_branch_44d
    neg edi
    movsx eax, word [esp + 0x6c]
    mov edx, dword [esp + 0x70]
    mov ebx, dword [esp + 0x74]
    add eax, 0x8000
    sub edx, edi
    sub ebx, edi
    mov dword [esp + 0x30], eax
    push eax
    mov eax, dword [esp + 0x78]
    mov ecx, edx
    add eax, edi
    call addclipline
    mov edx, dword [esp + 0x30]
    mov ebx, dword [esp + 0x68]
    mov eax, dword [esp + 0x68]
    push edx
    mov edx, dword [esp + 0x68]
    sub ebx, edi
    sub edx, edi
    add eax, edi
    mov ecx, edx
    call addclipline
    mov eax, dword [esp + 0x98]
    mov ebx, dword [esp + 0x5c]
    mov dword [esp + 0x24], eax
    test ebx, ebx
    jle short getcliplines_branch_4ae
    mov ecx, eax
    neg ecx
    mov dword [esp + 0x24], ecx
    mov eax, dword [esp + 0x98]
    mov dword [esp + 0x20], eax
    test ebp, ebp
    jge short getcliplines_branch_4c5
    mov edi, eax
    neg edi
    mov dword [esp + 0x20], edi
    movsx eax, word [esp + 0x6c]
    mov ecx, dword [esp + 0x64]
    mov ebp, dword [esp + 0x20]
    mov ebx, dword [esp + 0x68]
    mov edx, dword [esp + 0x70]
    add eax, 0x8000
    add ecx, ebp
    add edx, ebp
    push eax
    mov eax, dword [esp + 0x28]
    mov ebp, dword [esp + 0x28]
    add ebx, eax
    mov eax, dword [esp + 0x78]
    add eax, ebp
    call addclipline
    jmp short getcliplines_advance_wall
    movsx eax, word [clipsectnum]
    dec eax
    mov dword [esp + 0x78], eax
    jmp short getcliplines_branch_51e
    mov cx, word [esi + 0xc]
    cmp cx, word [nosplit eax*2 + clipsectorlist]
    je short getcliplines_branch_526
    lea edx, [eax - 1]
    mov dword [esp + 0x78], edx
    mov eax, dword [esp + 0x78]
    test eax, eax
    jge short getcliplines_branch_509
    cmp dword [esp + 0x78], 0
    jge short getcliplines_advance_wall
    mov dx, word [clipsectnum]
    movsx eax, dx
    inc edx
    mov word [clipsectnum], dx
    mov dx, word [esi + 0xc]
    mov word [nosplit eax*2 + clipsectorlist], dx
    mov ecx, dword [esp + 0x6c]
    inc ecx
    add esi, 0x20
    mov dword [esp + 0x6c], ecx
    mov eax, dword [esp + 0x6c]
    cmp eax, dword [esp + 0x34]
    jl near getcliplines_process_wall
    inc dword [esp + 0x38]
    jmp near getcliplines_test_wall_sector
    xor eax, eax
    mov dword [esp + 0x78], eax
    jmp near getcliplines_test_sprite_sector
    movsx eax, word [nosplit edx*2 + clipsectorlist]
    movsx eax, word [nosplit eax*2 + headspritesect]
    jmp near getcliplines_branch_f33
    imul ebp, ebx, 0x2c
    add ebp, sprite
    movsx eax, word [ebp + 0xc]
    mov dword [esp + 0x60], eax
    cmp byte [esp + 0xa4], 0
    jne short getcliplines_branch_5b0
    test byte [esp + 0x60], 1
    jne short getcliplines_branch_5cd
    xor eax, eax
    mov al, byte [esp + 0xa4]
    cmp eax, 1
    jne near getcliplines_advance_sprite
    test byte [esp + 0x61], 1
    je near getcliplines_advance_sprite
    mov eax, dword [ebp]
    mov dword [esp + 0x74], eax
    mov eax, dword [ebp + 4]
    mov dword [esp + 0x70], eax
    mov eax, dword [esp + 0x60]
    and eax, 0x30
    cmp eax, 0x10
    jb short getcliplines_face_sprite
    jbe near getcliplines_wall_sprite
    cmp eax, 0x20
    je near getcliplines_floor_sprite
    jmp near getcliplines_advance_sprite
    test eax, eax
    jne near getcliplines_advance_sprite
    mov eax, dword [esp + 0x74]
    cmp eax, dword [esp + 0x48]
    jl near getcliplines_advance_sprite
    cmp eax, dword [esp + 0x2c]
    jg near getcliplines_advance_sprite
    mov eax, dword [esp + 0x70]
    cmp eax, dword [esp + 0x44]
    jl near getcliplines_advance_sprite
    cmp eax, dword [esp + 0x4c]
    jg near getcliplines_advance_sprite
    movsx eax, word [ebp + 0xe]
    movsx edx, word [nosplit eax*2 + tilesizy]
    xor eax, eax
    mov al, byte [ebp + 0x15]
    mov ecx, eax
    imul ecx, edx
    mov bl, byte [esp + 0x60]
    shl ecx, 2
    test bl, 0x80
    je short getcliplines_branch_664
    mov eax, ecx
    mov edx, dword [ebp + 8]
    sar eax, 1
    add edx, eax
    mov dword [esp + 0x28], edx
    jmp short getcliplines_branch_66b
    mov eax, dword [ebp + 8]
    mov dword [esp + 0x28], eax
    movsx eax, word [ebp + 0xe]
    shl eax, 2
    test byte [eax + picanm+2], 0xff
    je short getcliplines_branch_6a1
    mov eax, dword [eax + picanm]
    sar eax, 0x10
    and eax, 0xff
    movsx edx, al
    xor eax, eax
    mov al, byte [ebp + 0x15]
    imul eax, edx
    mov esi, dword [esp + 0x28]
    shl eax, 2
    sub esi, eax
    mov dword [esp + 0x28], esi
    mov eax, dword [esp + 0x28]
    mov edx, dword [esp + 0x9c]
    mov edi, dword [esp + 0x28]
    sub eax, ecx
    add edi, edx
    sub eax, dword [esp + 0xa0]
    mov edx, dword [esp]
    mov dword [esp + 0x28], edi
    cmp edx, edi
    jge near getcliplines_advance_sprite
    cmp eax, edx
    jge near getcliplines_advance_sprite
    movzx edi, byte [ebp + 0x12]
    mov esi, dword [esp + 0x98]
    shl edi, 2
    mov eax, dword [esp + 0x40]
    add edi, esi
    test eax, eax
    jge short getcliplines_branch_6ec
    neg edi
    movsx eax, word [esp + 0x6c]
    mov ecx, dword [esp + 0x70]
    add eax, 0xc000
    mov edx, dword [esp + 0x70]
    push eax
    mov eax, dword [esp + 0x78]
    add ecx, edi
    sub eax, edi
    sub edx, edi
    mov ebx, eax
    call addclipline
    xor eax, eax
    mov al, byte [ebp + 0x12]
    mov edi, dword [esp + 0x98]
    shl eax, 2
    mov edx, dword [esp + 0x3c]
    add edi, eax
    test edx, edx
    jge short getcliplines_branch_72b
    neg edi
    movsx eax, word [esp + 0x6c]
    mov edx, dword [esp + 0x70]
    mov ebx, dword [esp + 0x74]
    add eax, 0xc000
    sub edx, edi
    sub ebx, edi
    push eax
    mov eax, dword [esp + 0x78]
    mov ecx, edx
    add eax, edi
    jmp near getcliplines_add_sprite_clipline
    movsx ecx, word [ebp + 0xe]
    xor edx, edx
    movsx ecx, word [nosplit ecx*2 + tilesizy]
    mov dl, byte [ebp + 0x15]
    imul ecx, edx
    mov al, byte [esp + 0x60]
    shl ecx, 2
    test al, 0x80
    je short getcliplines_branch_77d
    mov eax, ecx
    mov edx, dword [ebp + 8]
    sar eax, 1
    add edx, eax
    mov dword [esp + 0x28], edx
    jmp short getcliplines_branch_784
    mov eax, dword [ebp + 8]
    mov dword [esp + 0x28], eax
    movsx eax, word [ebp + 0xe]
    shl eax, 2
    test byte [eax + picanm+2], 0xff
    je short getcliplines_branch_7ba
    mov eax, dword [eax + picanm]
    sar eax, 0x10
    and eax, 0xff
    movsx edx, al
    xor eax, eax
    mov al, byte [ebp + 0x15]
    imul eax, edx
    mov edx, dword [esp + 0x28]
    shl eax, 2
    sub edx, eax
    mov dword [esp + 0x28], edx
    mov eax, dword [esp + 0x28]
    mov edx, dword [esp + 0x9c]
    mov ebx, dword [esp + 0x28]
    sub eax, ecx
    add ebx, edx
    mov ecx, dword [esp + 0xa0]
    mov edx, dword [esp]
    mov dword [esp + 0x28], ebx
    sub eax, ecx
    cmp edx, ebx
    jge near getcliplines_advance_sprite
    cmp eax, edx
    jge near getcliplines_advance_sprite
    movsx ebx, word [ebp + 0xe]
    mov eax, dword [ebx*4 + picanm]
    sar eax, 8
    and eax, 0xff
    movsx edx, al
    movsx eax, byte [ebp + 0x16]
    add eax, edx
    mov edx, dword [esp + 0x60]
    and edx, 4
    test edx, edx
    jle short getcliplines_branch_816
    neg eax
    movsx ecx, word [ebp + 0x1c]
    mov edx, ecx
    and edx, 0x7ff
    movzx esi, byte [ebp + 0x14]
    movsx edx, word [nosplit edx*2 + sintable]
    imul edx, esi
    mov dword [esp + 0x24], edx
    lea edx, [ecx + 0x600]
    and edx, 0x7ff
    movsx edx, word [nosplit edx*2 + sintable]
    imul edx, esi
    movsx esi, word [nosplit ebx*2 + tilesizx]
    mov ecx, esi
    sar ecx, 1
    add ecx, eax
    mov eax, dword [esp + 0x24]
    mov ebx, ecx
    mov dword [esp + 0x20], edx
    imul ebx
    shrd eax, edx, 0x10
    mov edx, dword [esp + 0x74]
    mov ebx, esi
    sub edx, eax
    mov eax, dword [esp + 0x24]
    mov dword [esp + 0x74], edx
    imul ebx
    shrd eax, edx, 0x10
    mov edx, dword [esp + 0x74]
    mov ebx, ecx
    add edx, eax
    mov eax, dword [esp + 0x20]
    mov dword [esp + 0x68], edx
    imul ebx
    shrd eax, edx, 0x10
    mov ebx, dword [esp + 0x70]
    mov ecx, dword [esp + 0x58]
    sub ebx, eax
    mov eax, dword [esp + 0x20]
    mov dword [esp + 0x70], ebx
    mov ebx, esi
    mov edi, dword [esp + 0x68]
    imul ebx
    shrd eax, edx, 0x10
    mov edx, dword [esp + 0x70]
    push ecx
    add edx, eax
    mov ebx, dword [esp + 0x78]
    push edx
    mov ecx, dword [esp + 0x78]
    mov eax, dword [esp + 0x5c]
    push edi
    mov dword [esp + 0x70], edx
    mov edx, dword [esp + 0x5c]
    call clipinsideboxline
    test eax, eax
    je near getcliplines_advance_sprite
    movsx eax, word [ebp + 0x1c]
    add eax, 0x300
    and eax, 0x7ff
    mov ax, word [nosplit eax*2 + sintable]
    mov ebx, dword [esp + 0x98]
    cwde
    imul ebx
    shrd eax, edx, 0xe
    mov dword [esp + 0x24], eax
    movsx eax, word [ebp + 0x1c]
    add eax, 0x100
    and eax, 0x7ff
    mov ax, word [nosplit eax*2 + sintable]
    mov ecx, dword [esp + 4]
    cwde
    mov ebp, dword [esp + 8]
    imul ebx
    shrd eax, edx, 0xe
    mov ebx, dword [esp + 0x74]
    mov edx, dword [esp + 0x64]
    sub ebx, ebp
    sub edx, ecx
    mov ecx, ebx
    imul ecx, edx
    mov ebx, edi
    mov edi, dword [esp + 4]
    mov edx, dword [esp + 0x70]
    sub ebx, ebp
    sub edx, edi
    imul edx, ebx
    mov dword [esp + 0x20], eax
    cmp ecx, edx
    jl short getcliplines_branch_97f
    movsx edx, word [esp + 0x6c]
    mov ecx, dword [esp + 0x64]
    mov edi, dword [esp + 0x24]
    add edx, 0xc000
    mov ebx, dword [esp + 0x68]
    push edx
    mov edx, dword [esp + 0x74]
    add ebx, eax
    add edx, eax
    mov eax, dword [esp + 0x78]
    sub ecx, edi
    add eax, edi
    jmp short getcliplines_branch_9b2
    test byte [esp + 0x60], 0x40
    jne near getcliplines_advance_sprite
    movsx edx, word [esp + 0x6c]
    mov ecx, dword [esp + 0x70]
    mov ebp, dword [esp + 0x24]
    add edx, 0xc000
    mov ebx, dword [esp + 0x74]
    push edx
    mov edx, dword [esp + 0x68]
    sub ebx, eax
    sub edx, eax
    mov eax, dword [esp + 0x6c]
    add ecx, ebp
    sub eax, ebp
    call addclipline
    mov edx, dword [esp + 0x68]
    mov eax, dword [esp + 0x74]
    mov ebx, dword [esp + 0x74]
    sub edx, eax
    mov eax, dword [esp + 8]
    sub eax, ebx
    imul edx, eax
    mov ecx, dword [esp + 0x70]
    mov ebx, dword [esp + 0x64]
    mov eax, dword [esp + 4]
    sub ebx, ecx
    sub eax, ecx
    imul eax, ebx
    add eax, edx
    test eax, eax
    jge short getcliplines_branch_a13
    movsx eax, word [esp + 0x6c]
    mov edi, dword [esp + 0x20]
    mov ebx, dword [esp + 0x74]
    mov ebp, dword [esp + 0x24]
    mov edx, dword [esp + 0x70]
    add eax, 0xc000
    add ecx, edi
    add ebx, ebp
    push eax
    mov eax, dword [esp + 0x78]
    add edx, ebp
    sub eax, edi
    jmp near getcliplines_add_sprite_clipline
    mov ebx, dword [esp + 0x74]
    mov edi, dword [esp + 0x68]
    mov eax, dword [esp + 8]
    sub ebx, edi
    sub eax, edi
    imul ebx, eax
    mov edx, ecx
    mov eax, dword [esp + 0x64]
    mov ecx, dword [esp + 0x64]
    sub edx, eax
    mov eax, dword [esp + 4]
    sub eax, ecx
    imul eax, edx
    add eax, ebx
    test eax, eax
    jge near getcliplines_advance_sprite
    movsx eax, word [esp + 0x6c]
    mov esi, dword [esp + 0x20]
    mov edx, dword [esp + 0x64]
    mov ebx, edi
    mov edi, dword [esp + 0x24]
    add eax, 0xc000
    sub ecx, esi
    push eax
    sub ebx, edi
    mov eax, dword [esp + 0x6c]
    sub edx, edi
    add eax, esi
    jmp near getcliplines_add_sprite_clipline
    mov edi, dword [esp + 0x9c]
    mov eax, dword [ebp + 8]
    add eax, edi
    mov dword [esp + 0x28], eax
    mov edx, dword [esp + 0xa0]
    mov eax, dword [ebp + 8]
    mov ebx, dword [esp + 0x28]
    sub eax, edx
    mov edx, dword [esp]
    cmp edx, ebx
    jge near getcliplines_advance_sprite
    cmp eax, edx
    jge near getcliplines_advance_sprite
    mov bl, byte [esp + 0x60]
    test bl, 0x40
    je short getcliplines_branch_ac8
    cmp edx, dword [ebp + 8]
    setg al
    xor edx, edx
    mov dl, al
    test bl, 8
    sete al
    and eax, 0xff
    cmp edx, eax
    je near getcliplines_advance_sprite
    movsx ebx, word [ebp + 0xe]
    mov eax, dword [ebx*4 + picanm]
    sar eax, 8
    and eax, 0xff
    movsx edx, al
    movsx eax, byte [ebp + 0x16]
    add eax, edx
    mov edx, dword [ebx*4 + picanm]
    sar edx, 0x10
    and edx, 0xff
    movsx ecx, dl
    movsx edx, byte [ebp + 0x17]
    add edx, ecx
    mov ecx, dword [esp + 0x60]
    and ecx, 4
    test ecx, ecx
    jle short getcliplines_branch_b0a
    neg eax
    mov ecx, dword [esp + 0x60]
    and ecx, 8
    test ecx, ecx
    jle short getcliplines_branch_b17
    neg edx
    movsx ecx, word [ebp + 0x1c]
    lea esi, [ecx + 0x200]
    movsx ecx, word [nosplit ecx*2 + sintable]
    mov dword [esp + 0x10], ecx
    movsx ecx, word [nosplit ebx*2 + tilesizx]
    movsx ebx, word [nosplit ebx*2 + tilesizy]
    mov dword [esp + 0x18], ebx
    xor ebx, ebx
    mov bl, byte [ebp + 0x15]
    mov dword [esp + 0x1c], ecx
    mov dword [esp + 0xc], ebx
    mov ebx, dword [esp + 0x1c]
    xor ecx, ecx
    sar ebx, 1
    mov cl, byte [ebp + 0x14]
    add eax, ebx
    imul eax, ecx
    mov dword [esp + 0x24], eax
    mov eax, dword [esp + 0x18]
    sar eax, 1
    add eax, edx
    mov edx, dword [esp + 0xc]
    imul edx, eax
    and esi, 0x7ff
    movsx esi, word [nosplit esi*2 + sintable]
    mov dword [esp + 0x14], esi
    mov ebx, dword [esp + 0x24]
    mov eax, dword [esp + 0x10]
    mov edi, edx
    mov dword [esp + 0x20], edx
    imul ebx
    xchg esi, eax
    mov ebx, edx
    imul edi
    add eax, esi
    adc edx, ebx
    shrd eax, edx, 0x10
    mov edx, dword [esp + 0x74]
    mov esi, dword [esp + 0x14]
    mov edi, dword [esp + 0x24]
    mov ebx, dword [esp + 0x20]
    neg esi
    add edx, eax
    mov eax, dword [esp + 0x10]
    mov dword [rxi], edx
    imul ebx
    xchg esi, eax
    mov ebx, edx
    imul edi
    add eax, esi
    adc edx, ebx
    shrd eax, edx, 0x10
    mov ebx, dword [esp + 0x1c]
    imul ebx, ecx
    mov edx, dword [esp + 0x70]
    add edx, eax
    mov eax, dword [esp + 0x10]
    mov dword [ryi], edx
    imul ebx
    shrd eax, edx, 0x10
    mov edx, dword [rxi]
    mov edi, dword [esp + 0xc]
    sub edx, eax
    mov eax, dword [esp + 0x14]
    mov dword [0x1990b4], edx
    imul ebx
    shrd eax, edx, 0x10
    mov ebx, dword [esp + 0x18]
    imul ebx, edi
    mov edx, dword [ryi]
    add eax, edx
    mov dword [0x199114], eax
    mov eax, dword [esp + 0x14]
    imul ebx
    shrd eax, edx, 0x10
    mov ecx, eax
    mov eax, dword [0x1990b4]
    neg ecx
    add eax, ecx
    mov dword [0x1990b8], eax
    mov eax, dword [rxi]
    add ecx, eax
    mov eax, dword [esp + 0x10]
    mov dword [0x1990bc], ecx
    imul ebx
    shrd eax, edx, 0x10
    mov ecx, eax
    mov eax, dword [0x199114]
    neg ecx
    add eax, ecx
    mov dword [0x199118], eax
    mov eax, dword [ryi]
    add ecx, eax
    mov dword [0x19911c], ecx
    movsx eax, word [ebp + 0x1c]
    add eax, 0x100
    and eax, 0x7ff
    mov ax, word [nosplit eax*2 + sintable]
    mov ebx, dword [esp + 0x98]
    cwde
    imul ebx
    shrd eax, edx, 0xe
    mov dword [esp + 0x24], eax
    movsx eax, word [ebp + 0x1c]
    sub eax, 0x100
    and eax, 0x7ff
    mov ax, word [nosplit eax*2 + sintable]
    cwde
    mov ebp, dword [esp + 4]
    imul ebx
    shrd eax, edx, 0xe
    mov ebx, dword [esp + 8]
    mov edx, dword [0x199114]
    mov dword [esp + 0x20], eax
    mov eax, dword [rxi]
    sub edx, ebp
    sub eax, ebx
    imul edx, eax
    mov eax, dword [0x1990b4]
    sub eax, ebx
    mov ebx, dword [ryi]
    sub ebx, ebp
    imul eax, ebx
    cmp edx, eax
    jge short getcliplines_branch_d4f
    mov ebp, dword [esp + 0x58]
    push ebp
    mov eax, dword [ryi]
    mov edx, dword [rxi]
    push eax
    mov ecx, dword [0x199114]
    mov ebx, dword [0x1990b4]
    push edx
    mov eax, dword [esp + 0x60]
    mov edx, dword [esp + 0x5c]
    call clipinsideboxline
    test eax, eax
    je near getcliplines_branch_dea
    movsx eax, word [esp + 0x6c]
    mov ebx, dword [esp + 0x20]
    mov esi, dword [esp + 0x24]
    mov ebp, dword [esp + 0x20]
    mov ecx, dword [ryi]
    mov edx, dword [0x199114]
    add eax, 0xc000
    add ecx, ebx
    add edx, esi
    mov ebx, dword [rxi]
    push eax
    mov eax, dword [0x1990b4]
    add ebx, esi
    sub eax, ebp
    jmp near getcliplines_branch_de5
    mov edi, dword [esp + 8]
    mov ebx, dword [0x1990b8]
    mov eax, dword [0x19911c]
    sub ebx, edi
    sub eax, ebp
    imul ebx, eax
    mov edx, dword [0x1990bc]
    mov eax, dword [0x199118]
    sub edx, edi
    sub eax, ebp
    imul eax, edx
    cmp ebx, eax
    jge short getcliplines_branch_dea
    mov esi, dword [esp + 0x58]
    push esi
    mov edi, dword [0x199118]
    mov edx, dword [esp + 0x54]
    push edi
    mov ebp, dword [0x1990b8]
    mov eax, dword [esp + 0x5c]
    push ebp
    mov ecx, dword [0x19911c]
    mov ebx, dword [0x1990bc]
    call clipinsideboxline
    test eax, eax
    je short getcliplines_branch_dea
    movsx eax, word [esp + 0x6c]
    mov edx, dword [esp + 0x24]
    mov esi, dword [esp + 0x24]
    mov edi, dword [esp + 0x20]
    mov ecx, dword [0x199118]
    mov ebx, dword [0x1990b8]
    add eax, 0xc000
    sub ebx, edx
    push eax
    mov eax, dword [esp + 0x24]
    mov edx, dword [0x19911c]
    sub ecx, eax
    mov eax, dword [0x1990bc]
    sub edx, esi
    add eax, edi
    call addclipline
    mov eax, dword [esp + 8]
    mov edx, dword [0x1990b4]
    mov ebx, dword [esp + 4]
    sub edx, eax
    mov eax, dword [0x199118]
    sub eax, ebx
    imul edx, eax
    mov ecx, dword [esp + 8]
    mov esi, dword [esp + 4]
    mov ebx, dword [0x1990b8]
    mov eax, dword [0x199114]
    sub ebx, ecx
    sub eax, esi
    imul eax, ebx
    cmp edx, eax
    jge short getcliplines_branch_e90
    mov ebp, dword [esp + 0x58]
    push ebp
    mov eax, dword [0x199114]
    mov edx, dword [0x1990b4]
    push eax
    mov ecx, dword [0x199118]
    mov ebx, dword [0x1990b8]
    push edx
    mov eax, dword [esp + 0x60]
    mov edx, dword [esp + 0x5c]
    call clipinsideboxline
    test eax, eax
    je near getcliplines_advance_sprite
    movsx eax, word [esp + 0x6c]
    mov ebx, dword [esp + 0x24]
    mov esi, dword [esp + 0x20]
    mov ebp, dword [esp + 0x24]
    mov ecx, dword [0x199114]
    mov edx, dword [0x199118]
    add eax, 0xc000
    add ecx, ebx
    sub edx, esi
    mov ebx, dword [0x1990b4]
    push eax
    mov eax, dword [0x1990b8]
    sub ebx, esi
    sub eax, ebp
    jmp near getcliplines_add_sprite_clipline
    mov ebx, dword [0x1990bc]
    mov eax, dword [ryi]
    sub ebx, ecx
    sub eax, esi
    imul ebx, eax
    mov edx, dword [rxi]
    mov eax, dword [0x19911c]
    sub edx, ecx
    sub eax, esi
    imul eax, edx
    cmp ebx, eax
    jge short getcliplines_advance_sprite
    mov esi, dword [esp + 0x58]
    push esi
    mov edi, dword [0x19911c]
    mov edx, dword [esp + 0x54]
    push edi
    mov ebp, dword [0x1990bc]
    mov eax, dword [esp + 0x5c]
    push ebp
    mov ecx, dword [ryi]
    mov ebx, dword [rxi]
    call clipinsideboxline
    test eax, eax
    je short getcliplines_advance_sprite
    movsx eax, word [esp + 0x6c]
    mov edx, dword [esp + 0x20]
    mov esi, dword [esp + 0x20]
    mov edi, dword [esp + 0x24]
    mov ecx, dword [0x19911c]
    mov ebx, dword [0x1990bc]
    add eax, 0xc000
    add ebx, edx
    push eax
    mov eax, dword [esp + 0x28]
    mov edx, dword [ryi]
    sub ecx, eax
    mov eax, dword [rxi]
    add edx, esi
    add eax, edi
    call addclipline
    mov eax, dword [esp + 0x6c]
    movsx eax, word [nosplit eax*2 + nextspritesect]
    mov dword [esp + 0x6c], eax
    mov ebx, dword [esp + 0x6c]
    test ebx, ebx
    jge near getcliplines_process_sprite
    inc dword [esp + 0x78]
    mov edx, dword [esp + 0x78]
    movsx eax, word [clipsectnum]
    cmp eax, edx
    jg near getcliplines_get_sprite_head
    add esp, 0x80
    jmp near clipmove_return
