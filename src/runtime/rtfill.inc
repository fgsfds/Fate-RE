; Shared NASM and WASM source for Watcom byte and dword pattern fills.
__STOSB:
    or ecx, ecx
    je short byte_return
    cmp [eax], dl

align_byte_destination:
    test al, 3
    je short fill_words
    mov [eax], dl
    inc eax
    ror edx, 8
    dec ecx
    jne short align_byte_destination

fill_words:
    push ecx
    shr ecx, 2
    call __STOSD
    pop ecx
    and ecx, 3
    je short byte_return
    mov [eax], dl
    dec ecx
    je short byte_return
    mov [eax + 1], dh
    dec ecx
    je short byte_return
    mov [eax + 2], dl

byte_return:
    ret

fill_alignment:
    nop
    nop
    nop
    nop
    nop
    nop

__STOSD:
    or ecx, ecx
    je short dword_return

align_dword_destination:
    test al, 31
    je short fill_blocks
    mov [eax], edx
    lea eax, [eax + 4]
    dec ecx
    jne short align_dword_destination

fill_blocks:
    push ecx
    shr ecx, 2
    je short store_tail
    dec ecx
    je short store_four_dwords

store_dword_pairs:
    mov [eax], edx
    mov [eax + 4], edx
    dec ecx
    mov [eax + 8], edx
    mov [eax + 12], edx
    je short advance_half_block
    cmp [eax + 32], dl
    mov [eax + 16], edx
    mov [eax + 20], edx
    dec ecx
    mov [eax + 24], edx
    mov [eax + 28], edx
    lea eax, [eax + 32]
    jne short store_dword_pairs
    lea eax, [eax - 16]

advance_half_block:
    lea eax, [eax + 16]

store_four_dwords:
    mov [eax], edx
    mov [eax + 4], edx
    mov [eax + 8], edx
    mov [eax + 12], edx
    lea eax, [eax + 16]

store_tail:
    pop ecx
    and ecx, 3
    je short dword_return
    mov [eax], edx
    lea eax, [eax + 4]
    dec ecx
    je short dword_return
    mov [eax], edx
    lea eax, [eax + 4]
    dec ecx
    je short dword_return
    mov [eax], edx
    lea eax, [eax + 4]

dword_return:
    ret
