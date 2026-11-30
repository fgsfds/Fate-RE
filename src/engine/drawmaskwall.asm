; Clip a masked portal wall and dispatch its masked or translucent raster.
BITS 32
ORG 0x4d193

sector equ 0x27c3a0
wall equ 0x2310a0
picanm equ 0x1ed3a0
picsiz equ 0x1e5fe0
pow2long equ 0x14031
move_tile_heights equ 0x1f4020
dwall equ 0x1a63e0
globalpal equ 0x286adc
globalpicnum equ 0x289144
globalshade equ 0x286a88
globalxpanning equ 0x286abc
globalyscale equ 0x286ab4
globalzd equ 0x286a8c
globvis equ 0x286ab8
lwall equ 0x199150
swall equ 0x1a18e0
uwall equ 0x19aa60
globalorientation equ 0x286a84
globalypanning equ 0x286ac0
maskwall equ 0x19b6e0
scan_sector equ 0x1dbde0
scan_wall equ 0x1c2160
xb2 equ 0x1c3160
xb1 equ 0x1c5160
engine_1a3e60 equ 0x1a3e60
engine_19f360 equ 0x19f360
engine_286a9c equ 0x286a9c
engine_289146 equ 0x289146
engine_286ad8 equ 0x286ad8
engine_286a85 equ 0x286a85
engine_140b1 equ 0x140b1
engine_1d5560 equ 0x1d5560
engine_1db5e0 equ 0x1db5e0
engine_1da560 equ 0x1da560
engine_1a8960 equ 0x1a8960
engine_28912a equ 0x28912a
engine_14187 equ 0x14187
engine_2863cc equ 0x2863cc
engine_289124 equ 0x289124
engine_289128 equ 0x289128
engine_289122 equ 0x289122
wallmost equ 0x5e824
prepwall equ 0x4751e
animateoffs equ 0x50758
wallfront equ 0x45313
maskwallscan equ 0x49190
settransreverse equ 0x74450
settransnormal equ 0x743d0
transmaskwallscan equ 0x49dd1
transmaskvline_restore equ 0x4abbe

drawmaskwall_:
    push ebx
    push ecx
    push edx
    push esi
    push edi
    push ebp
    sub esp, 0x14
    movsx ebp, ax
    movsx ebp, word [nosplit ebp*2 + maskwall]
    movsx eax, word [nosplit ebp*2 + scan_sector]
    mov dword [esp + 8], eax
    mov edx, eax
    shl eax, 2
    movsx edi, word [nosplit ebp*2 + scan_wall]
    add eax, edx
    mov edx, sector
    shl eax, 3
    shl edi, 5
    add edx, eax
    add edi, wall
    mov dword [esp + 0xc], edx
    movsx edx, word [edi + 0xc]
    mov eax, edx
    shl eax, 2
    add eax, edx
    shl eax, 3
    mov ebx, dword [esp + 0xc]
    add eax, sector
    mov ecx, dword [ebx + 4]
    mov edx, dword [eax + 4]
    cmp edx, ecx
    jg short .branch_069
    mov edx, ecx

.branch_069:
    mov ebx, dword [esp + 0xc]
    mov dword [esp], edx
    mov edx, dword [eax + 8]
    mov esi, dword [ebx + 8]
    cmp edx, esi
    jge short .branch_07e
    mov eax, edx
    jmp short .branch_080

.branch_07e:
    mov eax, esi

.branch_080:
    mov ebx, dword [esp + 8]
    mov dword [esp + 4], eax
    mov edx, ebp
    xor ecx, ecx
    mov eax, uwall
    call wallmost
    mov eax, engine_1a3e60
    mov edx, ebp
    movsx ebx, word [edi + 0xc]
    xor ecx, ecx
    call wallmost
    mov eax, dword [ebp*4 + xb1]
    jmp short .branch_0cc

.branch_0b1:
    lea edx, [eax + eax]
    mov bx, word [edx + engine_1a3e60]
    cmp bx, word [edx + uwall]
    jle short .branch_0cb
    mov word [edx + uwall], bx

.branch_0cb:
    inc eax

.branch_0cc:
    mov esi, ebp
    shl esi, 2
    cmp eax, dword [esi + xb2]
    jle short .branch_0b1
    mov ecx, 1
    mov ebx, dword [esp + 8]
    mov eax, dwall
    mov edx, ebp
    call wallmost
    mov ecx, 1
    mov eax, engine_19f360
    mov edx, ebp
    movsx ebx, word [edi + 0xc]
    call wallmost
    mov eax, dword [esi + xb1]
    jmp short .branch_126

.branch_10b:
    lea edx, [eax + eax]
    mov bx, word [edx + engine_19f360]
    cmp bx, word [edx + dwall]
    jge short .branch_125
    mov word [edx + dwall], bx

.branch_125:
    inc eax

.branch_126:
    cmp eax, dword [ebp*4 + xb2]
    jle short .branch_10b
    mov edx, edi
    mov eax, ebp
    call prepwall
; C supplies the tile guard, panning, and animation flag test.
section .animation align=1 vstart=0x4d312 follows=.text
    je short .branch_19b
    movsx edx, word [nosplit ebp*2 + scan_wall]
    add edx, 0x4000
    call animateoffs
    add word [globalpicnum], ax

.branch_19b equ 0x4d32e
section .visibility align=1 vstart=0x4d337 follows=.animation
    mov eax, dword [engine_286a9c]
    mov dword [globvis], eax
    mov eax, dword [esp + 0xc]
    mov bh, byte [eax + 0x20]
    test bh, bh
    je short .branch_1d1
    mov al, bh
    add al, 0x10
    xor ebx, ebx
    mov bl, al
    mov eax, dword [globvis]
    imul ebx
    shrd eax, edx, 4
    mov dword [globvis], eax

.branch_1d1 equ 0x4d364
; C sets the wall palette before this continuation.
section .material_tail align=1 vstart=0x4d36e follows=.visibility
    movsx eax, word [globalpicnum]
    xor edx, edx
    mov dl, byte [eax + picsiz]
    sar edx, 4
    mov word [engine_289146], dx
    movsx edx, word [nosplit eax*2 + move_tile_heights]
    movsx eax, word [engine_289146]
    cmp edx, dword [eax*4 + pow2long]
    je short .branch_213
    inc word [engine_289146]

.branch_213:
    mov eax, 0x20
    mov cx, word [engine_289146]
    sub eax, ecx
    mov word [engine_289146], ax
    movsx ecx, word [engine_289146]
    xor eax, eax
    sub ecx, 0x13
    mov al, byte [edi + 0x17]
    shl eax, cl
    mov cl, byte [globalorientation]
    mov dword [globalyscale], eax
    test cl, 4
    jne short .branch_25d
    mov edx, dword [esp]
    mov eax, dword [engine_286ad8]
    mov ebx, dword [globalyscale]
    sub eax, edx
    imul eax, ebx
    jmp short .branch_271

.branch_25d:
    mov esi, dword [esp + 4]
    mov eax, dword [engine_286ad8]
    mov edi, dword [globalyscale]
    sub eax, esi
    imul eax, edi

.branch_271 equ 0x4d404
; The depth and vertical flip block comes from C.
section .occlusion align=1 vstart=0x4d447 follows=.material_tail
.branch_2b4:
    mov eax, dword [engine_140b1]
    dec eax
    mov dword [esp + 0x10], eax
    jmp near .branch_452

.branch_2c3 equ 0x4d456
; C supplies the overlap checks. Preserve their original near exits.
section .occlusion_left_exit align=1 vstart=0x4d46e follows=.occlusion
    jl near .branch_44e

section .occlusion_wallfront align=1 vstart=0x4d480 follows=.occlusion_left_exit
    jl near .branch_44e
    mov edx, ebp
    mov eax, esi
    call wallfront
    test eax, eax
    jne near .branch_44e
; C selects the left endpoint and loads and compares the right bounds.
section .occlusion_intersection_offsets align=1 vstart=0x4d4a9 follows=.occlusion_wallfront
    mov ecx, esi
    mov edx, ebp
    shl ecx, 2
    shl edx, 2

section .occlusion_intersection_select align=1 vstart=0x4d4c1 follows=.occlusion_intersection_offsets
    jge short .branch_334
    mov ecx, ebx
    jmp short .branch_336

.branch_334:
    mov ecx, edi

.branch_336:
    mov edx, dword [esp + 0x10]

section .occlusion_type_dispatch align=1 vstart=0x4d4d3 follows=.occlusion_intersection_select
    mov edi, ecx
    cmp dl, 1
    jb short .branch_367
    mov ecx, dword [esp + 0x10]
    shl esi, 2
    add ecx, ecx
    cmp dl, 1
    jbe near .branch_3e6
    cmp dl, 2
    je near .branch_41b
    jmp near .branch_44e

.branch_367:
    test dl, dl
    jne near .branch_44e
    cmp eax, ecx
    jg near .branch_44e
    mov edx, ebp
    shl edx, 2
.branch_390 equ 0x4d523
; C supplies the bounds comparisons and prepares the fill registers.
section .occlusion_left_coverage_exit align=1 vstart=0x4d515 follows=.occlusion_type_dispatch
    jne short .branch_390

section .occlusion_right_coverage_exit align=1 vstart=0x4d51d follows=.occlusion_left_coverage_exit
    je near .branch_52f

section .occlusion_fill align=1 vstart=0x4d537 follows=.occlusion_right_coverage_exit
    cmp ecx, 4
    jae short .branch_3b6
    test cl, 1
    je short .branch_3af
    stosb

.branch_3af:
    shr ecx, 1
    db 0xf3                       ; REP precedes the operand-size prefix
    stosw
    jmp short .branch_3e1

.branch_3b6:
    test edi, 1
    je short .branch_3c0
    stosb
    dec ecx

.branch_3c0:
    test edi, 2
    je short .branch_3cd
    stosw
    sub ecx, 2

.branch_3cd:
    mov ebx, ecx
    shr ecx, 2
    rep stosd
    test bl, 2
    je short .branch_3db
    stosw

.branch_3db:
    test bl, 1
    je short .branch_3e1
    stosb

.branch_3e1:
    jmp near .branch_44e

.branch_3e6 equ 0x4d579
; C computes the signed profile deltas for both merge loops.
section .occlusion_upper_merge_jump align=1 vstart=0x4d586 follows=.occlusion_fill
    jmp short .branch_415

.branch_415 equ 0x4d5a8
; The upper merge loop is supplied by C.
section .occlusion_lower_entry align=1 vstart=0x4d5ac follows=.occlusion_upper_merge_jump
    jmp short .branch_44e

.branch_41b equ 0x4d5ae
section .occlusion_lower_merge_jump align=1 vstart=0x4d5bb follows=.occlusion_lower_entry
    jmp short .branch_44a

.branch_44a equ 0x4d5dd
; The lower merge loop falls through directly to the common advance.
section .occlusion_advance align=1 vstart=0x4d5e1 follows=.occlusion_lower_merge_jump
.branch_44e:
    dec dword [esp + 0x10]

.branch_452:
    mov ebx, ebp
    mov eax, dword [esp + 0x10]
    shl ebx, 2
    test eax, eax
    jge near .branch_2c3
    ; C checks picking state and bounds before the original result stores.
section .picking_result align=1 vstart=0x4d635 follows=.occlusion_advance
    mov eax, dword [esp + 8]
    mov word [engine_289124], ax
    mov ax, word [nosplit ebp*2 + scan_wall]
    mov edi, 4
    mov word [engine_289128], ax
    mov eax, 1
    mov word [engine_289122], di
    mov word [engine_28912a], ax

.branch_4d1:
    mov al, byte [globalorientation]
    test al, 0x80
    jne short .branch_503
    push lwall
    mov ecx, dwall
    mov ebx, uwall
    push swall
    mov edx, dword [ebp*4 + xb2]
    mov eax, dword [ebp*4 + xb1]
    call maskwallscan
    jmp short .branch_52f

.branch_503:
    test al, 0x80
    je short .branch_51c
    test byte [engine_286a85], 2
    je short .branch_517
    call settransreverse
    jmp short .branch_51c

.branch_517:
    call settransnormal

.branch_51c:
    mov edx, dword [ebp*4 + xb2]
    mov eax, dword [ebp*4 + xb1]
    call transmaskwallscan

.branch_52f:
    add esp, 0x14
    jmp near transmaskvline_restore
