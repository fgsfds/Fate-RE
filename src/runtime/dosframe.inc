; Load and save DOS register frames, then dispatch through three-byte interrupt slots.
; Shared by the flat NASM build and the relocatable WASM object.
    push ebp
    push es
    push ebx
    push ds
    push edx
    call load_interrupt_registers
    push ds
    push edi
    mov ebp, esp
    mov edi, dword ptr [ebp + 8]
    mov ds, [ebp + 0ch]
    mov dword ptr [edi], eax
    mov dword ptr [edi + 4], ebx
    mov dword ptr [edi + 8], ecx
    mov dword ptr [edi + 0ch], edx
    mov dword ptr [edi + 010h], esi
    pop dword ptr [edi + 014h]
    sbb eax, eax
    mov dword ptr [edi + 018h], eax
    pop eax
    pop ebx
    pop ebx
    pop ebx
    mov word ptr [ebx + 6], ax
    STORE_SEGMENT [ebx], es
    pop es
    pop ebp
    ret

load_interrupt_registers:
    lea esi, [esi + esi*2]
    db 02eh ; Original CS override.
    lea eax, [esi + interrupt_vectors]
    push eax
    mov es, [ebx]
    mov bp, word ptr [ebx + 6]
    mov eax, dword ptr [edi]
    mov ebx, dword ptr [edi + 4]
    mov ecx, dword ptr [edi + 8]
    mov edx, dword ptr [edi + 0ch]
    mov esi, dword ptr [edi + 010h]
    mov edi, dword ptr [edi + 014h]
    mov ds, bp
    ret

_DoINTR_:
    pushad
    push gs
    push fs
    push es
    push ds
    push edx
    call load_interrupt_extended
    push ebx
    push ds
    push ebp
    mov ebp, esp
    mov ebx, dword ptr [ebp + 0ch]
    mov ds, [ebp + 010h]
    mov dword ptr [ebx], eax
    pushfd
    pop eax
    mov word ptr [ebx + 024h], ax
    mov dword ptr [ebx + 8], ecx
    mov dword ptr [ebx + 0ch], edx
    mov dword ptr [ebx + 014h], esi
    mov dword ptr [ebx + 018h], edi
    pop dword ptr [ebx + 010h]
    pop eax
    mov word ptr [ebx + 01ch], ax
    pop dword ptr [ebx + 4]
    STORE_SEGMENT [ebx + 01eh], es
    STORE_SEGMENT [ebx + 020h], fs
    STORE_SEGMENT [ebx + 022h], gs
    add esp, 8
    pop es
    pop fs
    pop gs
    popad
    ret

load_interrupt_extended:
    VECTOR_INDEX
    lea eax, [eax + eax*2]
    db 02eh ; Original CS override.
    lea eax, [eax + interrupt_vectors]
    push eax
    mov ebx, edx
    push dword ptr [ebx + 01ch]
    mov eax, dword ptr [ebx]
    mov ecx, dword ptr [ebx + 8]
    mov edx, dword ptr [ebx + 0ch]
    mov esi, dword ptr [ebx + 014h]
    mov edi, dword ptr [ebx + 018h]
    mov ebp, dword ptr [ebx + 010h]
    mov es, [ebx + 01eh]
    mov fs, [ebx + 020h]
    mov gs, [ebx + 022h]
    mov ebx, dword ptr [ebx + 4]
    pop ds
    ret
