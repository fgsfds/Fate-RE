; Collect visible wall scans and group them into wall bunches.
BITS 32

move_sprites equ 0x2040a0
sector equ 0x27c3a0
wall equ 0x2310a0
pow2char equ 0x14029
rx1 equ 0x1cd160
ry1 equ 0x1d1160
rx2 equ 0x1cb160
ry2 equ 0x1cf160
xdimen equ 0x140b5
sector_wallnum equ 0x27c3a2
wall_point2 equ 0x2310a8
scan_wall equ 0x1c2160
scan_sector equ 0x1dbde0
xb2 equ 0x1c3160
xb1 equ 0x1c5160
yb1 equ 0x1c7160
yb2 equ 0x1c9160
bunchfirst equ 0x1d7560
bunchlast equ 0x1d9560
scan_next equ 0x1d8560
scan_next_previous equ 0x1d855e
scan_count equ 0x289130
bunch_count equ 0x289132
globalposx equ 0x286ad0
globalposy equ 0x286ad4
half_view_width equ 0x286b08
engine_2891d8 equ 0x2891d8
engine_1ec6a0 equ 0x1ec6a0
engine_197b50 equ 0x197b50
engine_289138 equ 0x289138
engine_28891e equ 0x28891e
engine_2891d9 equ 0x2891d9
engine_287e84 equ 0x287e84
engine_286ac8 equ 0x286ac8
engine_286af8 equ 0x286af8
engine_2710a0 equ 0x2710a0
engine_2710be equ 0x2710be
engine_1f9ca0 equ 0x1f9ca0
engine_1ecd20 equ 0x1ecd20
engine_231088 equ 0x231088
drawrooms_return equ 0x44764

section .scansector_44bd6 align=1 vstart=0x44bd6 follows=.text
scansector_:
; Retained branches use the original virtual targets across sections.
.branch_03a equ 0x44c10
.branch_04f equ 0x44c25
.branch_07a equ 0x44c50
.branch_09d equ 0x44c73
.branch_0f5 equ 0x44ccb
.branch_10d equ 0x44ce3
.branch_114 equ 0x44cea
.branch_12f equ 0x44d05
.branch_13c equ 0x44d12
.branch_1ce equ 0x44da4
.branch_2bc equ 0x44e92
.branch_2d8 equ 0x44eae
.branch_324 equ 0x44efa
.branch_330 equ 0x44f06
.branch_38f equ 0x44f65
.branch_409 equ 0x44fdf
.branch_42a equ 0x45000
.branch_43a equ 0x45010
.branch_48e equ 0x45064
.branch_506 equ 0x450dc
.branch_527 equ 0x450fd
.branch_534 equ 0x4510a
.branch_579 equ 0x4514f
.branch_5f6 equ 0x451cc
.branch_634 equ 0x4520a
.branch_648 equ 0x4521e
.branch_666 equ 0x4523c
.branch_69d equ 0x45273
.branch_6cc equ 0x452a2
.branch_6d0 equ 0x452a6
.branch_6e7 equ 0x452bd
.branch_6f2 equ 0x452c8
.branch_707 equ 0x452dd
.branch_71d equ 0x452f3

    push ebx
    push ecx
    push edx
    push esi
    push edi
    push ebp
    sub esp, 0x34
    push eax

section .scansector_44be3 align=1 vstart=0x44be3 follows=.scansector_44bd6
    jl near drawrooms_return

section .scansector_44bf0 align=1 vstart=0x44bf0 follows=.scansector_44be3
    je short .branch_03a

section .scansector_44c4b align=1 vstart=0x44c4b follows=.scansector_44bf0
    jmp near .branch_13c

section .scansector_44c64 align=1 vstart=0x44c64 follows=.scansector_44c4b
    je short .branch_09d

section .scansector_44c6d align=1 vstart=0x44c6d follows=.scansector_44c64
    je near .branch_12f

section .scansector_44c77 align=1 vstart=0x44c77 follows=.scansector_44c6d
    jbe near .branch_12f

section .scansector_44c81 align=1 vstart=0x44c81 follows=.scansector_44c77
    jbe near .branch_12f

section .scansector_44c91 align=1 vstart=0x44c91 follows=.scansector_44c81
    jge short .branch_12f

section .scansector_44cb5 align=1 vstart=0x44cb5 follows=.scansector_44c91
    jne short .branch_0f5

section .scansector_44cc9 align=1 vstart=0x44cc9 follows=.scansector_44cb5
    jle short .branch_12f

section .scansector_44ce0 align=1 vstart=0x44ce0 follows=.scansector_44cc9
    je short .branch_10d
    movsb
    shr ecx, 2
    jae short .branch_114
    movsw
    rep movsd

section .scansector_44d1d align=1 vstart=0x44d1d follows=.scansector_44ce0
    jge near .branch_07a

section .scansector_44d9f align=1 vstart=0x44d9f follows=.scansector_44d1d
    jmp near .branch_648
    mov esi, dword [esp + 0x1c]
    mov eax, dword [esp + 0x1c]
    mov ecx, dword [esp + 0x1c]
    mov ebp, dword [esp + 0x1c]
    mov edx, dword [globalposx]
    movsx eax, word [eax + 8]
    mov ecx, dword [ecx]
    shl eax, 5
    sub ecx, edx
    add eax, wall
    mov ebx, dword [globalposy]
    mov dword [esp + 0x18], ecx
    mov ecx, dword [eax]
    mov si, word [esi + 0xc]
    sub ecx, edx
    mov ebp, dword [ebp + 4]
    mov dword [esp + 0x14], ecx
    mov ecx, dword [eax + 4]
    sub ebp, ebx
    sub ecx, ebx
    test si, si
    jl near .branch_2bc
    mov eax, dword [esp + 0x1c]
    mov ax, word [eax + 0xe]
    xor ah, ah
    and al, 0x20
    cwde
    test eax, eax
    jne near .branch_2bc
    movsx eax, si
    sar eax, 3
    xor edx, edx
    mov dl, byte [eax + engine_1ecd20]
    mov eax, esi
    xor ah, ah
    and al, 7
    cwde
    mov al, byte [eax + pow2char]
    and eax, 0xff
    test edx, eax
    jne short .branch_2bc
    mov edx, dword [esp + 0x18]
    imul edx, ecx
    mov eax, dword [esp + 0x14]
    imul eax, ebp
    sub edx, eax
    mov eax, edx
    add edx, 0x40000
    cmp edx, 0x80000
    jae short .branch_2bc
    mov edx, dword [esp + 0x14]
    mov ebx, dword [esp + 0x18]
    sub edx, ebx
    mov ebx, edx
    imul ebx, edx
    mov edx, ecx
    sub edx, ebp
    imul edx, edx
    add ebx, edx
    mov dword [esp + 8], ebx
    mov ebx, eax
    mov edi, dword [esp + 8]
    imul ebx
    shrd eax, edx, 5
    cmp eax, edi
    jg short .branch_2bc
    mov dx, word [engine_289138]
    movsx eax, dx
    inc edx
    mov word [nosplit eax*2 + engine_197b50], si
    mov word [engine_289138], dx
    mov eax, dword [esp + 0x34]
    cmp ax, word [esp + 0x2c]
    je short .branch_2d8
    cwde
    shl eax, 5
    mov esi, dword [esp + 0x34]
    cmp si, word [eax + engine_231088]
    je short .branch_324
    mov esi, dword [esp + 0x18]
    mov edi, dword [engine_286af8]
    mov ebx, dword [engine_286ac8]
    mov eax, ebp
    neg esi
    imul ebx
    xchg esi, eax
    mov ebx, edx
    imul edi
    add eax, esi
    adc edx, ebx
    shrd eax, edx, 6
    mov edi, dword [engine_286af8]
    mov ebx, dword [engine_286ac8]
    mov dword [esp + 4], eax
    mov esi, ebp
    mov eax, dword [esp + 0x18]
    imul ebx
    xchg esi, eax
    mov ebx, edx
    imul edi
    add eax, esi
    adc edx, ebx
    shrd eax, edx, 6
    mov ebp, eax
    jmp short .branch_330
    mov eax, dword [esp + 0xc]
    mov ebp, dword [esp + 0x10]
    mov dword [esp + 4], eax
    mov esi, dword [esp + 0x14]
    mov edi, dword [engine_286af8]
    mov ebx, dword [engine_286ac8]
    mov eax, ecx
    neg esi
    imul ebx
    xchg esi, eax
    mov ebx, edx
    imul edi
    add eax, esi
    adc edx, ebx
    shrd eax, edx, 6
    mov edi, dword [engine_286af8]
    mov ebx, dword [engine_286ac8]
    mov dword [esp + 0xc], eax
    mov esi, ecx
    mov eax, dword [esp + 0x14]
    imul ebx
    xchg esi, eax
    mov ebx, edx
    imul edi
    add eax, esi
    adc edx, ebx
    shrd eax, edx, 6
    mov dword [esp + 0x10], eax
    cmp ebp, 0x100
    jge short .branch_38f
    cmp eax, 0x100
    jl near .branch_5f6
    mov esi, dword [esp + 0xc]
    mov ebx, dword [esp + 0x10]
    mov eax, dword [esp + 4]
    mov edi, ebp
    neg esi
    imul ebx
    xchg esi, eax
    mov ebx, edx
    imul edi
    add eax, esi
    adc edx, ebx
    test edx, edx
    jge near .branch_5f6
    mov eax, ebp
    mov edx, dword [esp + 4]
    neg eax
    cmp eax, edx
    jg near .branch_43a
    cmp ebp, edx
    jl near .branch_5f6
    test ebp, ebp
    je near .branch_5f6
    mov ebx, dword [half_view_width]
    mov ecx, ebp
    mov eax, edx
    imul ebx
    idiv ecx
    mov edx, dword [half_view_width]
    add edx, eax
    movsx eax, word [scan_count]
    shl eax, 2
    mov ecx, dword [esp + 4]
    mov dword [eax + xb1], edx
    test ecx, ecx
    jl short .branch_409
    lea esi, [edx + 1]
    mov dword [eax + xb1], esi
    movsx eax, word [scan_count]
    shl eax, 2
    mov edi, dword [xdimen]
    cmp edi, dword [eax + xb1]
    jg short .branch_42a
    lea edx, [edi - 1]
    mov dword [eax + xb1], edx
    movsx eax, word [scan_count]
    mov dword [eax*4 + yb2], ebp
    jmp short .branch_48e
    mov eax, dword [esp + 0x10]
    mov ebx, dword [esp + 0xc]
    neg eax
    cmp eax, ebx
    jg near .branch_5f6
    movsx eax, word [scan_count]
    xor ecx, ecx
    mov esi, dword [esp + 0x10]
    mov dword [eax*4 + xb1], ecx
    mov eax, ebp
    sub eax, esi
    add eax, edx
    sub eax, ebx
    je near .branch_5f6
    lea ebx, [edx + ebp]
    mov edx, esi
    sub edx, ebp
    mov ecx, eax
    mov eax, edx
    imul ebx
    idiv ecx
    lea edx, [eax + ebp]
    movsx eax, word [scan_count]
    mov dword [eax*4 + yb2], edx
    movsx eax, word [scan_count]
    shl eax, 2
    cmp dword [eax + yb2], 0x100
    jl near .branch_5f6
    mov edx, dword [esp + 0xc]
    mov ebx, dword [esp + 0x10]
    cmp edx, ebx
    jg near .branch_534
    mov eax, ebx
    neg eax
    cmp eax, edx
    jg near .branch_5f6
    test ebx, ebx
    je near .branch_5f6
    mov ecx, dword [esp + 0x10]
    mov ebx, dword [half_view_width]
    mov eax, edx
    imul ebx
    idiv ecx
    mov edx, dword [half_view_width]
    add edx, eax
    movsx eax, word [scan_count]
    dec edx
    shl eax, 2
    mov esi, dword [esp + 0xc]
    mov dword [eax + xb2], edx
    test esi, esi
    jl short .branch_506
    lea edi, [edx + 1]
    mov dword [eax + xb2], edi
    movsx eax, word [scan_count]
    shl eax, 2
    mov ebx, dword [xdimen]
    cmp ebx, dword [eax + xb2]
    jg short .branch_527
    lea edx, [ebx - 1]
    mov dword [eax + xb2], edx
    movsx eax, word [scan_count]
    mov edx, dword [esp + 0x10]
    jmp short .branch_579
    mov ecx, dword [esp + 4]
    cmp ebp, ecx
    jl near .branch_5f6
    mov edx, dword [xdimen]
    dec edx
    mov dword [eax + xb2], edx
    mov eax, dword [esp + 0xc]
    sub eax, ecx
    add eax, ebp
    sub eax, ebx
    je near .branch_5f6
    mov ebx, ebp
    mov edx, dword [esp + 0x10]
    sub ebx, ecx
    sub edx, ebp
    mov ecx, eax
    mov eax, edx
    imul ebx
    idiv ecx
    lea edx, [eax + ebp]
    movsx eax, word [scan_count]
    mov dword [eax*4 + yb1], edx
    movsx esi, word [scan_count]
    mov eax, esi
    shl eax, 2
    cmp dword [eax + yb1], 0x100
    jl short .branch_5f6
    mov edx, dword [eax + xb1]
    cmp edx, dword [eax + xb2]
    jg short .branch_5f6
    mov edx, dword [esp]
    mov word [nosplit esi*2 + scan_sector], dx
    mov edx, dword [esp + 0x34]
    mov word [nosplit esi*2 + scan_wall], dx
    mov edx, dword [esp + 4]
    mov dword [eax + rx1], edx
    mov edx, dword [esp + 0xc]
    mov dword [eax + rx2], edx
    mov edx, dword [esp + 0x10]
    mov dword [eax + ry1], ebp
    mov dword [eax + ry2], edx
    mov ax, word [scan_count]
    inc eax
    mov word [scan_count], ax
    mov word [nosplit esi*2 + scan_next], ax
    movsx eax, word [esp + 0x34]
    shl eax, 5
    mov edi, dword [esp + 0x34]
    cmp di, word [eax + wall_point2]
    jle short .branch_634
    mov eax, dword [esp + 0x30]
    mov dx, word [scan_count]
    cmp ax, dx
    jge short .branch_634
    movsx eax, dx
    mov edx, dword [esp + 0x30]
    mov word [nosplit eax*2 + scan_next_previous], dx
    mov ax, word [scan_count]
    mov dword [esp + 0x30], eax
    mov ebx, dword [esp + 0x34]
    mov ebp, dword [esp + 0x1c]
    inc ebx
    add ebp, 0x20
    mov dword [esp + 0x34], ebx
    mov dword [esp + 0x1c], ebp
    mov eax, dword [esp + 0x34]
    cmp ax, word [esp + 0x28]
    jl near .branch_1ce
    mov eax, dword [esp + 0x20]
    mov edi, 0xffffffff
    mov dword [esp + 0x34], eax
    jmp short .branch_6d0
    movsx edx, ax
    movsx ebx, word [nosplit edx*2 + scan_wall]
    movsx ecx, word [nosplit edx*2 + scan_next]
    shl ebx, 5
    mov si, word [nosplit ecx*2 + scan_wall]
    cmp si, word [ebx + wall_point2]
    jne short .branch_69d
    mov edx, dword [edx*4 + xb2]
    cmp edx, dword [ecx*4 + xb1]
    jl short .branch_6cc
    mov dx, word [bunch_count]
    movsx eax, word [esp + 0x34]
    movsx ebx, dx
    mov cx, word [nosplit eax*2 + scan_next]
    inc edx
    mov word [nosplit ebx*2 + bunchfirst], cx
    mov word [nosplit eax*2 + scan_next], di
    mov word [bunch_count], dx
    inc dword [esp + 0x34]
    mov eax, dword [esp + 0x34]
    cmp ax, word [scan_count]
    jl short .branch_666
    mov eax, dword [esp + 0x24]
    mov dword [esp + 0x34], eax
    jmp short .branch_71d
    movsx edx, ax
    mov dx, word [nosplit edx*2 + bunchfirst]
    movsx eax, dx
    add eax, eax
    mov cx, word [eax + scan_next]
    test cx, cx
    jl short .branch_707
    mov edx, ecx
    jmp short .branch_6f2
    mov esi, dword [esp + 0x34]
    movsx eax, word [esp + 0x34]
    inc esi
    mov word [nosplit eax*2 + bunchlast], dx
    mov dword [esp + 0x34], esi
    mov eax, dword [esp + 0x34]
    cmp ax, word [bunch_count]
    jl short .branch_6e7
    cmp word [engine_289138], 0
    jg near .branch_04f
    jmp near drawrooms_return
