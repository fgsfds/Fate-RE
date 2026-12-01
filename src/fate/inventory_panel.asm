; Draw the inventory grid and handle cursor selection, scrolling, and item transfers.
BITS 32

draw_tile equ 0x57181
absolute_int equ 0x6032c
play_sound equ 0x34f79
select_item equ 0x380d8
window_right equ 0x286b98
window_left equ 0x286b9c
window_bottom equ 0x286b90
window_top equ 0x286b94
occupied_rows equ 0x7f87c
inventory_grid equ 0x3b9d
inventory_scroll equ 0x3e10
scroll_row equ 0x7f877
scroll_step equ 0x7a994
cursor_y equ 0x2bf2
cursor_x equ 0x2bf0
held_item equ 0x2bf6
item_groups equ 0x3e14
mouse_buttons equ 0x7dee2
button_latch equ 0x3e12
original_row equ 0x7f8dc
original_column equ 0x7f8da
original_item equ 0x7f8d8
active_player equ 0x13654
player_item_mode equ 0x6793c
selection_3_stock equ 0x227d
selection_3_enabled equ 0x226d
selected_item equ 0x770c8

section .text align=1 vstart=0x11628
draw_inventory_panel:
.start_grid equ 0x1190d
.start_grid_row equ 0x11922
.check_cell equ 0x11936
.start_highlight_group equ 0x119cf
.find_held_group_item equ 0x119d9
.check_highlight_group_item equ 0x119f9
.advance_highlight_candidate equ 0x11a2d
.check_highlight_candidate equ 0x11a2e
.advance_held_group_item equ 0x11a36
.check_held_group_item equ 0x11a3a
.check_highlight_group equ 0x11a48
.choose_highlight_tile equ 0x11a56
.highlight_cell equ 0x11a62
.ordinary_cell equ 0x11a69
.advance_grid_column equ 0x11af3
.check_grid_column equ 0x11b07
.check_grid_row equ 0x11b2a
.hide_up_arrow equ 0x1180f
.check_up_arrow equ 0x11811
.check_down_arrow equ 0x11853
.check_scroll_input equ 0x11897
.check_scroll_up equ 0x118db
.check_width_400 equ 0x11673
.check_width_360 equ 0x1169f
.default_width equ 0x116cb
.draw_panel equ 0x116ee
.start_mask_row equ 0x1173b
.scan_mask_cell equ 0x11743
.advance_mask_column equ 0x11772
.check_mask_column equ 0x11776
.check_mask_row equ 0x11785

    push ebx
    push ecx
    push edx
    push esi
    push edi
    push ebp
    sub esp, 0x38

section .keep_11649 align=1 vstart=0x11649 follows=.text
    jne short .check_width_400

section .keep_1166e align=1 vstart=0x1166e follows=.keep_11649
    jmp near .draw_panel

section .keep_11678 align=1 vstart=0x11678 follows=.keep_1166e
    jne short .check_width_360

section .keep_1169d align=1 vstart=0x1169d follows=.keep_11678
    jmp short .draw_panel

section .keep_116a4 align=1 vstart=0x116a4 follows=.keep_1169d
    jne short .default_width

section .keep_116c9 align=1 vstart=0x116c9 follows=.keep_116a4
    jmp short .draw_panel

section .keep_11739 align=1 vstart=0x11739 follows=.keep_116c9
    jmp short .check_mask_row

section .keep_11741 align=1 vstart=0x11741 follows=.keep_11739
    jmp short .check_mask_column

section .keep_1175a align=1 vstart=0x1175a follows=.keep_11741
    je short .advance_mask_column

section .keep_1177e align=1 vstart=0x1177e follows=.keep_1175a
    jle short .scan_mask_cell

section .keep_1178d align=1 vstart=0x1178d follows=.keep_1177e
    jle short .start_mask_row

section .keep_117c6 align=1 vstart=0x117c6 follows=.keep_1178d
    je short .check_up_arrow

section .keep_117f7 align=1 vstart=0x117f7 follows=.keep_117c6
    xor ah, ah

section .keep_11802 align=1 vstart=0x11802 follows=.keep_117f7
    jle short .hide_up_arrow

section .keep_11806 align=1 vstart=0x11806 follows=.keep_11802
    je short .hide_up_arrow

section .keep_1180d align=1 vstart=0x1180d follows=.keep_11806
    jmp short .check_up_arrow

section .keep_11814 align=1 vstart=0x11814 follows=.keep_1180d
    je short .check_down_arrow

section .keep_11859 align=1 vstart=0x11859 follows=.keep_11814
    je short .check_scroll_input

section .keep_118aa align=1 vstart=0x118aa follows=.keep_11859
    jne short .check_scroll_up

section .keep_118b6 align=1 vstart=0x118b6 follows=.keep_118aa
    jge short .start_grid

section .keep_118ce align=1 vstart=0x118ce follows=.keep_118b6
    jle short .start_grid

section .keep_118d9 align=1 vstart=0x118d9 follows=.keep_118ce
    jmp short .start_grid

section .keep_118de align=1 vstart=0x118de follows=.keep_118d9
    jne short .start_grid

section .keep_118ea align=1 vstart=0x118ea follows=.keep_118de
    jl short .start_grid

section .keep_11902 align=1 vstart=0x11902 follows=.keep_118ea
    jge short .start_grid

section .keep_119d7 align=1 vstart=0x119d7 follows=.keep_11902
    jmp short .check_held_group_item

section .keep_119f0 align=1 vstart=0x119f0 follows=.keep_119d7
    jne short .advance_held_group_item

section .keep_119f7 align=1 vstart=0x119f7 follows=.keep_119f0
    jmp short .check_highlight_candidate

section .keep_11a0f align=1 vstart=0x11a0f follows=.keep_119f7
    jne short .advance_highlight_candidate

section .keep_11a1e align=1 vstart=0x11a1e follows=.keep_11a0f
    jne short .advance_highlight_candidate

section .keep_11a2b align=1 vstart=0x11a2b follows=.keep_11a1e
    jne short .choose_highlight_tile

section .keep_11a34 align=1 vstart=0x11a34 follows=.keep_11a2b
    jle short .check_highlight_group_item

section .keep_11a42 align=1 vstart=0x11a42 follows=.keep_11a34
    jle short .find_held_group_item

section .keep_11a59 align=1 vstart=0x11a59 follows=.keep_11a42
    je short .highlight_cell

section .keep_11a60 align=1 vstart=0x11a60 follows=.keep_11a59
    jmp short .draw_cell

section .keep_11a67 align=1 vstart=0x11a67 follows=.keep_11a60
    jmp short .draw_cell

section .keep_11a6e align=1 vstart=0x11a6e follows=.keep_11a67
.draw_cell:
    mov ebx, dword [esp]
    mov ecx, dword [esp + 4]
    push ebx
    mov esi, dword [esp + 0xc]
    mov ebp, dword [esp + 0x10]
    push ecx
    movsx eax, dx
    push esi
    movsx edx, word [inventory_scroll]
    push ebp
    mov ebx, 0x10000
    xor ecx, ecx
    push 2
    movsx esi, word [esp + 0x34]
    push 0
    movsx ebp, word [esp + 0x4c]
    push 0
    shl esi, 0x10
    add edx, ebp
    push eax
    shl edx, 0x10
    mov eax, esi
    call draw_tile

section .keep_11ab8 align=1 vstart=0x11ab8 follows=.keep_11a6e
    je short .advance_grid_column
    mov eax, dword [esp]
    push eax
    mov edx, dword [esp + 8]
    push edx
    mov ebx, dword [esp + 0x10]
    push ebx
    mov ecx, dword [esp + 0x18]
    push ecx
    movsx eax, word [esp + 0x2c]
    push 2
    movsx edx, word [inventory_scroll]
    push 0
    mov ebx, 0x7fff
    add edx, ebp
    push 0
    shl edx, 0x10
    push eax
    xor ecx, ecx
    mov eax, esi
    call draw_tile

section .keep_11b38 align=1 vstart=0x11b38 follows=.keep_11ab8
    mov ax, word [mouse_buttons]
    xor ah, ah
    and al, 1
    cwde
    test eax, eax
    je near .release_button
    cmp word [button_latch], 0
    jne short .check_held_item
    mov eax, 0xb
    xor ecx, ecx
    xor ebx, ebx
    xor edx, edx
    call play_sound
    mov word [button_latch], 1

; On the press path, pick up the hovered item or draw the held item.
.check_held_item:
    mov si, word [held_item]
    test si, si
    jne near .draw_held_item
    mov eax, dword [esp + 0x18]
    mov word [original_row], ax
    mov eax, dword [esp + 0x30]
    movsx edx, word [esp + 0x18]
    mov word [original_column], ax
    mov eax, edx
    shl eax, 2
    movsx ecx, word [esp + 0x30]
    sub eax, edx
    add ecx, ecx
    shl eax, 2
    add ecx, eax
    mov ax, word [ecx + inventory_grid]
    mov word [original_item], ax
    xor eax, eax
    mov al, byte [active_player]
    cmp byte [eax + player_item_mode], 0
    jne short .find_pickup_group
    mov ax, word [ecx + inventory_grid]
    mov word [held_item], ax
    mov word [ecx + inventory_grid], si
    jmp near .draw_cursor

.find_pickup_group:
    mov cx, word [ecx + inventory_grid]
    test cx, cx
    je near .draw_cursor
    mov dword [esp + 0x10], esi
    jmp near .check_pickup_group

.start_pickup_group:
    mov dword [esp + 0x2c], 1
    jmp near .check_pickup_item_index

.check_pickup_item:
    movsx edx, word [esp + 0x10]
    mov ebx, eax
    shl edx, 4
    cmp cx, word [edx + ebx*2 + item_groups]
    jne near .advance_pickup_item
    mov esi, dword [esp + 0x2c]
    cmp eax, 1
    je near .draw_cursor
    cmp eax, 2
    je near .draw_cursor
    cmp eax, 4
    je near .draw_cursor

.find_replacement_item:
    mov eax, dword [esp + 0x2c]
    movsx ecx, word [esp + 0x10]
    dec eax
    shl ecx, 4
    movsx edx, ax
    mov dword [esp + 0x2c], eax
    mov eax, edx
    mov bx, word [ecx + eax*2 + item_groups]
    test bx, bx
    je short .find_replacement_item
    movsx eax, si
    or edx, eax
    cmp edx, eax
    jne short .find_replacement_item
    movsx edx, word [esp + 0x18]
    mov eax, edx
    shl eax, 2
    sub eax, edx
    mov edx, eax
    movsx eax, word [esp + 0x30]
    shl edx, 2
    mov word [edx + eax*2 + inventory_grid], bx
    mov edx, dword [esp + 0x2c]
    xor edx, esi
    movsx eax, dx
    mov ax, word [ecx + eax*2 + item_groups]
    mov dword [esp + 0x2c], edx
    mov word [held_item], ax
    jmp near .draw_cursor

.advance_pickup_item:
    inc dword [esp + 0x2c]

.check_pickup_item_index:
    movsx eax, word [esp + 0x2c]
    cmp eax, 7
    jle near .check_pickup_item
    inc dword [esp + 0x10]

.check_pickup_group:
    movsx eax, word [esp + 0x10]
    cmp eax, 5
    jle near .start_pickup_group
    jmp near .draw_cursor

.draw_held_item:
    mov edi, dword [esp]
    push edi
    mov ebp, dword [esp + 8]
    push ebp
    mov eax, dword [esp + 0x10]
    push eax
    mov edx, dword [esp + 0x18]
    push edx
    push 2
    mov ebx, 0x7fff
    xor ecx, ecx
    push 0
    movsx eax, si
    push 0
    movsx edx, word [cursor_y]
    push eax
    movsx eax, word [cursor_x]
    shl edx, 0x10
    shl eax, 0x10
    call draw_tile
    jmp near .draw_cursor

; On release, place the held item or restore its original cell.
.release_button:
    cmp word [held_item], 0
    je near .clear_button_latch
    movsx edx, word [esp + 0x18]
    mov eax, edx
    shl eax, 2
    movsx esi, word [esp + 0x30]
    sub eax, edx
    add esi, esi
    shl eax, 2
    add esi, eax
    cmp word [esi + inventory_grid], 0
    jne short .check_drop_replacement
    mov ax, word [held_item]
    xor ecx, ecx
    xor ebx, ebx
    xor edx, edx
    mov word [esi + inventory_grid], ax
    mov eax, 0xd
    call play_sound
    jmp near .clear_held_item

.check_drop_replacement:
    test di, di
    je short .restore_original_item
    movsx eax, di
    cmp eax, strict dword 0x29f
    jne short .drop_replacement
    mov eax, 3
    xor ecx, ecx
    mov di, word [selection_3_stock]
    mov word [esi + inventory_grid], cx
    mov esi, 3
    add edi, 0x32
    mov dword [selected_item], esi
    mov esi, 1
    mov word [selection_3_stock], di
    mov word [selection_3_enabled], si
    call select_item
    jmp short .clear_held_item

.drop_replacement:
    mov eax, 0xc
    xor ecx, ecx
    xor ebx, ebx
    xor edx, edx
    call play_sound
    mov word [esi + inventory_grid], di
    jmp short .clear_held_item

.restore_original_item:
    mov eax, 0xe
    xor ecx, ecx
    xor ebx, ebx
    xor edx, edx
    call play_sound
    movsx edx, word [original_row]
    mov eax, edx
    shl eax, 2
    sub eax, edx
    mov edx, eax
    movsx eax, word [original_column]
    shl edx, 2
    add eax, eax
    add eax, edx
    mov dx, word [original_item]
    mov word [eax + inventory_grid], dx

.clear_held_item:
    xor eax, eax
    mov word [held_item], ax

.clear_button_latch:
    xor edx, edx
    mov word [button_latch], dx

.draw_cursor:
    mov esi, dword [esp]
    push esi
    mov edi, dword [esp + 8]
    push edi
    mov ebp, dword [esp + 0x10]
    push ebp
    mov eax, dword [esp + 0x18]
    push eax
    mov ebx, 0x7fff
    push 2
    movsx edx, word [cursor_y]
    xor ecx, ecx
    push 0
    shl edx, 0x10
    push 0
    movsx eax, word [cursor_x]
    push strict dword 0x174
    shl eax, 0x10
    call draw_tile
    add esp, 0x38
    pop ebp
    pop edi
    pop esi
    pop edx
    pop ecx
    pop ebx
    ret
