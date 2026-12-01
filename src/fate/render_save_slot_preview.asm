; Render save slot preview.
BITS 32

weapon_tile equ 0x2be4
listener_index equ 0x3cfa
board_state_209fc equ 0x209fc
board_state_2ca2c equ 0x2ca2c
board_state_2ca6c equ 0x2ca6c
board_state_2caac equ 0x2caac
board_state_2caec equ 0x2caec
board_state_2cb2c equ 0x2cb2c
draw_weapon_overlay equ 0x37f95
restore_saved_registers equ 0x39481
drawrooms equ 0x44796
drawmasks equ 0x4cc8a
board_state_5ac8c equ 0x5ac8c
board_state_5ac8d equ 0x5ac8d
board_state_5ac8e equ 0x5ac8e
player_input_word equ 0x5ac8f
player_sector equ 0x5acfc
player_z equ 0x5ad1c
player_y equ 0x5ad5c
player_x equ 0x5ad9c
board_state_5ae1c equ 0x5ae1c
setviewtotile equ 0x5d2f4
setviewback equ 0x5d46d
board_state_62f2c equ 0x62f2c
player_horizon equ 0x62f8c
player_angle equ 0x6308c
view_state_770bc equ 0x770bc
weapon_x_offset equ 0x7dee8
weapon_y_offset equ 0x7deea
frame_state_173fc0 equ 0x173fc0
weapon_state_203c98 equ 0x203c98
frame_state_2040ad equ 0x2040ad
engine_27c3bc equ 0x27c3bc

section .text align=1 vstart=0x39a02
render_save_slot_preview:
.branch_39c00 equ 0x39c00
    push ebx
    push ecx
    push edx
    push esi
    push edi
    push ebp
    sub esp, 0x8
    mov esi, eax
    cmp dword [weapon_state_203c98], 0x0
    jz near .branch_39c3d

section .keep_39a65 align=1 vstart=0x39a65 follows=.text
    imul ebx
    shrd eax, edx, byte 0x10

section .keep_39a95 align=1 vstart=0x39a95 follows=.keep_39a65
    imul ebx
    shrd eax, edx, byte 0x10

section .keep_39ac1 align=1 vstart=0x39ac1 follows=.keep_39a95
    imul ebx
    shrd eax, edx, byte 0x10

section .keep_39aed align=1 vstart=0x39aed follows=.keep_39ac1
    imul ebx
    shrd eax, edx, byte 0x10

section .keep_39b1e align=1 vstart=0x39b1e follows=.keep_39aed
    imul ebx
    shrd eax, edx, byte 0x10

section .keep_39b52 align=1 vstart=0x39b52 follows=.keep_39b1e
    imul ebx
    shrd eax, edx, byte 0x10

section .keep_39b8b align=1 vstart=0x39b8b follows=.keep_39b52
    cmp word [weapon_tile], 0x0
    jz short .branch_39c00

section .keep_39c3d align=1 vstart=0x39c3d follows=.keep_39b8b
.branch_39c3d:
    add esp, 0x8
    jmp near restore_saved_registers
