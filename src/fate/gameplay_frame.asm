; Viewport dispatch for the bundled renderer. The 10.0a pass supplies
; both tables and all branches directly from render_gameplay_frame.c.
BITS 32
ORG 0x2c43d

setview equ 0x56f0a
presentation_height equ 0x287e8c
presentation_width equ 0x287e90

section .text align=1
; Choose a viewport by player index in the two-by-two layout.
quadrant_view_dispatch:
    dd render_gameplay_frame.quadrant_view_0 - 0x10000
    dd render_gameplay_frame.quadrant_view_1 - 0x10000
    dd render_gameplay_frame.quadrant_view_2 - 0x10000
    dd render_gameplay_frame.quadrant_view_3 - 0x10000

; Choose a viewport by player index in the four-by-four layout.
grid_view_dispatch:
    dd render_gameplay_frame.grid_view_0 - 0x10000
    dd render_gameplay_frame.grid_view_1 - 0x10000
    dd render_gameplay_frame.grid_view_2 - 0x10000
    dd render_gameplay_frame.grid_view_3 - 0x10000
    dd render_gameplay_frame.grid_view_4 - 0x10000
    dd render_gameplay_frame.grid_view_5 - 0x10000
    dd render_gameplay_frame.grid_view_6 - 0x10000
    dd render_gameplay_frame.grid_view_7 - 0x10000
    dd render_gameplay_frame.grid_view_8 - 0x10000
    dd render_gameplay_frame.grid_view_9 - 0x10000
    dd render_gameplay_frame.grid_view_10 - 0x10000
    dd render_gameplay_frame.grid_view_11 - 0x10000
    dd render_gameplay_frame.grid_view_12 - 0x10000
    dd render_gameplay_frame.grid_view_13 - 0x10000
    dd render_gameplay_frame.grid_view_14 - 0x10000
    dd render_gameplay_frame.grid_view_15 - 0x10000

section .views align=1 vstart=0x2c821 follows=.text
render_gameplay_frame:
    jg short .check_grid_view
    cmp dword [esp + 0x4c], 0x3
    ja near .draw_player_view
    mov edi, [esp + 0x18]
    jmp dword near [cs:edi + quadrant_view_dispatch - 0x10000]

.quadrant_view_0:
    mov ebx, esi

.branch_2c83b:
    xor edx, edx

.branch_2c83d:
    xor eax, eax
    jmp short .set_player_view

.quadrant_view_1:
    mov ebx, [esp + 0x34]

.branch_2c845:
    xor edx, edx
    jmp short .set_player_view

.quadrant_view_2:
    mov ecx, ebx
    xor eax, eax
    jmp near .branch_2c921

.quadrant_view_3:
    mov ecx, ebx
    mov ebx, [esp + 0x34]

.set_player_view:
    call setview
    jmp near .draw_player_view

.check_grid_view:
    cmp dword [esp + 0x4c], 0xf
    ja near .draw_player_view
    mov edi, [presentation_width]
    sar edi, byte 0x2
    mov [esp + 0x3c], edi
    mov edi, [presentation_height]
    sar edi, byte 0x2
    mov [esp + 0x38], edi
    mov edi, [esp + 0x3c]
    dec edi
    mov [esp + 0x1c], edi
    mov edi, [esp + 0x38]
    dec edi
    mov [esp + 0x20], edi
    mov edi, [presentation_width]
    sub edi, [esp + 0x3c]
    mov [esp + 0x30], edi
    mov edi, [presentation_height]
    sub edi, [esp + 0x38]
    mov [esp + 0x2c], edi
    mov edi, [esp + 0x30]
    dec edi
    mov [esp + 0x24], edi
    mov edi, [esp + 0x2c]
    dec edi
    mov [esp + 0x28], edi
    mov edi, [esp + 0x18]
    jmp dword near [cs:edi + grid_view_dispatch - 0x10000]

.grid_view_0:
    mov ecx, [esp + 0x20]
    mov ebx, [esp + 0x1c]
    jmp near .branch_2c83b

.grid_view_1:
    mov ecx, [esp + 0x20]
    mov eax, [esp + 0x3c]
    mov ebx, esi
    jmp near .branch_2c845

.grid_view_2:
    mov ecx, [esp + 0x20]
    mov ebx, [esp + 0x24]
    jmp near .branch_2c845

.grid_view_3:
    mov ecx, [esp + 0x20]
    mov ebx, [esp + 0x34]
    mov eax, [esp + 0x30]
    jmp near .branch_2c845

.grid_view_4:
    mov ebx, [esp + 0x1c]
    mov edx, [esp + 0x38]
    jmp near .branch_2c83d

.grid_view_5:
    mov edx, [esp + 0x38]

.branch_2c91d:
    mov eax, [esp + 0x3c]

.branch_2c921:
    mov ebx, esi
    jmp near .set_player_view

.grid_view_6:
    mov ebx, [esp + 0x24]
    mov edx, [esp + 0x38]
    jmp near .set_player_view

.grid_view_7:
    mov ebx, [esp + 0x34]
    mov edx, [esp + 0x38]

.branch_2c93d:
    mov eax, [esp + 0x30]
    jmp near .set_player_view

.grid_view_8:
    mov ecx, [esp + 0x28]
    mov ebx, [esp + 0x1c]
    jmp near .branch_2c83d

.grid_view_9:
    mov ecx, [esp + 0x28]
    jmp short .branch_2c91d

.grid_view_10:
    mov ecx, [esp + 0x28]

.branch_2c95d:
    mov ebx, [esp + 0x24]
    jmp near .set_player_view

.grid_view_11:
    mov ecx, [esp + 0x28]
    mov ebx, [esp + 0x34]
    jmp short .branch_2c93d

.grid_view_12:
    mov edx, [esp + 0x2c]
    mov ecx, ebx
    xor eax, eax
    mov ebx, [esp + 0x1c]
    jmp near .set_player_view

.grid_view_13:
    mov edx, [esp + 0x2c]
    mov eax, [esp + 0x3c]
    mov ecx, ebx
    jmp short .branch_2c921

.grid_view_14:
    mov edx, [esp + 0x2c]
    mov ecx, ebx
    jmp short .branch_2c95d

.grid_view_15:
    mov edx, [esp + 0x2c]
    mov eax, [esp + 0x30]
    jmp near .quadrant_view_3

.draw_player_view:
