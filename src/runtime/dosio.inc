; DOS descriptor I/O using the buffer selector supplied by the caller.
; Shared by the flat NASM build and the relocatable WASM object.
_dos_read_:
    push 03f00h

transfer:
    push ds
    mov ds, cx
    mov ecx, edx
    mov edx, ebx
    mov ebx, eax
    mov eax, [esp + 4]
    int 021h
    pop ds
    push ds
    jc short translate_status
    mov ebx, [esp + 0ch]
    mov [ebx], eax

translate_status:
    call dos_search_status_
    pop ds
    add esp, 4
    ret 4

_dos_write_:
    push 04000h
    jmp short transfer
