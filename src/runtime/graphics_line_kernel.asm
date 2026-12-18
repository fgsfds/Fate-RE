; Assemble and execute the device line fragments in a stack buffer.
BITS 32
ORG 0x73988

graphics_error equ 0x16c66
graphics_stack_limit equ 0x71b86

execute_graphics_line_kernel:
    push esi
    push edi
    push es
    times 4 db 0 ; C supplies the frame allocation.
    mov esi, dword [ebp + 0x28]
    mov dword [ebp - 0x10], edx
    mov dword [ebp - 0x1c], eax
    mov dword [ebp - 0x18], ebx
    mov dword [ebp - 0x14], ecx
    mov al, byte [esi - 1]
    mov byte [ebp - 4], al
    mov eax, dword [ebp + 0x24]
    mov al, byte [eax - 1]
    mov byte [ebp - 0xc], al
    mov eax, dword [ebp + 0x20]
    mov al, byte [eax - 1]
    movzx dx, byte [ebp - 0xc]
    mov byte [ebp - 8], al
    times 5 db 0 ; C supplies the byte load.
    add edx, eax
    times 5 db 0 ; C supplies the byte load.
    add eax, edx
    add eax, strict dword 0x1c
    and al, 0xfc
    mov edx, eax
    mov eax, esp
    mov ebx, eax
    call graphics_stack_limit
    sub ebx, eax
    times 3 db 0 ; C supplies the register operation.
    sub ebx, eax
    cmp ebx, 0x100
    ja short .allocate
    mov word [graphics_error], 0xfffb
    jmp near .done
.allocate:
    times 5 db 0 ; C supplies the register sequence.
    sub esp, eax
    mov eax, esp
    times 3 db 0 ; C supplies the register operation.
    mov ebx, esp
    mov dword [ebp - 0x24], eax
    mov dword [ebp - 0x28], eax
    cmp ecx, -1
    je short .copy_plot_fragment
    lea ebx, [eax + 1]
    mov byte [eax], 0x66
    times 12 db 0 ; C emits the rotate and conditional branch opcodes.
    mov al, byte [ebp - 4]
    times 3 db 0 ; C appends the computed byte.
.copy_plot_fragment:
    times 4 db 0 ; C supplies the byte load.
    mov edx, ds
    mov dword [ebp - 0x20], eax
    mov eax, ebx
    times 3 db 0 ; C supplies the register operation.
    mov eax, esi
    mov edx, cs
    mov edi, ebx
    times 3 db 0 ; C supplies the register operation.
    mov edx, ecx
    mov ecx, dword [ebp - 0x20]
    add ebx, dword [ebp - 0x20]
    push ds
    push es
    times 18 db 0 ; C graphics_line_fmemcpy_slice_
    pop es
    pop ds
    mov al, byte [ebp - 8]
    mov byte [ebx], 0x4a
    inc ebx
    add al, byte [ebp - 0xc]
    mov byte [ebx], 0x7c
    inc ebx
    add al, 0x10
    mov edx, ds
    mov byte [ebx], al
    times 4 db 0 ; C supplies the byte load.
    inc ebx
    mov dword [ebp - 0x20], eax
    mov eax, ebx
    mov esi, dword [ebp + 0x20]
    mov eax, dword [ebp + 0x20]
    times 3 db 0 ; C supplies the register operation.
    mov edx, cs
    mov edi, ebx
    times 3 db 0 ; C supplies the register operation.
    mov edx, ecx
    mov ecx, dword [ebp - 0x20]
    add ebx, dword [ebp - 0x20]
    push ds
    push es
    times 18 db 0 ; C graphics_line_fmemcpy_slice_
    pop es
    pop ds
    times 8 db 0 ; C emits the ee line prefix.
    movsx eax, word [ebp + 0x1c]
    mov dword [ebx], eax
    times 3 db 0 ; C supplies the graphics offset operation.
    mov al, byte [ebp - 0x28]
    mov byte [ebx], 0x7f
    inc ebx
    sub al, bl
    times 2 db 0 ; C supplies the graphics byte operation.
    times 3 db 0 ; C appends the computed byte.
    times 8 db 0 ; C emits the c6 line prefix.
    movsx eax, word [ebp + 0x18]
    mov edx, ds
    mov dword [ebx], eax
    movzx eax, byte [ebp - 0xc]
    times 3 db 0 ; C supplies the graphics offset operation.
    mov dword [ebp - 0x20], eax
    mov eax, ebx
    mov esi, dword [ebp + 0x24]
    mov eax, dword [ebp + 0x24]
    times 3 db 0 ; C supplies the register operation.
    mov edx, cs
    mov edi, ebx
    times 3 db 0 ; C supplies the register operation.
    mov edx, ecx
    mov ecx, dword [ebp - 0x20]
    add ebx, dword [ebp - 0x20]
    push ds
    push es
    times 18 db 0 ; C graphics_line_fmemcpy_slice_
    pop es
    pop ds
    mov al, byte [ebp - 0x28]
    movsx esi, word [ebp + 0x18]
    times 4 db 0 ; C supplies the signed argument load.
    mov byte [ebx], 0xeb
    inc ebx
    mov edi, dword [ebp - 0x1c]
    sub al, bl
    sar esi, 1
    times 2 db 0 ; C supplies the graphics byte operation.
    mov edx, esi
    times 3 db 0 ; C appends the computed byte.
    movsx eax, word [ebp - 0x18]
    mov byte [ebx], 0xc3
    movsx ebx, word [ebp - 0x14]
    mov es, word [ebp - 0x10]
    call dword [ebp - 0x24]
.done:
    times 4 db 0 ; C supplies this graphics instruction sequence.
    ret 0x18
