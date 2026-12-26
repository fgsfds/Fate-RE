; Move a far buffer, copying backwards when source and destination overlap.
; Shared by the flat NASM build and the relocatable WASM object.
    push esi
    push edi
    push es
    push fs
    push edx
    mov esi, ecx
    mov ecx, dword ptr [esp + 018h]
    mov edx, eax
    mov eax, ebx
    cmp ebx, edx
    jne short move_check_overlap
    cmp si, word ptr [esp]
    je short move_return_destination

move_check_overlap:
    cmp eax, edx
    jae short move_copy_forward
    lea edi, [eax + ecx]
    cmp edi, edx
    jbe short move_copy_forward
    mov fs, [esp]
    mov es, si
    mov eax, edi
    add edx, ecx

move_check_backward_count:
    test ecx, ecx
    je short move_return_destination
    dec eax
    dec edx
    mov bl, byte ptr es:[eax]
    dec ecx
    mov byte ptr fs:[edx], bl
    jmp short move_check_backward_count

move_copy_forward:
    mov es, [esp]
    mov edi, edx
    push ds
    xchg eax, esi
    mov ds, ax
    WORD_COUNT
    db 066h ; Operand-size prefix precedes REP.
    rep movsd
    adc ecx, ecx
    rep movsb
    pop ds

move_return_destination:
    mov ebx, dword ptr [esp]
    mov eax, edx
    mov edx, ebx
    add esp, 4
    pop fs
    pop es
    pop edi
    pop esi
    ret 4
