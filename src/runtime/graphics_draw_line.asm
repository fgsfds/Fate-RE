; Clip and draw solid or patterned lines using the active graphics device.
BITS 32
ORG 0x71c23

clip_graphics_line equ 0x7376b
begin_graphics_device equ 0x70052
end_graphics_device equ 0x7005b
execute_graphics_line_kernel equ 0x73988
drawing_color equ 0x16c80
line_pattern equ 0x16c9b
graphics_device equ 0x289212
drawing_action equ 0x16c9f
screen_pixel_mask equ 0x2891f2
screen_pixel_shift equ 0x2891f4
screen_selector equ 0x2891f0
screen_address equ 0x2891ec

    times 65 db 0 ; supplied by matching C

draw_clipped_patterned_line:
    push esi
    push edi
    enter 4, 0
    push eax
    push edx
    push ebx
    push ecx
    times 3 db 0 ; C supplies the second X address.
    times 3 db 0 ; C supplies the second Y address.
    mov dword [ebp - 4], eax
    mov edi, edx
    times 3 db 0 ; C supplies the first X address.
    times 3 db 0 ; C supplies the first Y address.
    mov si, word [line_pattern]
    call clip_graphics_line
    test ax, ax
    jne near .rejected
    times 4 db 0 ; C supplies the register operation.
    je short .draw
    mov eax, dword [ebp - 8]
    cmp ax, word [ebp - 4]
    jne short .adjust_phase
    cmp di, word [ebp - 0xc]
    je short .draw
.adjust_phase:
    movsx edx, word [ebp - 8]
    movsx eax, word [ebp - 4]
    sub edx, eax
    mov eax, edx
    cdq
    xor eax, edx
    sub eax, edx
    mov ebx, eax
    mov ecx, eax
    movsx edx, di
    movsx eax, word [ebp - 0xc]
    sub eax, edx
    cdq
    xor eax, edx
    sub eax, edx
    cmp bx, ax
    jge short .rotate_pattern
    mov ecx, eax
.rotate_pattern:
    and cl, 0xf
    mov eax, esi
    xor ch, ch
    rol ax, cl
    mov esi, eax
.draw:
    movsx ecx, word [ebp - 0x14]
    movzx eax, si
    movsx ebx, word [ebp - 0x10]
    push eax
    movsx eax, word [drawing_color]
    movsx edx, word [ebp - 0xc]
    push eax
    movsx eax, word [ebp - 8]
    call dispatch_device_line
    mov eax, 1
    leave
    pop edi
    pop esi
    ret
.rejected:
    xor eax, eax
    leave
    pop edi
    pop esi
    ret

dispatch_device_line:
    times 0x3e db 0 ; supplied by matching C

dispatch_device_line_tail:
    times 2 db 0 ; C supplies the register operation.
    times 3 db 0 ; C supplies the left-step callback.
    times 2 db 0 ; supplied by matching C
.positive_x:
    times 3 db 0 ; supplied by matching C
.choose_y_step:
dispatch_device_line_tail_after_c_branch:
    mov ebx, dword [ebp - 0xc]
    sub ebx, dword [ebp - 0x10]
    test bx, bx
    jge short .positive_y
    times 2 db 0 ; C supplies the register operation.
    times 3 db 0 ; C supplies the up-step callback.
    jmp short .double_deltas
.positive_y:
    times 3 db 0 ; C supplies the down-step callback.
.double_deltas:
    mov edi, ebx
    add edi, ebx
    mov dword [ebp - 8], edi
    mov edi, edx
    add edi, edx
    cmp dx, bx
    jge short .x_major
    push esi
    push eax
    push ecx
    times 3 db 0 ; C supplies the register operation.
    times 5 db 0 ; C supplies the line argument setup.
    jmp short .draw
.x_major:
    push esi
    push ecx
    times 5 db 0 ; C supplies the line argument setup.
    push eax
    times 3 db 0 ; C supplies the register operation.
.draw:
    movsx ebx, word [screen_pixel_mask]
    push eax
    times 7 db 0 ; supplied by matching C
    mov dx, word [screen_selector]
    push eax
    times 4 db 0 ; C supplies the signed line argument.
    mov eax, dword [screen_address]
    call execute_graphics_line_kernel
    call end_graphics_device
    leave
    pop edi
    pop esi
    ret 8
