; Initialize the room view, scan sectors, and draw wall bunches in depth order.
BITS 32

activate_crush_numsectors equ 0x289154
totalclocklock equ 0x2863c0
frameplace equ 0x286b74
pow2char equ 0x14029
startdmost equ 0x1f8020
startumost equ 0x1f13a0
stereofps equ 0x14014
globalhoriz equ 0x286ae4
windowx1 equ 0x286b9c
windowy1 equ 0x286b94
xdimen equ 0x140b5
totalclock equ 0x287e88
sintable equ 0x2300a0
globalposx equ 0x286ad0
globalposy equ 0x286ad4
globalposz equ 0x286ad8
bunchfirst equ 0x1d7560
bunchlast equ 0x1d9560
scan_next equ 0x1d8560
scan_count equ 0x289130
bunch_count equ 0x289132
scan_wall equ 0x1c2160
remaining_columns equ 0x289134
gotsector equ 0x1ecda0
engine_14010 equ 0x14010
engine_286b98 equ 0x286b98
engine_286b90 equ 0x286b90
engine_286b00 equ 0x286b00
engine_1400c equ 0x1400c
engine_289148 equ 0x289148
engine_286af4 equ 0x286af4
engine_286b14 equ 0x286b14
engine_286acc equ 0x286acc
engine_286ba0 equ 0x286ba0
engine_286afc equ 0x286afc
engine_286aa0 equ 0x286aa0
engine_286ba8 equ 0x286ba8
engine_286bac equ 0x286bac
engine_286a9c equ 0x286a9c
engine_286a98 equ 0x286a98
engine_286a94 equ 0x286a94
engine_28914a equ 0x28914a
engine_286ac8 equ 0x286ac8
engine_286af8 equ 0x286af8
engine_286b38 equ 0x286b38
engine_286b40 equ 0x286b40
engine_286b24 equ 0x286b24
engine_13ff0 equ 0x13ff0
engine_14004 equ 0x14004
engine_1ecd20 equ 0x1ecd20
engine_19e6e0 equ 0x19e6e0
engine_1a7ce0 equ 0x1a7ce0
engine_140b1 equ 0x140b1
engine_1db560 equ 0x1db560
engine_1a31 equ 0x1a31
engine_28914c equ 0x28914c
engine_28914e equ 0x28914e
engine_287e84 equ 0x287e84
engine_1dda60 equ 0x1dda60
engine_2891d8 equ 0x2891d8
engine_1ec920 equ 0x1ec920
print_diagnostic equ 0x40bb4
runtime_exit equ 0x60353
updatesector equ 0x542c4
scansector equ 0x44bd6
bunchfront equ 0x45576
drawalls equ 0x45610
wallscan_restore equ 0x4918a
presentation_return equ 0x44764

section .drawrooms_44796 align=1 vstart=0x44796 follows=.text
drawrooms_:
; Retained branches use the original virtual targets across sections.
.branch_19e equ 0x44934
.branch_1f1 equ 0x44987
.branch_1f6 equ 0x4498c
.branch_20a equ 0x449a0
.branch_243 equ 0x449d9
.branch_2be equ 0x44a54
.branch_318 equ 0x44aae
.branch_359 equ 0x44aef
.branch_378 equ 0x44b0e
.branch_379 equ 0x44b0f
.branch_388 equ 0x44b1e
.branch_3b2 equ 0x44b48
.branch_3b3 equ 0x44b49
.branch_3d8 equ 0x44b6e
.branch_405 equ 0x44b9b
.branch_409 equ 0x44b9f

    push esi
    push edi
    push ebp

section .drawrooms_447f8 align=1 vstart=0x447f8 follows=.drawrooms_44796
    imul ebx
    shrd eax, edx, 0x10

section .drawrooms_44844 align=1 vstart=0x44844 follows=.drawrooms_447f8
    imul ebx
    shrd eax, edx, 0x10

section .drawrooms_4485a align=1 vstart=0x4485a follows=.drawrooms_44844
    imul ebx
    shrd eax, edx, 0x10

section .drawrooms_4486b align=1 vstart=0x4486b follows=.drawrooms_4485a
    imul ebx
    shrd eax, edx, 0x10

section .drawrooms_4487b align=1 vstart=0x4487b follows=.drawrooms_4486b
    imul ebx
    shrd eax, edx, 8

section .drawrooms_448d6 align=1 vstart=0x448d6 follows=.drawrooms_4487b
    je near .branch_1f6

section .drawrooms_448e3 align=1 vstart=0x448e3 follows=.drawrooms_448d6
    jne short .branch_19e

section .drawrooms_448f0 align=1 vstart=0x448f0 follows=.drawrooms_448e3
    imul ebx
    shrd eax, edx, 0x18

section .drawrooms_4490f align=1 vstart=0x4490f follows=.drawrooms_448f0
    imul ebx
    shrd eax, edx, 0x18

section .drawrooms_4492b align=1 vstart=0x4492b follows=.drawrooms_4490f
    jne short .branch_1f6

section .drawrooms_44932 align=1 vstart=0x44932 follows=.drawrooms_4492b
    jmp short .branch_1f1

section .drawrooms_4493f align=1 vstart=0x4493f follows=.drawrooms_44932
    imul ebx
    shrd eax, edx, 0x18

section .drawrooms_4495e align=1 vstart=0x4495e follows=.drawrooms_4493f
    imul ebx
    shrd eax, edx, 0x18

section .drawrooms_4497b align=1 vstart=0x4497b follows=.drawrooms_4495e
    jne short .branch_1f6

section .drawrooms_4498c align=1 vstart=0x4498c follows=.drawrooms_4497b
    cmp dword [engine_14004], 0
    jle short .branch_20a
    mov eax, 2
    mov edx, 0x3c4
    out dx, al
    movsx ecx, word [activate_crush_numsectors]
    mov edi, engine_1ecd20
    add ecx, 0x1f
    xor eax, eax
    sar ecx, 5
    mov edx, startumost
    rep stosd
    mov esi, dword [windowx1]
    mov ebx, dword [xdimen]
    mov di, word [windowy1]
    add esi, esi
    dec ebx
    add edx, esi
    add esi, startdmost
    mov eax, ebx
    mov cx, word [edx + eax*2]
    sub ecx, edi
    mov word [nosplit ebx*2 + engine_19e6e0], cx
    mov cx, word [esi + eax*2]
    sub ecx, edi
    mov word [nosplit ebx*2 + engine_1a7ce0], cx
    dec ebx
    jne short .branch_243
    mov ax, word [edx]
    sub eax, edi
    mov word [engine_19e6e0], ax
    mov ax, word [esi]
    sub eax, edi
    mov ebx, dword [engine_140b1]
    mov word [engine_1a7ce0], ax
    test ebx, ebx
    jge short .branch_2be
    mov ebx, engine_1db560
    xor eax, eax
    mov ecx, 0x20
    mov edx, dword [ebx + ecx*4 - 4]
    ror edx, cl
    adc eax, edx
    bswap eax
    loop 0x44a26
    cmp eax, 0x56c764d4
    je short .branch_2be
    mov eax, 3
    int 0x10
    push engine_1a31
    call print_diagnostic
    add esp, 4
    xor eax, eax
    call runtime_exit
    mov ebx, engine_28914a
    mov ax, word [xdimen]
    mov edx, dword [globalposy]
    xor ecx, ecx
    mov word [remaining_columns], ax
    mov word [scan_count], cx
    mov word [bunch_count], cx
    mov word [engine_28914c], cx
    xor ecx, ecx
    xor eax, eax
    mov dword [engine_140b1], ecx
    mov word [engine_28914e], ax
    mov eax, dword [globalposx]
    mov dword [engine_287e84], ecx
    call updatesector
    movsx eax, word [engine_28914a]
    call scansector
    mov dx, word [bunch_count]
    test dx, dx
    jle near wallscan_restore
    cmp word [remaining_columns], 0
    jle near wallscan_restore
    movsx ecx, dx
    mov edi, engine_1dda60
    add ecx, 3
    xor eax, eax
    sar ecx, 2
    mov ebx, 1
    rep stosd
    mov ah, 1
    xor ecx, ecx
    mov byte [engine_1dda60], ah
    jmp short .branch_379
    mov edx, ecx
    mov eax, ebx
    call bunchfront
    test eax, eax
    jl short .branch_378
    mov dl, 1
    mov byte [ebx + engine_1dda60], dl
    jne short .branch_378
    mov byte [ecx + engine_1dda60], dl
    mov ecx, ebx
    inc ebx
    movsx eax, word [bunch_count]
    cmp ebx, eax
    jl short .branch_359
    xor ebx, ebx
    jmp short .branch_3b3
    cmp byte [ebx + engine_1dda60], 0
    jne short .branch_3b2
    mov edx, ecx
    mov eax, ebx
    call bunchfront
    test eax, eax
    jl short .branch_3b2
    mov dl, 1
    mov byte [ebx + engine_1dda60], dl
    jne short .branch_3b2
    mov byte [ecx + engine_1dda60], dl
    mov ecx, ebx
    xor ebx, ebx
    inc ebx
    movsx eax, word [bunch_count]
    cmp ebx, eax
    jl short .branch_388
    mov eax, ecx
    call drawalls
    cmp byte [engine_2891d8], 0
    je short .branch_409
    movsx eax, word [nosplit ecx*2 + bunchfirst]
    jmp short .branch_405
    lea ebx, [eax + eax]
    mov si, word [ebx + scan_wall]
    and esi, 7
    movsx eax, word [ebx + scan_wall]
    movsx esi, si
    sar eax, 3
    mov dl, byte [esi + pow2char]
    or byte [eax + engine_1ec920], dl
    movsx eax, word [ebx + scan_next]
    test eax, eax
    jge short .branch_3d8
    mov si, word [bunch_count]
    dec esi
    movsx eax, si
    mov word [bunch_count], si
    mov bx, word [nosplit eax*2 + bunchfirst]
    mov ax, word [nosplit eax*2 + bunchlast]
    mov word [nosplit ecx*2 + bunchfirst], bx
    mov word [nosplit ecx*2 + bunchlast], ax
    jmp near .branch_318
