; Clip and rasterize a rotated sprite for the active video backend.
BITS 32

chainstat equ 0x14003
transarea equ 0x14008
pow2char equ 0x14029
xdimen equ 0x140b5
faketimerhandler equ 0x31ec4
select_vesa_draw_page equ 0x4417c
loadtile equ 0x4bb0d
restore_sprite_registers equ 0x573a6
sub_59135 equ 0x59135
setupvlineasm equ 0x742d0
setupmvlineasm equ 0x742f0
prevlineasm1 equ 0x74320
mvlineasm1 equ 0x74370
settransnormal equ 0x743d0
settransreverse equ 0x74450
vlineasm4 equ 0x74510
mvlineasm4 equ 0x74660
setupspritevline equ 0x748e0
spritevline equ 0x7492c
msetupspritevline equ 0x74950
mspritevline equ 0x749a0
tsetupspritevline equ 0x749c0
tspritevline equ 0x749f0
setup_sprite_horizontal_unrolled equ 0x75080
draw_sprite_horizontal_unrolled equ 0x75120
setup_sprite_horizontal_masked equ 0x75230
draw_sprite_horizontal_masked equ 0x75250
setup_sprite_horizontal_reverse equ 0x752b0
draw_sprite_horizontal_reverse equ 0x75310
lastx equ 0x197d50
engine_199010 equ 0x199010
engine_199014 equ 0x199014
engine_199018 equ 0x199018
engine_19901c equ 0x19901c
engine_199020 equ 0x199020
engine_199024 equ 0x199024
engine_199028 equ 0x199028
engine_19902c equ 0x19902c
engine_199030 equ 0x199030
engine_199034 equ 0x199034
engine_199038 equ 0x199038
engine_19903c equ 0x19903c
engine_199040 equ 0x199040
engine_199044 equ 0x199044
engine_199048 equ 0x199048
engine_19904c equ 0x19904c
lower_plane_edge equ 0x19f360
upper_clip_edge equ 0x1a3e60
frame_state_1a3e62 equ 0x1a3e62
rx1 equ 0x1cd160
engine_1cd164 equ 0x1cd164
engine_1cd168 equ 0x1cd168
engine_1cd16c equ 0x1cd16c
ry1 equ 0x1d1160
engine_1d1164 equ 0x1d1164
engine_1d1168 equ 0x1d1168
engine_1d116c equ 0x1d116c
engine_1ecda0 equ 0x1ecda0
picanm equ 0x1ed3a0
startumost equ 0x1f13a0
engine_1f13a2 equ 0x1f13a2
tilesizx equ 0x1f2020
tilesizy equ 0x1f4020
startdmost equ 0x1f8020
walock equ 0x1f8ca0
waloff equ 0x1ffca0
palookup equ 0x203ca0
sintable equ 0x2300a0
viewingrange_scaled equ 0x286b00
chainplace equ 0x286b4c
frame_state_286b50 equ 0x286b50
skip_bank_switch equ 0x286b54
draw_page_address equ 0x286b74
use_software_framebuffer equ 0x286b84
viewingrange_reciprocal equ 0x286bac
ylookup equ 0x286bb0
ylookup_second_row equ 0x286bb4
viewingrange equ 0x287e7c
xdim equ 0x287e90
numpalookups equ 0x289156
video_backend equ 0x2891db

; References across sections retain their original virtual addresses.
rotated_sprite_branch_57403 equ 0x57403
rotated_sprite_branch_57441 equ 0x57441
rotated_sprite_branch_5745c equ 0x5745c
rotated_sprite_branch_574e8 equ 0x574e8
rotated_sprite_branch_57504 equ 0x57504
rotated_sprite_branch_5754b equ 0x5754b
rotated_sprite_branch_57595 equ 0x57595
rotated_sprite_branch_575c5 equ 0x575c5
rotated_sprite_branch_575cd equ 0x575cd
rotated_sprite_branch_57670 equ 0x57670
rotated_sprite_branch_576a6 equ 0x576a6
rotated_sprite_branch_57728 equ 0x57728
rotated_sprite_branch_5775e equ 0x5775e
rotated_sprite_branch_577bf equ 0x577bf
rotated_sprite_branch_577ec equ 0x577ec
rotated_sprite_branch_57803 equ 0x57803
rotated_sprite_branch_5786a equ 0x5786a
rotated_sprite_branch_57897 equ 0x57897
rotated_sprite_branch_578af equ 0x578af
rotated_sprite_branch_578b4 equ 0x578b4
rotated_sprite_branch_578d6 equ 0x578d6
rotated_sprite_branch_578de equ 0x578de
rotated_sprite_branch_578e1 equ 0x578e1
rotated_sprite_branch_57902 equ 0x57902
rotated_sprite_branch_5791c equ 0x5791c
rotated_sprite_branch_57962 equ 0x57962
rotated_sprite_branch_5797e equ 0x5797e
rotated_sprite_branch_57980 equ 0x57980
rotated_sprite_branch_579fd equ 0x579fd
rotated_sprite_branch_57a2f equ 0x57a2f
rotated_sprite_branch_57a3f equ 0x57a3f
rotated_sprite_branch_57af6 equ 0x57af6
rotated_sprite_branch_57b35 equ 0x57b35
rotated_sprite_branch_57b96 equ 0x57b96
rotated_sprite_branch_57ba0 equ 0x57ba0
rotated_sprite_branch_57bf5 equ 0x57bf5
rotated_sprite_branch_57c0b equ 0x57c0b
rotated_sprite_branch_57c14 equ 0x57c14
rotated_sprite_branch_57c6b equ 0x57c6b
rotated_sprite_branch_57c88 equ 0x57c88
rotated_sprite_branch_57d1f equ 0x57d1f
rotated_sprite_branch_57d20 equ 0x57d20
rotated_sprite_branch_57d46 equ 0x57d46
rotated_sprite_branch_57d48 equ 0x57d48
rotated_sprite_branch_57d56 equ 0x57d56
rotated_sprite_branch_57d6a equ 0x57d6a
rotated_sprite_branch_57d78 equ 0x57d78
rotated_sprite_branch_57d8f equ 0x57d8f
rotated_sprite_branch_57d91 equ 0x57d91
rotated_sprite_branch_57d9e equ 0x57d9e
rotated_sprite_branch_57dad equ 0x57dad
rotated_sprite_branch_57db1 equ 0x57db1
rotated_sprite_branch_57db5 equ 0x57db5
rotated_sprite_branch_57dc3 equ 0x57dc3
rotated_sprite_branch_57e0b equ 0x57e0b
rotated_sprite_branch_57e50 equ 0x57e50
rotated_sprite_branch_57e97 equ 0x57e97
rotated_sprite_branch_57ee0 equ 0x57ee0
rotated_sprite_branch_57f32 equ 0x57f32
rotated_sprite_branch_57f72 equ 0x57f72
rotated_sprite_branch_57fc1 equ 0x57fc1
rotated_sprite_branch_58010 equ 0x58010
rotated_sprite_branch_5805f equ 0x5805f
rotated_sprite_branch_5808b equ 0x5808b
rotated_sprite_branch_580dc equ 0x580dc
rotated_sprite_branch_58116 equ 0x58116
rotated_sprite_branch_58152 equ 0x58152
rotated_sprite_branch_58197 equ 0x58197
rotated_sprite_branch_581b0 equ 0x581b0
rotated_sprite_branch_581f5 equ 0x581f5
rotated_sprite_branch_5823c equ 0x5823c
rotated_sprite_branch_58285 equ 0x58285
rotated_sprite_branch_582d7 equ 0x582d7
rotated_sprite_branch_58317 equ 0x58317
rotated_sprite_branch_58366 equ 0x58366
rotated_sprite_branch_583b5 equ 0x583b5
rotated_sprite_branch_58404 equ 0x58404
rotated_sprite_branch_58430 equ 0x58430
rotated_sprite_branch_58481 equ 0x58481
rotated_sprite_branch_584bb equ 0x584bb
rotated_sprite_branch_584f7 equ 0x584f7
rotated_sprite_branch_58533 equ 0x58533
rotated_sprite_branch_58538 equ 0x58538
rotated_sprite_branch_5853b equ 0x5853b
rotated_sprite_branch_5854c equ 0x5854c
rotated_sprite_branch_585ac equ 0x585ac
rotated_sprite_branch_585c2 equ 0x585c2
rotated_sprite_branch_585cf equ 0x585cf
rotated_sprite_branch_58601 equ 0x58601
rotated_sprite_branch_58615 equ 0x58615
rotated_sprite_branch_58662 equ 0x58662
rotated_sprite_branch_5867c equ 0x5867c
rotated_sprite_branch_586a0 equ 0x586a0
rotated_sprite_branch_586c7 equ 0x586c7
rotated_sprite_branch_58791 equ 0x58791
rotated_sprite_branch_587b7 equ 0x587b7
rotated_sprite_branch_587dd equ 0x587dd
rotated_sprite_branch_587e8 equ 0x587e8
rotated_sprite_branch_58815 equ 0x58815
rotated_sprite_branch_588eb equ 0x588eb
rotated_sprite_branch_5890e equ 0x5890e
rotated_sprite_branch_5892f equ 0x5892f
rotated_sprite_branch_58953 equ 0x58953
rotated_sprite_branch_58a25 equ 0x58a25
rotated_sprite_branch_58a2c equ 0x58a2c
rotated_sprite_branch_58a48 equ 0x58a48
rotated_sprite_branch_58a6e equ 0x58a6e
rotated_sprite_branch_58a94 equ 0x58a94
rotated_sprite_branch_58a9b equ 0x58a9b
rotated_sprite_branch_58abd equ 0x58abd
rotated_sprite_branch_58ae0 equ 0x58ae0
rotated_sprite_branch_58b01 equ 0x58b01
rotated_sprite_branch_58b28 equ 0x58b28
rotated_sprite_branch_58be5 equ 0x58be5
rotated_sprite_branch_58c10 equ 0x58c10
rotated_sprite_branch_58c44 equ 0x58c44
rotated_sprite_branch_58c4f equ 0x58c4f
rotated_sprite_branch_58c72 equ 0x58c72
rotated_sprite_branch_58c7c equ 0x58c7c
rotated_sprite_branch_58ca3 equ 0x58ca3
rotated_sprite_branch_58d5f equ 0x58d5f
rotated_sprite_branch_58d8b equ 0x58d8b
rotated_sprite_branch_58db7 equ 0x58db7
rotated_sprite_branch_58e10 equ 0x58e10
rotated_sprite_branch_58e28 equ 0x58e28
rotated_sprite_branch_58e55 equ 0x58e55
rotated_sprite_branch_58e5a equ 0x58e5a
rotated_sprite_branch_58e63 equ 0x58e63
rotated_sprite_branch_58ec5 equ 0x58ec5
rotated_sprite_branch_58edf equ 0x58edf
rotated_sprite_branch_58f0e equ 0x58f0e
rotated_sprite_branch_58f44 equ 0x58f44
rotated_sprite_branch_58f75 equ 0x58f75
rotated_sprite_branch_58fb7 equ 0x58fb7
rotated_sprite_branch_58ff7 equ 0x58ff7
rotated_sprite_branch_59019 equ 0x59019
rotated_sprite_branch_59035 equ 0x59035
rotated_sprite_branch_590bc equ 0x590bc
rotated_sprite_branch_590ca equ 0x590ca
rotated_sprite_branch_590e2 equ 0x590e2
rotated_sprite_branch_590e7 equ 0x590e7
rotated_sprite_branch_590e8 equ 0x590e8
rotated_sprite_branch_590f2 equ 0x590f2
rotated_sprite_branch_5912a equ 0x5912a

section .rotated_sprite_573ac align=1 vstart=0x573ac follows=.text
    push esi
    push edi
    push ebp
    sub esp, strict dword 0xc4

section .rotated_sprite_573f7 align=1 vstart=0x573f7 follows=.rotated_sprite_573ac
    jz short rotated_sprite_branch_57403

section .rotated_sprite_57401 align=1 vstart=0x57401 follows=.rotated_sprite_573f7
    jmp short rotated_sprite_branch_57441

section .rotated_sprite_5744f align=1 vstart=0x5744f follows=.rotated_sprite_57401
    jz short rotated_sprite_branch_5745c

section .rotated_sprite_5749a align=1 vstart=0x5749a follows=.rotated_sprite_5744f
    and eax, strict dword 0xff
    jz near rotated_sprite_branch_5754b

section .rotated_sprite_574d3 align=1 vstart=0x574d3 follows=.rotated_sprite_5749a
    jnz short rotated_sprite_branch_574e8
    mov ecx, 0x140
    mov ebp, [viewingrange_scaled]
    mov ebx, [xdimen]
    jmp short rotated_sprite_branch_57504
    mov ecx, 0x140
    mov ebx, [viewingrange]
    mov eax, [xdim]
    imul ebx
    idiv ecx
    mov ebx, [xdim]
    mov ebp, eax
    mov eax, edi
    mov edi, [esp + 0x48]
    imul ebx
    idiv ecx
    add edi, eax
    mov eax, [esp + 0xe8]
    mov ecx, [esp + 0xf0]
    mov ebx, ebp
    add ecx, eax
    mov eax, [esp + 0x50]
    add ecx, 0x2
    sub eax, strict dword 0x640000
    shl ecx, byte 0xf
    imul ebx
    shrd eax, edx, byte 0x10
    add ecx, eax
    mov eax, [esp + 0x58]
    mov [esp + 0x50], ecx
    imul ebx
    shrd eax, edx, byte 0x10
    mov [esp + 0x58], eax
    mov ebx, [esp + 0x58]
    mov eax, [esp + 0x44]
    imul ebx
    shrd eax, edx, byte 0xe
    mov ecx, eax
    mov [esp + 0xa0], eax
    mov eax, [esp + 0x40]
    imul ebx
    shrd eax, edx, byte 0xe
    mov edx, eax
    mov [esp + 0xac], eax
    mov al, [esp + 0xe0]
    and al, 0x2
    and eax, strict dword 0xff
    jnz short rotated_sprite_branch_57595
    mov al, [esp + 0xe0]
    and al, 0x8
    and eax, strict dword 0xff
    jnz short rotated_sprite_branch_575c5
    mov eax, [esp + 0xa0]
    mov ebx, [viewingrange_reciprocal]
    imul ebx
    shrd eax, edx, byte 0x10
    mov ebx, [viewingrange_reciprocal]
    mov [esp + 0x78], eax
    mov eax, [esp + 0xac]
    imul ebx
    shrd eax, edx, byte 0x10
    mov [esp + 0x20], eax
    jmp short rotated_sprite_branch_575cd
    mov [esp + 0x78], ecx
    mov [esp + 0x20], edx
    mov edx, [esp + 0xac]
    imul edx, [esp + 0x54]
    mov eax, [esp + 0xa0]
    imul eax, esi
    add eax, edx
    mov edx, [esp + 0x50]
    sub edx, eax
    mov eax, [esp + 0x4c]
    mov [ry1], edx
    mov edx, [esp + 0xac]
    imul edx, eax
    mov eax, [ry1]
    mov ebx, [esp + 0xa8]
    add eax, edx
    mov edx, [esp + 0xa0]
    imul edx, ebx
    mov [engine_1d1164], eax
    mov eax, [ry1]
    add eax, edx
    mov edx, [engine_1d1164]
    mov [engine_1d116c], eax
    add edx, eax
    mov eax, [ry1]
    sub edx, eax
    mov eax, [esp + 0xe8]
    shl eax, byte 0x10
    mov [esp + 0x74], eax
    mov ebp, [esp + 0x74]
    mov eax, [ry1]
    mov [engine_1d1168], edx
    cmp eax, ebp
    jnl short rotated_sprite_branch_57670
    cmp ebp, [engine_1d1164]
    jng short rotated_sprite_branch_57670
    cmp edx, ebp
    jnl short rotated_sprite_branch_57670
    cmp ebp, [engine_1d116c]
    jg near rotated_sprite_branch_5912a
    mov eax, [esp + 0xf0]
    shl eax, byte 0x10
    mov [esp + 0x74], eax
    mov ebp, [esp + 0x74]
    cmp ebp, [ry1]
    jnl short rotated_sprite_branch_576a6
    cmp ebp, [engine_1d1164]
    jnl short rotated_sprite_branch_576a6
    cmp ebp, [engine_1d1168]
    jnl short rotated_sprite_branch_576a6
    cmp ebp, [engine_1d116c]
    jl near rotated_sprite_branch_5912a
    mov eax, [esp + 0x78]
    imul eax, [esp + 0x54]
    imul esi, [esp + 0x20]
    mov ebx, [esp + 0x4c]
    mov edx, [esp + 0x78]
    imul edx, ebx
    sub eax, esi
    sub edi, eax
    mov ecx, [esp + 0xa8]
    mov [rx1], edi
    lea eax, [edi + edx]
    mov edx, [esp + 0x20]
    imul edx, ecx
    mov [engine_1cd164], eax
    mov eax, edi
    sub eax, edx
    mov edx, [engine_1cd164]
    mov [engine_1cd16c], eax
    add edx, eax
    mov eax, [esp + 0xe4]
    shl eax, byte 0x10
    sub edx, edi
    mov [esp + 0x74], eax
    mov eax, edi
    mov edi, [esp + 0x74]
    mov [engine_1cd168], edx
    cmp eax, edi
    jnl short rotated_sprite_branch_57728
    cmp edi, [engine_1cd164]
    jng short rotated_sprite_branch_57728
    cmp edx, edi
    jnl short rotated_sprite_branch_57728
    cmp edi, [engine_1cd16c]
    jg near rotated_sprite_branch_5912a
    mov eax, [esp + 0xec]
    shl eax, byte 0x10
    mov [esp + 0x74], eax
    mov ecx, [esp + 0x74]
    cmp ecx, [rx1]
    jnl short rotated_sprite_branch_5775e
    cmp ecx, [engine_1cd164]
    jnl short rotated_sprite_branch_5775e
    cmp ecx, [engine_1cd168]
    jnl short rotated_sprite_branch_5775e
    cmp ecx, [engine_1cd16c]
    jl near rotated_sprite_branch_5912a
    mov ecx, [esp + 0xf0]
    mov ebx, [esp + 0xec]
    mov eax, [rx1]
    mov edx, [esp + 0xe8]
    mov [esp + 0x38], eax
    inc ecx
    inc ebx
    shl edx, byte 0x10
    mov eax, [ry1]
    shl ecx, byte 0x10
    mov [esp + 0x34], eax
    mov eax, [esp + 0xe4]
    shl ebx, byte 0x10
    shl eax, byte 0x10
    call sub_59135
    mov ebp, eax
    cmp eax, 0x3
    jl near rotated_sprite_branch_5912a
    mov eax, [rx1]
    dec ebp
    mov [esp + 0x68], eax
    mov [esp + 0x64], eax
    xor eax, eax
    jmp near rotated_sprite_branch_578e1
    mov edx, [nosplit ebp*4 + rx1]
    mov esi, [esp + 0x68]
    mov [esp + 0x70], edx
    mov edx, [nosplit eax*4 + rx1]
    mov edi, [esp + 0x70]
    mov [esp + 0x24], edx
    mov edx, [esp + 0x70]
    sar edi, byte 0x10
    cmp edx, esi
    jnl short rotated_sprite_branch_577ec
    mov [esp + 0x68], edx
    mov ecx, [esp + 0x24]
    mov edx, [esp + 0x70]
    mov ebx, [esp + 0x64]
    sar ecx, byte 0x10
    cmp edx, ebx
    jng short rotated_sprite_branch_57803
    mov [esp + 0x64], edx
    cmp edi, ecx
    jz near rotated_sprite_branch_578de
    mov ebx, [esp + 0x24]
    mov esi, [esp + 0x70]
    mov eax, [nosplit eax*4 + ry1]
    mov edx, [nosplit ebp*4 + ry1]
    mov [esp + 0xb4], eax
    sub ebx, esi
    sub eax, edx
    mov [esp + 0x2c], edx
    mov edx, eax
    sar edx, byte 0x10
    shl eax, byte 0x10
    idiv ebx
    mov esi, eax
    cmp ecx, edi
    jng short rotated_sprite_branch_5786a
    mov eax, edi
    shl eax, byte 0x10
    mov edx, [esp + 0x70]
    add eax, strict dword 0xffff
    mov ebx, esi
    sub eax, edx
    imul ebx
    shrd eax, edx, byte 0x10
    mov edx, [esp + 0x2c]
    sub ecx, edi
    add edx, eax
    lea eax, [edi + edi]
    add eax, upper_clip_edge
    jmp short rotated_sprite_branch_57897
    mov eax, ecx
    shl eax, byte 0x10
    mov ebx, [esp + 0x24]
    add eax, strict dword 0xffff
    sub eax, ebx
    mov ebx, esi
    imul ebx
    shrd eax, edx, byte 0x10
    mov edx, [esp + 0xb4]
    sub edi, ecx
    add edx, eax
    lea eax, [ecx + ecx]
    add eax, lower_plane_edge
    mov ecx, edi
    test ecx, ecx
    jz short rotated_sprite_branch_578de
    test al, 0x2
    jz short rotated_sprite_branch_578af
    mov ebx, edx
    sar ebx, byte 0x10
    mov [eax], bx
    add edx, esi
    add eax, 0x2
    dec ecx
    jz short rotated_sprite_branch_578de
    sub ecx, 0x2
    jc short rotated_sprite_branch_578d6
    mov ebx, edx
    add edx, esi
    sar ebx, byte 0x10
    mov edi, edx
    and edi, strict dword 0xffff0000
    add edx, esi
    add ebx, edi
    mov [eax], ebx
    add eax, 0x4
    sub ecx, 0x2
    jnc short rotated_sprite_branch_578b4
    test cl, 0x1
    jz short rotated_sprite_branch_578de
    mov ebx, edx
    sar ebx, byte 0x10
    mov [eax], bx
    mov eax, ebp
    dec ebp
    test ebp, ebp
    jnl near rotated_sprite_branch_577bf
    movsx edx, word [esp + 0xd4]
    cmp dword [nosplit edx*4 + waloff], 0x0
    jnz short rotated_sprite_branch_57902
    mov eax, edx
    call loadtile
    movsx eax, word [esp + 0xd4]
    mov ebx, eax
    cmp byte [eax + walock], 0xc8
    jnc short rotated_sprite_branch_5791c
    mov byte [eax + walock], 0xc7
    shr eax, byte 0x3
    and ebx, 0x7
    mov dl, [eax + engine_1ecda0]
    mov bl, [ebx + pow2char]
    or dl, bl
    mov [eax + engine_1ecda0], dl
    movsx eax, word [esp + 0xd4]
    mov eax, [nosplit eax*4 + waloff]
    mov [esp + 0xa4], eax
    movsx eax, word [numpalookups]
    movsx edx, byte [esp + 0xd8]
    dec eax
    cmp edx, eax
    jnl short rotated_sprite_branch_57962
    mov eax, edx
    test eax, eax
    jng short rotated_sprite_branch_5797e
    movsx eax, word [numpalookups]
    movsx edx, byte [esp + 0xd8]
    dec eax
    cmp edx, eax
    jnl short rotated_sprite_branch_57980
    mov eax, edx
    jmp short rotated_sprite_branch_57980
    xor eax, eax
    mov [esp + 0xd8], al
    xor eax, eax
    movsx edx, byte [esp + 0xd8]
    mov al, [esp + 0xdc]
    shl edx, byte 0x8
    mov eax, [nosplit eax*4 + palookup]
    mov ebx, [esp + 0x58]
    add eax, edx
    mov edx, 0x1
    mov [esp + 0x5c], eax
    xor eax, eax
    idiv ebx
    mov ebx, eax
    mov eax, [esp + 0x40]
    imul ebx
    shrd eax, edx, byte 0xe
    mov esi, eax
    mov [esp + 0xa0], eax
    mov eax, [esp + 0x44]
    imul ebx
    shrd eax, edx, byte 0xe
    mov edx, eax
    mov [esp + 0xac], eax
    mov al, [esp + 0xe0]
    and al, 0x2
    and eax, strict dword 0xff
    jnz short rotated_sprite_branch_579fd
    mov al, [esp + 0xe0]
    and al, 0x8
    and eax, strict dword 0xff
    jnz short rotated_sprite_branch_57a2f
    mov eax, [esp + 0xa0]
    mov ebx, [viewingrange]
    neg eax
    imul ebx
    shrd eax, edx, byte 0x10
    mov ebx, [viewingrange]
    mov [esp + 0x20], eax
    mov eax, [esp + 0xac]
    imul ebx
    shrd eax, edx, byte 0x10
    mov [esp + 0x78], eax
    jmp short rotated_sprite_branch_57a3f
    mov ecx, esi
    mov [esp + 0x20], esi
    neg ecx
    mov [esp + 0x78], edx
    mov [esp + 0x20], ecx
    mov eax, [esp + 0x68]
    mov edi, [esp + 0x38]
    mov ecx, 0xffff
    mov ebx, [esp + 0x78]
    xor esi, esi
    sar eax, byte 0x10
    mov [esp + 0xb0], esi
    mov [esp + 0x70], eax
    mov eax, [esp + 0x64]
    mov ebp, [esp + 0x70]
    sar eax, byte 0x10
    shl ebp, byte 0x10
    mov [esp + 0x24], eax
    dec ebp
    mov eax, [esp + 0x34]
    sub ebp, edi
    sub ecx, eax
    mov edi, [esp + 0xa0]
    mov esi, ecx
    mov eax, ebp
    imul ebx
    xchg eax, esi
    mov ebx, edx
    imul edi
    add eax, esi
    adc edx, ebx
    shrd eax, edx, byte 0x10
    mov edi, [esp + 0xac]
    mov ebx, [esp + 0x20]
    mov [esp + 0xb8], eax
    mov esi, ecx
    mov eax, ebp
    imul ebx
    xchg eax, esi
    mov ebx, edx
    imul edi
    add eax, esi
    adc edx, ebx
    shrd eax, edx, byte 0x10
    mov edx, eax
    mov [esp + 0x28], eax
    mov al, [esp + 0xe0]
    and al, 0x4
    and eax, strict dword 0xff
    jz short rotated_sprite_branch_57af6
    mov ecx, [esp + 0x20]
    mov ebx, edi
    mov eax, [esp + 0xa8]
    neg ebx
    shl eax, byte 0x10
    neg ecx
    dec eax
    mov [esp + 0xac], ebx
    sub eax, edx
    mov [esp + 0x20], ecx
    mov [esp + 0x28], eax
    xor eax, eax
    mov al, [video_backend]
    cmp eax, 0x1
    jnz short rotated_sprite_branch_57b35
    mov al, [esp + 0xe0]
    and al, 0x80
    and eax, strict dword 0xff
    jz short rotated_sprite_branch_57b35
    mov esi, [skip_bank_switch]
    test esi, esi
    jnz short rotated_sprite_branch_57b35
    mov eax, [use_software_framebuffer]
    mov [esp + 0x3c], eax
    mov eax, [frame_state_286b50]
    mov [use_software_framebuffer], esi
    call select_vesa_draw_page
    cmp byte [chainstat], 0x0
    jnz near rotated_sprite_branch_58db7
    mov al, [esp + 0xe0]
    and al, 0x1
    and eax, strict dword 0xff
    jnz near rotated_sprite_branch_58db7
    mov eax, [esp + 0xbc]
    and ah, 0x3
    cwde
    test eax, eax
    jnz near rotated_sprite_branch_5854c
    cmp dword [esp + 0xa8], strict dword 0x100
    jg near rotated_sprite_branch_5854c
    mov al, [esp + 0xe0]
    and al, 0x40
    and eax, strict dword 0xff
    jz short rotated_sprite_branch_57b96
    mov eax, 0x18
    call setupvlineasm
    jmp short rotated_sprite_branch_57ba0
    mov eax, 0x18
    call setupmvlineasm
    mov ebx, [esp + 0x28]
    mov ecx, [esp + 0xac]
    mov eax, [esp + 0x5c]
    mov ebp, [esp + 0x70]
    shl ebx, byte 0x8
    shl ecx, byte 0x8
    mov [engine_19901c], eax
    mov [engine_199018], eax
    mov [engine_199014], eax
    mov [engine_199010], eax
    mov [esp + 0x28], ebx
    mov [esp + 0xac], ecx
    mov [engine_19902c], ecx
    mov [engine_199028], ecx
    mov [engine_199024], ecx
    mov [engine_199020], ecx
    jmp near rotated_sprite_branch_5853b
    mov byte [esp + 0xc0], 0xf
    mov eax, ecx
    sub eax, ebp
    cmp eax, 0x4
    jl short rotated_sprite_branch_57c0b
    mov eax, 0x4
    mov edi, eax
    xor ecx, ecx
    jmp near rotated_sprite_branch_57d20
    mov eax, [esp + 0x78]
    mov edx, [esp + 0xb8]
    add edx, eax
    lea eax, [ecx + ebp]
    add eax, eax
    mov [esp + 0xb8], edx
    movsx edx, word [eax + upper_clip_edge]
    mov [esp + 0x2c], edx
    movsx edx, word [eax + lower_plane_edge]
    mov [esp + 0xb4], edx
    mov dl, [esp + 0xe0]
    and dl, 0x8
    and edx, strict dword 0xff
    jnz short rotated_sprite_branch_57c88
    mov ebx, [esp + 0x2c]
    movsx eax, word [eax + startumost]
    cmp eax, ebx
    jng short rotated_sprite_branch_57c6b
    mov [esp + 0x2c], eax
    lea eax, [ecx + ebp]
    mov esi, [esp + 0xb4]
    movsx eax, word [nosplit eax*2 + startdmost]
    cmp eax, esi
    jnl short rotated_sprite_branch_57c88
    mov [esp + 0xb4], eax
    mov eax, [esp + 0xb4]
    mov edx, [esp + 0x2c]
    cmp eax, edx
    jng near rotated_sprite_branch_57d1f
    mov ebx, [esp + 0xb0]
    mov eax, edx
    mov esi, [esp + 0xac]
    sub eax, ebx
    imul eax, esi
    mov edx, [esp + 0x28]
    add edx, eax
    mov eax, [esp + 0x2c]
    mov [esp + 0xb0], eax
    mov eax, [esp + 0xb8]
    mov ebx, [esp + 0xa8]
    sar eax, byte 0x10
    imul eax, ebx
    mov [esp + 0x28], edx
    mov edx, [esp + 0xa4]
    add edx, eax
    mov bl, [esp + 0xc0]
    mov [nosplit ecx*4 + engine_199040], edx
    mov edx, [esp + 0x28]
    mov al, [ecx + pow2char]
    mov [nosplit ecx*4 + engine_199030], edx
    mov edx, [esp + 0x2c]
    not al
    mov [esp + ecx*4 + 0x10], edx
    mov edx, [esp + 0xb4]
    and bl, al
    dec edx
    mov [esp + 0xc0], bl
    mov [esp + ecx*4], edx
    inc ecx
    cmp ecx, edi
    jl near rotated_sprite_branch_57c14
    mov eax, [draw_page_address]
    add eax, ebp
    mov esi, [esp + 0x1c]
    mov [esp + 0x94], eax
    mov eax, [esp + 0x18]
    cmp eax, esi
    jng short rotated_sprite_branch_57d46
    mov edx, eax
    jmp short rotated_sprite_branch_57d48
    mov edx, esi
    mov eax, [esp + 0x10]
    mov edi, [esp + 0x14]
    cmp eax, edi
    jg short rotated_sprite_branch_57d56
    mov eax, edi
    cmp eax, edx
    jng short rotated_sprite_branch_57d6a
    mov eax, [esp + 0x10]
    mov ebx, [esp + 0x14]
    cmp eax, ebx
    jg short rotated_sprite_branch_57d78
    mov eax, ebx
    jmp short rotated_sprite_branch_57d78
    mov eax, [esp + 0x18]
    mov edx, [esp + 0x1c]
    cmp eax, edx
    jg short rotated_sprite_branch_57d78
    mov eax, edx
    mov ecx, [esp + 0xc]
    mov [esp + 0x8c], eax
    mov eax, [esp + 0x8]
    cmp eax, ecx
    jnl short rotated_sprite_branch_57d8f
    mov edx, eax
    jmp short rotated_sprite_branch_57d91
    mov edx, ecx
    mov eax, [esp]
    mov esi, [esp + 0x4]
    cmp eax, esi
    jl short rotated_sprite_branch_57d9e
    mov eax, esi
    cmp eax, edx
    jnl short rotated_sprite_branch_57db5
    mov eax, [esp]
    mov edx, [esp + 0x4]
    cmp eax, edx
    jnl short rotated_sprite_branch_57db1
    mov ecx, eax
    jmp short rotated_sprite_branch_57dc3
    mov ecx, edx
    jmp short rotated_sprite_branch_57dc3
    mov eax, [esp + 0x8]
    mov edi, [esp + 0xc]
    cmp eax, edi
    jl short rotated_sprite_branch_57dad
    mov ecx, edi
    mov al, [esp + 0xe0]
    mov ebx, [esp + 0x8c]
    mov esi, [esp + 0x10]
    mov [esp + 0x88], ecx
    xor edx, edx
    and al, 0x40
    sub ebx, esi
    mov dl, al
    mov eax, esi
    dec ebx
    shl eax, byte 0x2
    test edx, edx
    jz near rotated_sprite_branch_58197
    cmp byte [esp + 0xc0], 0x0
    jnz short rotated_sprite_branch_57e0b
    mov edx, [esp + 0x8c]
    cmp ecx, edx
    jg near rotated_sprite_branch_57f32
    mov al, [esp + 0xc0]
    and al, 0x1
    and eax, strict dword 0xff
    jnz short rotated_sprite_branch_57e50
    mov eax, [esp + 0x10]
    mov edx, [esp + 0x94]
    mov ecx, [esp]
    mov esi, [engine_199040]
    mov ebx, [engine_199010]
    mov edi, [nosplit eax*4 + ylookup]
    sub ecx, eax
    mov eax, [engine_199020]
    add edi, edx
    mov edx, [engine_199030]
    call prevlineasm1
    mov al, [esp + 0xc0]
    and al, 0x2
    and eax, strict dword 0xff
    jnz short rotated_sprite_branch_57e97
    mov eax, [esp + 0x14]
    mov ecx, [esp + 0x94]
    mov esi, [engine_199044]
    mov edx, [engine_199034]
    mov edi, [nosplit eax*4 + ylookup]
    mov ebx, [engine_199014]
    add edi, ecx
    mov ecx, [esp + 0x4]
    inc edi
    sub ecx, eax
    mov eax, [engine_199024]
    call prevlineasm1
    mov al, [esp + 0xc0]
    and al, 0x4
    and eax, strict dword 0xff
    jnz short rotated_sprite_branch_57ee0
    mov eax, [esp + 0x18]
    mov edx, [esp + 0x94]
    mov ecx, [esp + 0x8]
    mov esi, [engine_199048]
    mov ebx, [engine_199018]
    mov edi, [nosplit eax*4 + ylookup]
    sub ecx, eax
    mov eax, [engine_199028]
    add edi, edx
    mov edx, [engine_199038]
    add edi, 0x2
    call prevlineasm1
    mov al, [esp + 0xc0]
    and al, 0x8
    and eax, strict dword 0xff
    jnz near rotated_sprite_branch_58538
    mov eax, [esp + 0x1c]
    mov ecx, [esp + 0x94]
    mov esi, [engine_19904c]
    mov edx, [engine_19903c]
    mov edi, [nosplit eax*4 + ylookup]
    mov ebx, [engine_19901c]
    add edi, ecx
    mov ecx, [esp + 0xc]
    add edi, 0x3
    sub ecx, eax
    mov eax, [engine_19902c]
    call prevlineasm1
    jmp near rotated_sprite_branch_58538
    cmp edx, esi
    jng short rotated_sprite_branch_57f72
    mov esi, [esp + 0x94]
    mov edx, [engine_199030]
    mov ecx, [engine_199020]
    mov edi, [eax + ylookup]
    mov eax, [engine_199010]
    mov [esp + 0x30], ecx
    add edi, esi
    mov esi, [engine_199040]
    mov ecx, ebx
    mov ebx, eax
    mov eax, [esp + 0x30]
    call prevlineasm1
    mov [engine_199030], eax
    mov eax, [esp + 0x8c]
    mov edi, [esp + 0x14]
    cmp eax, edi
    jng short rotated_sprite_branch_57fc1
    mov eax, [esp + 0x94]
    mov ecx, [esp + 0x8c]
    mov ebx, [esp + 0x14]
    mov esi, [engine_199044]
    mov edi, [nosplit edi*4 + ylookup]
    mov edx, [engine_199034]
    add edi, eax
    sub ecx, ebx
    mov ebx, [engine_199014]
    mov eax, [engine_199024]
    inc edi
    dec ecx
    call prevlineasm1
    mov [engine_199034], eax
    mov eax, [esp + 0x8c]
    mov ecx, [esp + 0x18]
    cmp eax, ecx
    jng short rotated_sprite_branch_58010
    mov esi, [esp + 0x94]
    mov edx, [engine_199038]
    mov ebx, [engine_199018]
    mov eax, ecx
    mov edi, [nosplit ecx*4 + ylookup]
    mov ecx, [esp + 0x8c]
    add edi, esi
    mov esi, [engine_199048]
    add edi, 0x2
    sub ecx, eax
    mov eax, [engine_199028]
    dec ecx
    call prevlineasm1
    mov [engine_199038], eax
    mov eax, [esp + 0x8c]
    mov edx, [esp + 0x1c]
    cmp eax, edx
    jng short rotated_sprite_branch_5805f
    mov ebx, [esp + 0x94]
    mov ecx, [esp + 0x8c]
    mov esi, [engine_19904c]
    mov eax, edx
    mov edi, [nosplit edx*4 + ylookup]
    mov edx, [engine_19903c]
    add edi, ebx
    sub ecx, eax
    mov ebx, [engine_19901c]
    mov eax, [engine_19902c]
    add edi, 0x3
    dec ecx
    call prevlineasm1
    mov [engine_19903c], eax
    mov eax, [esp + 0x88]
    mov edx, [esp + 0x8c]
    cmp eax, edx
    jl short rotated_sprite_branch_5808b
    mov ebx, [esp + 0x94]
    mov ecx, eax
    mov edi, [nosplit edx*4 + ylookup]
    sub ecx, edx
    add edi, ebx
    inc ecx
    call vlineasm4
    mov eax, [esp + 0x88]
    mov edx, [esp + 0x94]
    add edx, [nosplit eax*4 + ylookup_second_row]
    mov eax, [esp]
    mov [esp + 0x74], edx
    cmp eax, [esp + 0x88]
    jng short rotated_sprite_branch_580dc
    mov ebx, [esp + 0x88]
    mov edi, [esp + 0x74]
    mov esi, [engine_199040]
    mov edx, [engine_199030]
    mov ecx, eax
    mov eax, [engine_199020]
    sub ecx, ebx
    mov ebx, [engine_199010]
    dec ecx
    call prevlineasm1
    mov eax, [esp + 0x4]
    cmp eax, [esp + 0x88]
    jng short rotated_sprite_branch_58116
    mov edi, [esp + 0x74]
    mov esi, [engine_199044]
    mov edx, [engine_199034]
    mov ebx, [engine_199014]
    mov ecx, eax
    mov eax, [esp + 0x88]
    inc edi
    sub ecx, eax
    mov eax, [engine_199024]
    dec ecx
    call prevlineasm1
    mov eax, [esp + 0x8]
    cmp eax, [esp + 0x88]
    jng short rotated_sprite_branch_58152
    mov edi, [esp + 0x74]
    mov ebx, [esp + 0x88]
    mov esi, [engine_199048]
    mov edx, [engine_199038]
    mov ecx, eax
    mov eax, [engine_199028]
    add edi, 0x2
    sub ecx, ebx
    mov ebx, [engine_199018]
    dec ecx
    call prevlineasm1
    mov eax, [esp + 0xc]
    cmp eax, [esp + 0x88]
    jng near rotated_sprite_branch_58533
    mov edi, [esp + 0x74]
    mov esi, [engine_19904c]
    mov edx, [engine_19903c]
    mov ebx, [engine_19901c]
    mov ecx, eax
    mov eax, [esp + 0x88]
    add edi, 0x3
    sub ecx, eax
    mov eax, [engine_19902c]
    dec ecx
    call prevlineasm1
    jmp near rotated_sprite_branch_58533
    cmp byte [esp + 0xc0], 0x0
    jnz short rotated_sprite_branch_581b0
    mov edi, [esp + 0x8c]
    cmp ecx, edi
    jg near rotated_sprite_branch_582d7
    mov al, [esp + 0xc0]
    and al, 0x1
    and eax, strict dword 0xff
    jnz short rotated_sprite_branch_581f5
    mov eax, [esp + 0x10]
    mov edx, [esp + 0x94]
    mov ecx, [esp]
    mov esi, [engine_199040]
    mov ebx, [engine_199010]
    mov edi, [nosplit eax*4 + ylookup]
    sub ecx, eax
    mov eax, [engine_199020]
    add edi, edx
    mov edx, [engine_199030]
    call mvlineasm1
    mov al, [esp + 0xc0]
    and al, 0x2
    and eax, strict dword 0xff
    jnz short rotated_sprite_branch_5823c
    mov eax, [esp + 0x14]
    mov ecx, [esp + 0x94]
    mov esi, [engine_199044]
    mov edx, [engine_199034]
    mov edi, [nosplit eax*4 + ylookup]
    mov ebx, [engine_199014]
    add edi, ecx
    mov ecx, [esp + 0x4]
    inc edi
    sub ecx, eax
    mov eax, [engine_199024]
    call mvlineasm1
    mov al, [esp + 0xc0]
    and al, 0x4
    and eax, strict dword 0xff
    jnz short rotated_sprite_branch_58285
    mov eax, [esp + 0x18]
    mov edx, [esp + 0x94]
    mov ecx, [esp + 0x8]
    mov esi, [engine_199048]
    mov ebx, [engine_199018]
    mov edi, [nosplit eax*4 + ylookup]
    sub ecx, eax
    mov eax, [engine_199028]
    add edi, edx
    mov edx, [engine_199038]
    add edi, 0x2
    call mvlineasm1
    mov al, [esp + 0xc0]
    and al, 0x8
    and eax, strict dword 0xff
    jnz near rotated_sprite_branch_58538
    mov eax, [esp + 0x1c]
    mov ecx, [esp + 0x94]
    mov esi, [engine_19904c]
    mov edx, [engine_19903c]
    mov edi, [nosplit eax*4 + ylookup]
    mov ebx, [engine_19901c]
    add edi, ecx
    mov ecx, [esp + 0xc]
    add edi, 0x3
    sub ecx, eax
    mov eax, [engine_19902c]
    call mvlineasm1
    jmp near rotated_sprite_branch_58538
    cmp edi, esi
    jng short rotated_sprite_branch_58317
    mov esi, [esp + 0x94]
    mov edx, [engine_199030]
    mov ecx, [engine_199020]
    mov edi, [eax + ylookup]
    mov eax, [engine_199010]
    mov [esp + 0x30], ecx
    add edi, esi
    mov esi, [engine_199040]
    mov ecx, ebx
    mov ebx, eax
    mov eax, [esp + 0x30]
    call mvlineasm1
    mov [engine_199030], eax
    mov eax, [esp + 0x8c]
    mov edi, [esp + 0x14]
    cmp eax, edi
    jng short rotated_sprite_branch_58366
    mov eax, [esp + 0x94]
    mov ecx, [esp + 0x8c]
    mov ebx, [esp + 0x14]
    mov esi, [engine_199044]
    mov edi, [nosplit edi*4 + ylookup]
    mov edx, [engine_199034]
    add edi, eax
    sub ecx, ebx
    mov ebx, [engine_199014]
    mov eax, [engine_199024]
    inc edi
    dec ecx
    call mvlineasm1
    mov [engine_199034], eax
    mov eax, [esp + 0x8c]
    mov ecx, [esp + 0x18]
    cmp eax, ecx
    jng short rotated_sprite_branch_583b5
    mov esi, [esp + 0x94]
    mov edx, [engine_199038]
    mov ebx, [engine_199018]
    mov eax, ecx
    mov edi, [nosplit ecx*4 + ylookup]
    mov ecx, [esp + 0x8c]
    add edi, esi
    mov esi, [engine_199048]
    add edi, 0x2
    sub ecx, eax
    mov eax, [engine_199028]
    dec ecx
    call mvlineasm1
    mov [engine_199038], eax
    mov eax, [esp + 0x8c]
    mov edx, [esp + 0x1c]
    cmp eax, edx
    jng short rotated_sprite_branch_58404
    mov ebx, [esp + 0x94]
    mov ecx, [esp + 0x8c]
    mov esi, [engine_19904c]
    mov eax, edx
    mov edi, [nosplit edx*4 + ylookup]
    mov edx, [engine_19903c]
    add edi, ebx
    sub ecx, eax
    mov ebx, [engine_19901c]
    mov eax, [engine_19902c]
    add edi, 0x3
    dec ecx
    call mvlineasm1
    mov [engine_19903c], eax
    mov eax, [esp + 0x88]
    mov edx, [esp + 0x8c]
    cmp eax, edx
    jl short rotated_sprite_branch_58430
    mov ebx, [esp + 0x94]
    mov ecx, eax
    mov edi, [nosplit edx*4 + ylookup]
    sub ecx, edx
    add edi, ebx
    inc ecx
    call mvlineasm4
    mov eax, [esp + 0x88]
    mov edx, [esp + 0x94]
    add edx, [nosplit eax*4 + ylookup_second_row]
    mov eax, [esp]
    mov [esp + 0x74], edx
    cmp eax, [esp + 0x88]
    jng short rotated_sprite_branch_58481
    mov ebx, [esp + 0x88]
    mov edi, [esp + 0x74]
    mov esi, [engine_199040]
    mov edx, [engine_199030]
    mov ecx, eax
    mov eax, [engine_199020]
    sub ecx, ebx
    mov ebx, [engine_199010]
    dec ecx
    call mvlineasm1
    mov eax, [esp + 0x4]
    cmp eax, [esp + 0x88]
    jng short rotated_sprite_branch_584bb
    mov edi, [esp + 0x74]
    mov esi, [engine_199044]
    mov edx, [engine_199034]
    mov ebx, [engine_199014]
    mov ecx, eax
    mov eax, [esp + 0x88]
    inc edi
    sub ecx, eax
    mov eax, [engine_199024]
    dec ecx
    call mvlineasm1
    mov eax, [esp + 0x8]
    cmp eax, [esp + 0x88]
    jng short rotated_sprite_branch_584f7
    mov edi, [esp + 0x74]
    mov ebx, [esp + 0x88]
    mov esi, [engine_199048]
    mov edx, [engine_199038]
    mov ecx, eax
    mov eax, [engine_199028]
    add edi, 0x2
    sub ecx, ebx
    mov ebx, [engine_199018]
    dec ecx
    call mvlineasm1
    mov eax, [esp + 0xc]
    cmp eax, [esp + 0x88]
    jng short rotated_sprite_branch_58533
    mov edi, [esp + 0x74]
    mov esi, [engine_19904c]
    mov edx, [engine_19903c]
    mov ebx, [engine_19901c]
    mov ecx, eax
    mov eax, [esp + 0x88]
    add edi, 0x3
    sub ecx, eax
    mov eax, [engine_19902c]
    dec ecx
    call mvlineasm1
    call faketimerhandler
    add ebp, 0x4
    mov ecx, [esp + 0x24]
    cmp ebp, ecx
    jl near rotated_sprite_branch_57bf5
    jmp near rotated_sprite_branch_590f2
    mov al, [esp + 0xe0]
    and al, 0x40
    mov ecx, [esp + 0x78]
    mov esi, [esp + 0xa8]
    sar ecx, byte 0x10
    imul ecx, esi
    mov edx, [esp + 0x20]
    mov ebx, [esp + 0x20]
    mov ebp, [esp + 0x78]
    and eax, strict dword 0xff
    sar edx, byte 0x10
    shl ebx, byte 0x10
    shl ebp, byte 0x10
    add ecx, edx
    test eax, eax
    jz short rotated_sprite_branch_585c2
    test word [esp + 0x78], 0xffff
    jnz short rotated_sprite_branch_585ac
    mov edx, [esp + 0x5c]
    xor edi, edi
    xor esi, esi
    xor eax, eax
    mov ebp, 0x1
    call setup_sprite_horizontal_reverse
    mov [esp + 0x9c], ebp
    jmp short rotated_sprite_branch_585cf
    mov edx, [esp + 0x5c]
    xor edi, edi
    mov eax, ebp
    mov [esp + 0x9c], edi
    call setup_sprite_horizontal_unrolled
    jmp short rotated_sprite_branch_585cf
    mov edx, [esp + 0x5c]
    mov eax, ebp
    xor edi, edi
    call setup_sprite_horizontal_masked
    mov edx, [esp + 0x70]
    add edx, edx
    movsx eax, word [edx + upper_clip_edge]
    mov [esp + 0x2c], eax
    mov al, [esp + 0xe0]
    and al, 0x8
    and eax, strict dword 0xff
    jnz short rotated_sprite_branch_58601
    movsx eax, word [edx + startumost]
    cmp eax, [esp + 0x2c]
    jng short rotated_sprite_branch_58601
    mov [esp + 0x2c], eax
    mov eax, [esp + 0x2c]
    mov ebp, [esp + 0x70]
    mov [esp + 0xb4], eax
    jmp near rotated_sprite_branch_58c72
    lea eax, [ebp + ebp + 0x0]
    movsx edx, word [eax + upper_clip_edge]
    dec edx
    mov [esp + 0x98], edx
    movsx edx, word [eax + lower_plane_edge]
    mov [esp + 0x90], edx
    mov dl, [esp + 0xe0]
    and dl, 0x8
    and edx, strict dword 0xff
    jnz short rotated_sprite_branch_5867c
    movsx eax, word [eax + startumost]
    mov ecx, [esp + 0x98]
    dec eax
    cmp eax, ecx
    jng short rotated_sprite_branch_58662
    mov [esp + 0x98], eax
    mov esi, [esp + 0x90]
    movsx eax, word [nosplit ebp*2 + startdmost]
    cmp eax, esi
    jnl short rotated_sprite_branch_5867c
    mov [esp + 0x90], eax
    mov eax, [esp + 0x90]
    mov edi, [esp + 0x98]
    dec eax
    cmp eax, edi
    jng near rotated_sprite_branch_58b01
    cmp edi, [esp + 0xb4]
    jl near rotated_sprite_branch_5892f
    mov eax, [esp + 0xb4]
    mov edx, [esp + 0x2c]
    dec eax
    cmp eax, edx
    jng near rotated_sprite_branch_587dd
    lea ebx, [edx + 0x1]
    mov [esp + 0x2c], ebx
    test byte [esp + 0x2c], 0x1f
    jnz short rotated_sprite_branch_586c7
    call faketimerhandler
    mov eax, [esp + 0x2c]
    mov ecx, [esp + 0xb0]
    mov edx, [esp + 0xa0]
    sub eax, ecx
    imul edx, eax
    imul eax, [esp + 0xac]
    mov esi, [esp + 0xb8]
    add esi, edx
    mov ebx, esi
    sar ebx, byte 0x10
    imul ebx, [esp + 0xa8]
    mov edx, [esp + 0x28]
    xor ecx, ecx
    add edx, eax
    mov eax, [esp + 0x2c]
    mov [esp + 0xb8], esi
    mov [esp + 0xb0], eax
    mov al, [esp + 0xe0]
    mov [esp + 0x28], edx
    and al, 0x40
    mov esi, edx
    mov cl, al
    mov eax, edx
    shl esi, byte 0x10
    sar eax, byte 0x10
    mov edx, [esp + 0xb8]
    mov [esp + 0x80], eax
    shl edx, byte 0x10
    mov edi, [esp + 0x80]
    mov eax, [esp + 0x2c]
    add ebx, edi
    mov edi, [esp + 0xa4]
    shl eax, byte 0x2
    add ebx, edi
    test ecx, ecx
    jz short rotated_sprite_branch_587b7
    cmp dword [esp + 0x9c], 0x0
    jz short rotated_sprite_branch_58791
    mov edx, [draw_page_address]
    mov edi, [eax + ylookup]
    mov ecx, [eax + lastx]
    add edi, ebp
    mov eax, ebp
    add edi, edx
    sub eax, ecx
    mov edx, ebp
    xor ecx, ecx
    xor edx, ebp
    call draw_sprite_horizontal_reverse
    jmp near rotated_sprite_branch_586a0
    mov edi, [eax + ylookup]
    mov ecx, [draw_page_address]
    add edi, ebp
    add edi, ecx
    mov ecx, ebp
    sub ecx, [eax + lastx]
    mov eax, ecx
    xor ecx, ecx
    call draw_sprite_horizontal_unrolled
    jmp near rotated_sprite_branch_586a0
    mov edi, [eax + ylookup]
    mov ecx, [draw_page_address]
    add edi, ebp
    add edi, ecx
    mov ecx, ebp
    sub ecx, [eax + lastx]
    mov eax, ecx
    xor ecx, ecx
    call draw_sprite_horizontal_masked
    jmp near rotated_sprite_branch_586a0
    mov eax, [esp + 0x98]
    mov [esp + 0x2c], eax
    mov eax, [esp + 0xb4]
    cmp eax, [esp + 0x90]
    jng near rotated_sprite_branch_58a94
    lea edi, [eax-0x1]
    mov [esp + 0xb4], edi
    test byte [esp + 0xb4], 0x1f
    jnz short rotated_sprite_branch_58815
    call faketimerhandler
    mov eax, [esp + 0xb4]
    sub eax, [esp + 0xb0]
    mov edx, [esp + 0xa0]
    imul edx, eax
    imul eax, [esp + 0xac]
    mov esi, [esp + 0x28]
    mov ebx, [esp + 0xb8]
    add esi, eax
    mov eax, [esp + 0xb4]
    add ebx, edx
    mov [esp + 0xb0], eax
    mov al, [esp + 0xe0]
    xor ecx, ecx
    and al, 0x40
    mov [esp + 0xb8], ebx
    mov cl, al
    mov eax, [esp + 0xb8]
    sar eax, byte 0x10
    mov [esp + 0x7c], eax
    mov edi, [esp + 0x7c]
    imul edi, [esp + 0xa8]
    mov edx, [esp + 0xb8]
    shl edx, byte 0x10
    mov ebx, esi
    mov [esp + 0x28], esi
    sar ebx, byte 0x10
    shl esi, byte 0x10
    mov eax, [esp + 0xb4]
    add ebx, edi
    mov edi, [esp + 0xa4]
    shl eax, byte 0x2
    add ebx, edi
    test ecx, ecx
    jz near rotated_sprite_branch_58a6e
    cmp dword [esp + 0x9c], 0x0
    jz near rotated_sprite_branch_58a48
    mov edx, [draw_page_address]
    mov edi, [eax + ylookup]
    mov ecx, [eax + lastx]
    add edi, ebp
    mov eax, ebp
    add edi, edx
    sub eax, ecx
    mov edx, ebp
    xor ecx, ecx
    xor edx, ebp
    call draw_sprite_horizontal_reverse
    jmp near rotated_sprite_branch_587e8
    mov edi, [eax + ylookup]
    mov ecx, [draw_page_address]
    add edi, ebp
    add edi, ecx
    mov ecx, ebp
    sub ecx, [eax + lastx]
    mov eax, ecx
    xor ecx, ecx
    call draw_sprite_horizontal_unrolled
    jmp short rotated_sprite_branch_5892f
    mov edi, [eax + ylookup]
    mov ecx, [draw_page_address]
    add edi, ebp
    add edi, ecx
    mov ecx, ebp
    sub ecx, [eax + lastx]
    mov eax, ecx
    xor ecx, ecx
    call draw_sprite_horizontal_masked
    mov eax, [esp + 0x2c]
    cmp eax, [esp + 0x98]
    jnl near rotated_sprite_branch_58a25
    lea ebx, [eax + 0x1]
    mov [esp + 0x2c], ebx
    test byte [esp + 0x2c], 0x1f
    jnz short rotated_sprite_branch_58953
    call faketimerhandler
    mov eax, [esp + 0x2c]
    mov ecx, [esp + 0xb0]
    mov edx, [esp + 0xa0]
    sub eax, ecx
    imul edx, eax
    imul eax, [esp + 0xac]
    mov esi, [esp + 0xb8]
    add esi, edx
    mov ebx, esi
    sar ebx, byte 0x10
    imul ebx, [esp + 0xa8]
    mov edx, [esp + 0x28]
    xor ecx, ecx
    add edx, eax
    mov eax, [esp + 0x2c]
    mov [esp + 0xb8], esi
    mov [esp + 0xb0], eax
    mov al, [esp + 0xe0]
    mov [esp + 0x28], edx
    and al, 0x40
    mov esi, edx
    mov cl, al
    mov eax, edx
    shl esi, byte 0x10
    sar eax, byte 0x10
    mov edx, [esp + 0xb8]
    mov [esp + 0x84], eax
    shl edx, byte 0x10
    mov edi, [esp + 0x84]
    mov eax, [esp + 0x2c]
    add ebx, edi
    mov edi, [esp + 0xa4]
    shl eax, byte 0x2
    add ebx, edi
    test ecx, ecx
    jz near rotated_sprite_branch_5890e
    cmp dword [esp + 0x9c], 0x0
    jz near rotated_sprite_branch_588eb
    mov edx, [draw_page_address]
    mov edi, [eax + ylookup]
    mov ecx, [eax + lastx]
    add edi, ebp
    mov eax, ebp
    add edi, edx
    sub eax, ecx
    mov edx, ebp
    xor ecx, ecx
    xor edx, ebp
    call draw_sprite_horizontal_reverse
    jmp near rotated_sprite_branch_5892f
    mov esi, [esp + 0x98]
    mov eax, [esp + 0x2c]
    cmp eax, esi
    jng near rotated_sprite_branch_587e8
    lea edi, [eax-0x1]
    mov [nosplit eax*4 + lastx], ebp
    mov [esp + 0x2c], edi
    jmp short rotated_sprite_branch_58a2c
    mov edi, [eax + ylookup]
    mov ecx, [draw_page_address]
    add edi, ebp
    add edi, ecx
    mov ecx, ebp
    sub ecx, [eax + lastx]
    mov eax, ecx
    xor ecx, ecx
    call draw_sprite_horizontal_unrolled
    jmp near rotated_sprite_branch_587e8
    mov edi, [eax + ylookup]
    mov ecx, [draw_page_address]
    add edi, ebp
    add edi, ecx
    mov ecx, ebp
    sub ecx, [eax + lastx]
    mov eax, ecx
    xor ecx, ecx
    call draw_sprite_horizontal_masked
    jmp near rotated_sprite_branch_587e8
    mov esi, [esp + 0x90]
    mov eax, [esp + 0xb4]
    cmp eax, esi
    jnl near rotated_sprite_branch_58c4f
    lea edi, [eax + 0x1]
    mov [nosplit eax*4 + lastx], ebp
    mov [esp + 0xb4], edi
    jmp short rotated_sprite_branch_58a9b
    mov edi, [eax + ylookup]
    mov ecx, [draw_page_address]
    add edi, ebp
    add edi, ecx
    mov ecx, ebp
    sub ecx, [eax + lastx]
    mov eax, ecx
    xor ecx, ecx
    call draw_sprite_horizontal_unrolled
    jmp short rotated_sprite_branch_58b01
    mov edi, [eax + ylookup]
    mov ecx, [draw_page_address]
    add edi, ebp
    add edi, ecx
    mov ecx, ebp
    sub ecx, [eax + lastx]
    mov eax, ecx
    xor ecx, ecx
    call draw_sprite_horizontal_masked
    mov eax, [esp + 0xb4]
    mov ebx, [esp + 0x2c]
    dec eax
    cmp eax, ebx
    jng near rotated_sprite_branch_58be5
    lea eax, [ebx + 0x1]
    mov [esp + 0x2c], eax
    test byte [esp + 0x2c], 0x1f
    jnz short rotated_sprite_branch_58b28
    call faketimerhandler
    mov eax, [esp + 0x2c]
    sub eax, [esp + 0xb0]
    mov edx, [esp + 0xa0]
    imul edx, eax
    imul eax, [esp + 0xac]
    mov ebx, [esp + 0xb8]
    add ebx, edx
    mov [esp + 0xb8], ebx
    sar ebx, byte 0x10
    imul ebx, [esp + 0xa8]
    mov edx, [esp + 0xb8]
    mov esi, [esp + 0x28]
    shl edx, byte 0x10
    add esi, eax
    mov eax, [esp + 0x2c]
    mov [esp + 0x28], esi
    mov ecx, esi
    mov [esp + 0xb0], eax
    sar ecx, byte 0x10
    shl esi, byte 0x10
    mov al, [esp + 0xe0]
    add ebx, ecx
    and al, 0x40
    mov ecx, [esp + 0xa4]
    movzx edi, al
    mov eax, [esp + 0x2c]
    add ebx, ecx
    shl eax, byte 0x2
    test edi, edi
    jz near rotated_sprite_branch_58ae0
    cmp dword [esp + 0x9c], 0x0
    jz near rotated_sprite_branch_58abd
    mov edx, [draw_page_address]
    mov edi, [eax + ylookup]
    mov ecx, [eax + lastx]
    add edi, ebp
    mov eax, ebp
    add edi, edx
    sub eax, ecx
    mov edx, ebp
    xor ecx, ecx
    xor edx, ebp
    call draw_sprite_horizontal_reverse
    jmp near rotated_sprite_branch_58b01
    mov eax, [esp + 0x24]
    dec eax
    cmp ebp, eax
    jnz short rotated_sprite_branch_58c10
    mov eax, [esp + 0x78]
    mov esi, [esp + 0xb8]
    mov edi, [esp + 0x28]
    add esi, eax
    add edi, [esp + 0x20]
    mov [esp + 0xb8], esi
    mov [esp + 0x28], edi
    jmp short rotated_sprite_branch_58c7c
    lea eax, [ebp + ebp + 0x0]
    movsx edx, word [eax + frame_state_1a3e62]
    mov [esp + 0x2c], edx
    mov dl, [esp + 0xe0]
    and dl, 0x8
    and edx, strict dword 0xff
    jnz short rotated_sprite_branch_58c44
    mov ecx, [esp + 0x2c]
    movsx eax, word [eax + engine_1f13a2]
    cmp eax, ecx
    jng short rotated_sprite_branch_58c44
    mov [esp + 0x2c], eax
    mov eax, [esp + 0x2c]
    mov [esp + 0xb4], eax
    mov eax, [esp + 0x78]
    mov edx, [esp + 0xb8]
    mov ebx, [esp + 0x28]
    add edx, eax
    mov eax, [esp + 0x20]
    inc ebp
    add ebx, eax
    mov [esp + 0xb8], edx
    mov [esp + 0x28], ebx
    cmp ebp, [esp + 0x24]
    jl near rotated_sprite_branch_58615
    mov eax, [esp + 0xb4]
    mov esi, [esp + 0x2c]
    dec eax
    cmp eax, esi
    jng near rotated_sprite_branch_590f2
    lea edi, [esi + 0x1]
    mov [esp + 0x2c], edi
    test byte [esp + 0x2c], 0x1f
    jnz short rotated_sprite_branch_58ca3
    call faketimerhandler
    mov eax, [esp + 0x2c]
    mov ebp, [esp + 0xb0]
    mov edx, [esp + 0xa0]
    sub eax, ebp
    imul edx, eax
    imul eax, [esp + 0xac]
    mov ebx, [esp + 0xb8]
    add ebx, edx
    mov ebp, [esp + 0xa8]
    mov [esp + 0xb8], ebx
    sar ebx, byte 0x10
    imul ebx, ebp
    mov edx, [esp + 0xb8]
    mov esi, [esp + 0x28]
    shl edx, byte 0x10
    add esi, eax
    xor ecx, ecx
    mov eax, [esp + 0x2c]
    mov [esp + 0x28], esi
    mov edi, esi
    mov [esp + 0xb0], eax
    sar edi, byte 0x10
    shl esi, byte 0x10
    mov al, [esp + 0xe0]
    add ebx, edi
    and al, 0x40
    mov edi, [esp + 0xa4]
    mov cl, al
    mov eax, [esp + 0x2c]
    add ebx, edi
    shl eax, byte 0x2
    test ecx, ecx
    jz short rotated_sprite_branch_58d8b
    cmp dword [esp + 0x9c], 0x0
    jz short rotated_sprite_branch_58d5f
    mov edx, [esp + 0x24]
    mov ecx, [draw_page_address]
    mov edi, [eax + ylookup]
    mov ebp, [eax + lastx]
    add edi, edx
    mov eax, edx
    add edi, ecx
    sub eax, ebp
    xor edx, edx
    xor ecx, ecx
    call draw_sprite_horizontal_reverse
    jmp near rotated_sprite_branch_58c7c
    mov ebp, [esp + 0x24]
    mov edi, [eax + ylookup]
    mov ecx, [draw_page_address]
    add edi, ebp
    add edi, ecx
    mov ecx, ebp
    mov ebp, [eax + lastx]
    mov eax, ecx
    sub eax, ebp
    xor ecx, ecx
    call draw_sprite_horizontal_unrolled
    jmp near rotated_sprite_branch_58c7c
    mov ebp, [esp + 0x24]
    mov edi, [eax + ylookup]
    mov ecx, [draw_page_address]
    add edi, ebp
    add edi, ecx
    mov ecx, ebp
    mov ebp, [eax + lastx]
    mov eax, ecx
    sub eax, ebp
    xor ecx, ecx
    call draw_sprite_horizontal_masked
    jmp near rotated_sprite_branch_58c7c
    mov al, [esp + 0xe0]
    xor edx, edx
    and al, 0x1
    mov dl, al
    mov eax, [esp + 0xa0]
    mov ebp, [esp + 0xa8]
    sar eax, byte 0x10
    imul eax, ebp
    mov ecx, [esp + 0xa0]
    shl ecx, byte 0x10
    test edx, edx
    jnz short rotated_sprite_branch_58e28
    mov dl, [esp + 0xe0]
    and dl, 0x40
    and edx, strict dword 0xff
    jz short rotated_sprite_branch_58e10
    mov esi, [esp + 0xac]
    mov edx, ebp
    mov ebx, eax
    xor edi, edi
    mov eax, [esp + 0x5c]
    call setupspritevline
    jmp short rotated_sprite_branch_58e5a
    mov esi, [esp + 0xac]
    mov edx, ebp
    mov ebx, eax
    xor edi, edi
    mov eax, [esp + 0x5c]
    call msetupspritevline
    jmp short rotated_sprite_branch_58e5a
    mov esi, [esp + 0xac]
    mov edx, ebp
    mov ebx, eax
    xor edi, edi
    mov eax, [esp + 0x5c]
    call tsetupspritevline
    mov al, [esp + 0xe0]
    and al, 0x20
    and eax, strict dword 0xff
    jz short rotated_sprite_branch_58e55
    call settransreverse
    jmp short rotated_sprite_branch_58e5a
    call settransnormal
    mov ebp, [esp + 0x70]
    jmp near rotated_sprite_branch_590e8
    mov eax, [esp + 0x78]
    mov ecx, [esp + 0xb8]
    mov esi, [esp + 0x28]
    add ecx, eax
    add esi, [esp + 0x20]
    lea eax, [ebp + ebp + 0x0]
    movsx edx, word [eax + upper_clip_edge]
    mov [esp + 0x2c], edx
    movsx edx, word [eax + lower_plane_edge]
    mov [esp + 0xb8], ecx
    mov [esp + 0xb4], edx
    mov dl, [esp + 0xe0]
    mov [esp + 0x28], esi
    and dl, 0x8
    and edx, strict dword 0xff
    jnz short rotated_sprite_branch_58edf
    mov edi, [esp + 0x2c]
    movsx eax, word [eax + startumost]
    cmp eax, edi
    jng short rotated_sprite_branch_58ec5
    mov [esp + 0x2c], eax
    mov edx, [esp + 0xb4]
    movsx eax, word [nosplit ebp*2 + startdmost]
    cmp eax, edx
    jnl short rotated_sprite_branch_58edf
    mov [esp + 0xb4], eax
    mov eax, [esp + 0xb4]
    mov ebx, [esp + 0x2c]
    cmp eax, ebx
    jng near rotated_sprite_branch_590e7
    mov ecx, [esp + 0xb0]
    mov eax, ebx
    sub eax, ecx
    test eax, eax
    jl short rotated_sprite_branch_58f0e
    jng near rotated_sprite_branch_58fb7
    cmp eax, 0x1
    jz short rotated_sprite_branch_58f44
    jmp short rotated_sprite_branch_58f75
    cmp eax, -1
    jnz short rotated_sprite_branch_58f75
    mov eax, [esp + 0xa0]
    mov edi, [esp + 0xb8]
    mov edx, [esp + 0x28]
    sub edi, eax
    mov eax, [esp + 0xac]
    mov [esp + 0xb0], ebx
    sub edx, eax
    mov [esp + 0xb8], edi
    mov [esp + 0x28], edx
    jmp short rotated_sprite_branch_58fb7
    mov eax, [esp + 0xa0]
    mov esi, [esp + 0xb8]
    mov edi, [esp + 0x28]
    add esi, eax
    mov eax, [esp + 0xac]
    mov [esp + 0xb0], ebx
    add edi, eax
    mov [esp + 0xb8], esi
    mov [esp + 0x28], edi
    jmp short rotated_sprite_branch_58fb7
    mov eax, [esp + 0x2c]
    sub eax, [esp + 0xb0]
    mov edx, [esp + 0xa0]
    imul edx, eax
    imul eax, [esp + 0xac]
    mov ebx, [esp + 0xb8]
    add ebx, edx
    mov esi, [esp + 0x28]
    mov [esp + 0xb8], ebx
    add esi, eax
    mov eax, [esp + 0x2c]
    mov [esp + 0x28], esi
    mov [esp + 0xb0], eax
    cmp byte [chainstat], 0x0
    jz short rotated_sprite_branch_59019
    mov ebx, ebp
    and ebx, 0x3
    mov eax, 0x100
    mov cl, bl
    shl eax, cl
    mov edx, 0x3c4
    add eax, 0x2
    out dx, ax
    mov al, [esp + 0xe0]
    and al, 0x1
    and eax, strict dword 0xff
    jz short rotated_sprite_branch_58ff7
    mov eax, ebx
    shl eax, byte 0x8
    mov edx, 0x3ce
    add eax, 0x4
    out dx, ax
    mov edx, ebp
    mov eax, [esp + 0x2c]
    sar edx, byte 0x2
    mov ebx, [nosplit eax*4 + ylookup]
    mov eax, [chainplace]
    add edx, ebx
    add eax, edx
    mov [esp + 0x94], eax
    jmp short rotated_sprite_branch_59035
    mov eax, [esp + 0x2c]
    mov eax, [nosplit eax*4 + ylookup]
    mov edx, [draw_page_address]
    add eax, ebp
    add edx, eax
    mov [esp + 0x94], edx
    mov al, [esp + 0xe0]
    and al, 0x1
    mov esi, [esp + 0xb8]
    mov edi, [esp + 0xa8]
    sar esi, byte 0x10
    imul esi, edi
    mov edx, [esp + 0xb4]
    mov ecx, [esp + 0x2c]
    mov ebx, [esp + 0x28]
    sub edx, ecx
    and eax, strict dword 0xff
    mov [esp + 0x6c], edx
    mov edx, [esp + 0x28]
    shl ebx, byte 0x10
    sar edx, byte 0x10
    mov ecx, [esp + 0x6c]
    mov [esp + 0x60], edx
    inc ecx
    mov edi, [esp + 0x60]
    mov edx, [esp + 0xb8]
    add esi, edi
    mov edi, [esp + 0xa4]
    shl edx, byte 0x10
    add esi, edi
    test eax, eax
    jnz short rotated_sprite_branch_590ca
    mov al, [esp + 0xe0]
    and al, 0x40
    and eax, strict dword 0xff
    jz short rotated_sprite_branch_590bc
    mov edi, [esp + 0x94]
    xor eax, eax
    call spritevline
    jmp short rotated_sprite_branch_590e2
    mov edi, [esp + 0x94]
    call mspritevline
    jmp short rotated_sprite_branch_590e2
    mov edi, [esp + 0x94]
    xor eax, eax
    call tspritevline
    mov eax, [esp + 0x6c]
    add [transarea], eax
    call faketimerhandler
    inc ebp
    cmp ebp, [esp + 0x24]
    jl near rotated_sprite_branch_58e63
    xor eax, eax
    mov al, [video_backend]
    cmp eax, 0x1
    jnz short rotated_sprite_branch_5912a
    mov al, [esp + 0xe0]
    and al, 0x80
    and eax, strict dword 0xff
    jz short rotated_sprite_branch_5912a
    cmp dword [skip_bank_switch], 0x0
    jnz short rotated_sprite_branch_5912a
    mov eax, [esp + 0x3c]
    mov [use_software_framebuffer], eax
    mov eax, [frame_state_286b50]
    call select_vesa_draw_page
    add esp, strict dword 0xc4
    jmp near restore_sprite_registers
