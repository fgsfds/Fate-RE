; Draw menu entries.
BITS 32

frame_state_cef equ 0xcef
frame_state_cf3 equ 0xcf3
frame_state_12ddc equ 0x12ddc
frame_state_12de4 equ 0x12de4
frame_state_12df4 equ 0x12df4
frame_state_12e00 equ 0x12e00
frame_state_12e04 equ 0x12e04
frame_state_12e0c equ 0x12e0c
frame_state_1314e equ 0x1314e
small_text_return equ 0x386cd
draw_menu_text equ 0x386d3
rotatesprite equ 0x57181
strlen equ 0x60381
frame_state_173fe8 equ 0x173fe8
frame_state_174010 equ 0x174010
frame_state_174028 equ 0x174028
frame_state_1740d0 equ 0x1740d0
frame_state_1741e0 equ 0x1741e0
frame_state_17455c equ 0x17455c
frame_state_17456c equ 0x17456c
frame_state_174580 equ 0x174580
frame_state_1745b0 equ 0x1745b0
frame_state_1745bc equ 0x1745bc
frame_state_1745d0 equ 0x1745d0
frame_state_1745e8 equ 0x1745e8
frame_state_174608 equ 0x174608
frame_state_1f310c equ 0x1f310c
presentation_height equ 0x287e8c
presentation_width equ 0x287e90
draw_menu_entries.branch_38ae1 equ 0x38ae1
draw_menu_entries.branch_38ae8 equ 0x38ae8
draw_menu_entries.branch_38b4a equ 0x38b4a
draw_menu_entries.branch_38b59 equ 0x38b59
draw_menu_entries.branch_38b68 equ 0x38b68
draw_menu_entries.branch_38b77 equ 0x38b77
draw_menu_entries.branch_38b86 equ 0x38b86
draw_menu_entries.branch_38b9e equ 0x38b9e
draw_menu_entries.branch_38ba3 equ 0x38ba3

draw_menu_entries.branch_38aea equ 0x38aea
draw_menu_entries.branch_38b21 equ 0x38b21

draw_menu_entries.branch_38c42 equ 0x38c42
draw_menu_entries.branch_38c49 equ 0x38c49
draw_menu_entries.branch_38c74 equ 0x38c74
draw_menu_entries.branch_38c7e equ 0x38c7e
draw_menu_entries.branch_38c94 equ 0x38c94

draw_menu_entries.branch_38dae equ 0x38dae

draw_menu_entries.entry_case_38eac equ 0x38eac
draw_menu_entries.branch_38f6b equ 0x38f6b

draw_menu_entries.entry_case_38fb2 equ 0x38fb2

draw_menu_entries.branch_39093 equ 0x39093

draw_menu_entries.branch_38bd5 equ 0x38bd5
draw_menu_entries.branch_38bdd equ 0x38bdd
draw_menu_entries.branch_38c0a equ 0x38c0a
draw_menu_entries.branch_38c15 equ 0x38c15
draw_menu_entries.branch_38c19 equ 0x38c19

draw_menu_entries.branch_39038 equ 0x39038

draw_menu_entries.branch_38d4b equ 0x38d4b
draw_menu_entries.branch_38d76 equ 0x38d76
draw_menu_entries.entry_case_38d76 equ 0x38d76
draw_menu_entries.branch_38e8d equ 0x38e8d
draw_menu_entries.entry_case_38fec equ 0x38fec
draw_menu_entries.branch_390a0 equ 0x390a0
draw_menu_entries.branch_390a4 equ 0x390a4

section .keep_38ac0 align=1 vstart=0x38aa2
    db 0x8b, 0xc0 ; mov eax, eax using the original alignment encoding

menu_entry_dispatch:
    dd draw_menu_entries.entry_case_38d76 - 0x10000
    dd draw_menu_entries.entry_case_38fec - 0x10000
    dd draw_menu_entries.entry_case_38eac - 0x10000
    dd draw_menu_entries.entry_case_38e1d - 0x10000
    dd draw_menu_entries.entry_case_38e1d - 0x10000
    dd draw_menu_entries.entry_case_38e77 - 0x10000
    dd draw_menu_entries.entry_case_38fb2 - 0x10000

draw_menu_entries:

section .keep_38ac3 align=1 vstart=0x38ac3 follows=.keep_38ac0
    sub esp, 0x18

section .keep_38bdb align=1 vstart=0x38bdb follows=.keep_38ac3
    jmp short .branch_38c19

section .keep_38c21 align=1 vstart=0x38c21 follows=.keep_38bdb
    cmp eax, edi
    jg short .branch_38bdd

section .keep_38c30 align=1 vstart=0x38c30 follows=.keep_38c21
    jnz short .branch_38c36

section .keep_38c34 align=1 vstart=0x38c34 follows=.keep_38c30
    jmp short .branch_38c99
.branch_38c36:
    mov ebp, [esp + 0x30]

section .keep_38c40 align=1 vstart=0x38c40 follows=.keep_38c34
    jnz short .branch_38c49

section .keep_38c47 align=1 vstart=0x38c47 follows=.keep_38c40
    jmp short .branch_38c99

section .keep_38c4f align=1 vstart=0x38c4f follows=.keep_38c47
    jz short .branch_38c42

section .keep_38c60 align=1 vstart=0x38c60 follows=.keep_38c4f
    jnz short .branch_38c7e

section .keep_38c7c align=1 vstart=0x38c7c follows=.keep_38c60
    jmp short .branch_38c99

section .keep_38c92 align=1 vstart=0x38c92 follows=.keep_38c7c
    jmp short .branch_38c74

section .keep_38c99 align=1 vstart=0x38c99 follows=.keep_38c92
.branch_38c99:
    xor ecx, ecx
    mov [frame_state_12ddc], edi
    mov [esp + 0x1c], ecx
    jmp near .branch_390a4
.branch_38caa:
    mov ebx, 0x8

section .keep_38cb3 align=1 vstart=0x38cb3 follows=.keep_38c99
    mov [esp + 0x14], ebx
    cmp eax, edx
    jnz short .branch_38cc3

section .keep_38cc3 align=1 vstart=0x38cc3 follows=.keep_38cb3
.branch_38cc3:
    mov eax, [esp + 0x1c]
    mov ebp, [esp + 0x30]
    shl eax, byte 0x2
    add eax, ebp
    mov eax, [eax]
    cmp byte [eax], 0x0
    jz near .branch_390a0
    cmp word [eax + 0x13], 0x0
    jz short .branch_38ce6
    mov [eax + 0x11], di
.branch_38ce6:
    mov eax, [esp + 0x1c]
    mov edx, [esp + 0x30]
    shl eax, byte 0x2
    add eax, edx
    mov ebp, [eax]
    xor eax, eax
    mov al, [frame_state_1314e]
    mov ebp, [ebp + 0x3]
    cmp eax, 0x1
    jnz short .branch_38d4b

section .keep_38d0c align=1 vstart=0x38d0c follows=.keep_38cc3
    jnz short .branch_38d4b

section .keep_38d15 align=1 vstart=0x38d15 follows=.keep_38d0c
    jl short .branch_38d4b

section .keep_38d34 align=1 vstart=0x38d34 follows=.keep_38d15
    lea edx, [edi-0x2]

section .keep_38d58 align=1 vstart=0x38d58 follows=.keep_38d34
    mov eax, [edx]

section .keep_38d5e align=1 vstart=0x38d5e follows=.keep_38d58
    mov dx, [eax + 0x1]
    cmp dx, 0x6
    ja short .branch_38d76
    and edx, strict dword 0xffff
    jmp dword near [cs:edx*4 + menu_entry_dispatch - 0x10000]

section .keep_38d95 align=1 vstart=0x38d95 follows=.keep_38d5e
    mov ebx, [esp + 0x14]

section .keep_38dd7 align=1 vstart=0x38dd7 follows=.keep_38d95
    mov esi, [esp + 0x34]

section .keep_38de6 align=1 vstart=0x38de6 follows=.keep_38dd7
    jnz short .branch_38e07

section .keep_38df9 align=1 vstart=0x38df9 follows=.keep_38de6
    mov eax, edx
    add edi, edx
    sar eax, byte 0x3
    sub edi, eax
    jmp near .branch_390a0
.branch_38e07:
    mov eax, [esp + 0x10]

section .keep_38e11 align=1 vstart=0x38e11 follows=.keep_38df9
    add edi, [nosplit eax*4 + frame_state_12e0c]
    jmp near .branch_390a0
.entry_case_38e1d:
    mov eax, ebp

section .keep_38e2a align=1 vstart=0x38e2a follows=.keep_38e11
    mov edx, [esp + 0x30]

section .keep_38e31 align=1 vstart=0x38e31 follows=.keep_38e2a
    add edx, eax
    mov eax, [edx]
    mov [esp + 0x8], edx
    movsx edx, word [eax + 0x13]
    imul esi, [nosplit edx*4 + frame_state_12df4]
    mov edx, 0xa0

section .keep_38e4c align=1 vstart=0x38e4c follows=.keep_38e31
    sub edx, esi
    mov [eax + 0xf], dx

section .keep_38e58 align=1 vstart=0x38e58 follows=.keep_38e4c
    mov ecx, ebp
    mov ebx, [esp + 0x14]

section .keep_38e62 align=1 vstart=0x38e62 follows=.keep_38e58
    mov esi, edx

section .keep_38e65 align=1 vstart=0x38e65 follows=.keep_38e62
    mov edx, edi

section .keep_38e72 align=1 vstart=0x38e72 follows=.keep_38e65
    jmp near .branch_39093
.entry_case_38e77:
    movsx edx, word [eax + 0x13]
    mov esi, [nosplit edx*4 + frame_state_12df4]

section .keep_38e85 align=1 vstart=0x38e85 follows=.keep_38e72
    mov [eax + 0xf], si

section .keep_38e8f align=1 vstart=0x38e8f follows=.keep_38e85
    mov ebx, [esp + 0x14]

section .keep_38e97 align=1 vstart=0x38e97 follows=.keep_38e8f
    mov ecx, ebp

section .keep_38e9a align=1 vstart=0x38e9a follows=.keep_38e97
    mov edx, edi

section .keep_38ea7 align=1 vstart=0x38ea7 follows=.keep_38e9a
    jmp near .branch_39093

section .keep_38eb5 align=1 vstart=0x38eb5 follows=.keep_38ea7
    mov eax, [esp + 0x18]

section .keep_38ed0 align=1 vstart=0x38ed0 follows=.keep_38eb5
    mov [eax + 0xf], si

section .keep_38ee0 align=1 vstart=0x38ee0 follows=.keep_38ed0
    mov ebx, [esp + 0x14]

section .keep_38ef8 align=1 vstart=0x38ef8 follows=.keep_38ee0
    mov ecx, [nosplit eax*4 + frame_state_12e00]

section .keep_38f3f align=1 vstart=0x38f3f follows=.keep_38ef8
    mov ebp, [esp + 0x38]

section .keep_38f48 align=1 vstart=0x38f48 follows=.keep_38f3f
    mov ebp, [ebp + 0x0]

section .keep_38fa4 align=1 vstart=0x38fa4 follows=.keep_38f48
    mov esi, [esp + 0x30]

section .keep_3900c align=1 vstart=0x3900c follows=.keep_38fa4
    mov ebx, [esp + 0x14]

section .keep_39020 align=1 vstart=0x39020 follows=.keep_3900c
    mov eax, [esp + 0x18]

section .keep_39026 align=1 vstart=0x39026 follows=.keep_39020
    cmp dword [eax + 0x7], 0x0

section .keep_3902c align=1 vstart=0x3902c follows=.keep_39026
    mov ebp, frame_state_cef

section .keep_39033 align=1 vstart=0x39033 follows=.keep_3902c
.branch_39033:
    mov ebp, frame_state_cf3

section .keep_390a8 align=1 vstart=0x390a8 follows=.keep_39033
    mov edx, [esp + 0x1c]
    cmp eax, edx
    jg near .branch_38caa
    add esp, 0x20
    jmp near small_text_return
