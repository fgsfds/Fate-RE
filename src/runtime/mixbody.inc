; Shared by NASM (exact build) and WASM (relocatable OMF).
; The caller passes the driver pointer on the stack. The dispatch tables
; select the input and output loops using the channel and format flags.
; Explicit register-destination encodings preserve the original direction bit.
    push ebp
    db 08bh, 0ech ; MOV EBP, ESP, register-destination encoding.
    push ebx
    push ecx
    push edx
    push esi
    push edi
    push ebp
    mov eax, dword ptr [ebp + 8]
    db 08bh, 0e8h ; MOV EBP, EAX, register-destination encoding.
    cmp dword ptr [ebp + 034h], 0
    je short mix_read_dma_position
    push es
    db 033h, 0d2h ; XOR EDX, EDX, register-destination encoding.
    mov edi, dword ptr [ebp + 03ch]
    push ds
    pop es
    db 033h, 0c0h ; XOR EAX, EAX, register-destination encoding.
    push fs
    push eax
    call fword ptr [ebp + 034h]
    add esp, 8
    pop es
    movzx ebx, ax
    cmp ebx, dword ptr [ebp + 020h]
    jne short mix_check_cursor_zero
    nop
    nop
    nop
    nop
    jmp near ptr mix_return

mix_read_dma_position:
    db 033h, 0c0h ; XOR EAX, EAX, register-destination encoding.
    mov edx, 0ch
    out dx, al
    jmp short mix_read_dma_low

mix_read_dma_low:
    mov edx, dword ptr [ebp + 018h]
    in al, dx
    jmp short mix_save_dma_low

mix_save_dma_low:
    xchg al, ah
    in al, dx
    jmp short mix_assemble_dma_count

mix_assemble_dma_count:
    xchg al, ah
    inc eax
    cmp edx, 7
    jbe short mix_check_dma_count
    db 003h, 0c0h ; ADD EAX, EAX, register-destination encoding.

mix_check_dma_count:
    cmp eax, dword ptr [ebp + 044h]
    jbe short mix_compute_dma_cursor
    db 033h, 0c0h ; XOR EAX, EAX, register-destination encoding.
    mov edx, 0ch
    out dx, al
    jmp short mix_load_dma_limit

mix_load_dma_limit:
    mov eax, dword ptr [ebp + 044h]
    dec eax
    mov edx, dword ptr [ebp + 018h]
    out dx, al
    jmp short mix_write_dma_high

mix_write_dma_high:
    xchg al, ah
    out dx, al
    jmp short mix_restore_dma_count

mix_restore_dma_count:
    xchg al, ah

mix_compute_dma_cursor:
    mov ebx, dword ptr [ebp + 044h]
    db 02bh, 0d8h ; SUB EBX, EAX, register-destination encoding.
    and ebx, 0fffch

mix_check_cursor_zero:
    db 00bh, 0dbh ; OR EBX, EBX, register-destination encoding.
    jne short mix_check_cursor_change
    add ebx, 020h

mix_check_cursor_change:
    cmp ebx, dword ptr [ebp + 020h]
    je near ptr mix_return
    mov dword ptr [ebp + 01ch], ebx
    mov eax, dword ptr [ebp + 01ch]
    sub eax, dword ptr [ebp + 020h]
    jae short mix_save_sample_count
    mov eax, dword ptr [ebp + 044h]
    sub eax, dword ptr [ebp + 020h]
    add eax, dword ptr [ebp + 01ch]

mix_save_sample_count:
    mov dword ptr [ebp + 024h], eax
    cmp dword ptr [ebp + 0ch], 010h
    je short mix_compute_mix_bytes
    shl eax, 1

mix_compute_mix_bytes:
    shl eax, 1
    mov dword ptr [_pcm_mix_buffer_bytes], eax
    add eax, dword ptr [ebp + 048h]
    dec eax
    mov dword ptr [ebp + 04ch], eax
    mov dword ptr [_pcm_mix_end], eax
    mov edi, dword ptr [ebp + 048h]
    mov ecx, dword ptr [_pcm_mix_buffer_bytes]
    add ecx, 020h
    db 033h, 0c0h ; XOR EAX, EAX, register-destination encoding.
    cld
    push ecx
    shr ecx, 2
    rep stosd
    pop ecx
    and ecx, 3
    rep stosb
    mov eax, dword ptr [ebp + 01ch]
    mov dword ptr [ebp + 020h], eax
    mov dword ptr [ebp + 054h], 0
    mov dword ptr [_pcm_previous_sample], 0
    mov esi, dword ptr [ebp + 030h]
    db 00bh, 0f6h ; OR ESI, ESI, register-destination encoding.
    je near ptr mix_select_output_format

mix_visit_sample:
    mov dword ptr [_pcm_current_sample], esi
    test dword ptr [esi + 020h], 04000h
    jne near ptr mix_unlink_finished_sample
    inc dword ptr [ebp + 054h]
    mov edi, dword ptr [ebp + 048h]

mix_mix_sample:
    mov dword ptr [_pcm_mix_flags], 0
    test dword ptr [esi + 040h], 08000h
    je short mix_check_source_signedness
    nop
    nop
    nop
    nop
    or dword ptr [_pcm_mix_flags], 1

mix_check_source_signedness:
    test dword ptr [esi + 040h], 04000h
    je short mix_check_pan
    nop
    nop
    nop
    nop
    or dword ptr [_pcm_mix_flags], 040h

mix_check_pan:
    cmp dword ptr [esi + 044h], 08000h
    jne short mix_compute_pan
    mov eax, dword ptr [esi + 02ch]
    and eax, 07fffh
    mov dword ptr [_pcm_left_gain], eax
    mov eax, dword ptr [esi + 02ch]
    shr eax, 010h
    and eax, 07fffh
    mov dword ptr [_pcm_right_gain], eax
    jmp short mix_check_gain

mix_compute_pan:
    mov ebx, 07fffh
    mov ecx, 07fffh
    test dword ptr [esi + 044h], 08000h
    jne short mix_pan_right
    mov ecx, dword ptr [esi + 044h]
    jmp short mix_scale_channels

mix_pan_right:
    mov ebx, 0ffffh
    sub ebx, dword ptr [esi + 044h]

mix_scale_channels:
    db 033h, 0d2h ; XOR EDX, EDX, register-destination encoding.
    mov eax, dword ptr [esi + 02ch]
    imul bx
    db 003h, 0d2h ; ADD EDX, EDX, register-destination encoding.
    mov dword ptr [_pcm_left_gain], edx
    db 033h, 0d2h ; XOR EDX, EDX, register-destination encoding.
    mov eax, dword ptr [esi + 02ch]
    imul cx
    db 003h, 0d2h ; ADD EDX, EDX, register-destination encoding.
    mov dword ptr [_pcm_right_gain], edx

mix_check_gain:
    cmp dword ptr [_pcm_left_gain], 07ff0h
    jb short mix_enable_gain_scaling
    cmp dword ptr [_pcm_right_gain], 07ff0h
    jae short mix_check_source_width

mix_enable_gain_scaling:
    or dword ptr [_pcm_mix_flags], 020h

mix_check_source_width:
    cmp dword ptr [esi + 038h], 8
    je short mix_check_source_channels
    or dword ptr [_pcm_mix_flags], 2

mix_check_source_channels:
    cmp dword ptr [esi + 03ch], 1
    je short mix_check_output_channels
    or dword ptr [_pcm_mix_flags], 8

mix_check_output_channels:
    cmp dword ptr [ebp + 8], 1
    je short mix_check_resampling
    or dword ptr [_pcm_mix_flags], 4

mix_check_resampling:
    db 033h, 0c0h ; XOR EAX, EAX, register-destination encoding.
    mov edx, dword ptr [esi + 034h]
    cmp edx, dword ptr [ebp + 4]
    je short mix_select_sample_mixer
    mov ecx, dword ptr [ebp + 4]
    shl ecx, 010h
    div ecx
    db 08bh, 0d8h ; MOV EBX, EAX, register-destination encoding.
    shr ebx, 010h
    shl eax, 010h
    mov dword ptr [_pcm_fractional_step], eax
    db 08bh, 0c3h ; MOV EAX, EBX, register-destination encoding.
    inc ebx
    test dword ptr [_pcm_mix_flags], 8
    je short mix_check_step_width
    shl eax, 1
    shl ebx, 1

mix_check_step_width:
    test dword ptr [_pcm_mix_flags], 2
    je short mix_save_step
    nop
    nop
    nop
    nop
    shl eax, 1
    shl ebx, 1

mix_save_step:
    mov word ptr [_pcm_source_step], ax
    mov word ptr [_pcm_source_step + 4], bx
    or dword ptr [_pcm_mix_flags], 010h

mix_select_sample_mixer:
    mov eax, dword ptr [_pcm_mix_flags]
    shl eax, 2
    add eax, offset _audio_input_dispatch
    mov eax, dword ptr [eax]
    mov dword ptr [_pcm_selected_mixer], eax
    mov eax, dword ptr [esi]
    add eax, dword ptr [esi + 0ch]
    mov dword ptr [_pcm_sample_end], eax
    mov esi, dword ptr [esi + 4]
    mov ecx, 080000000h
    push ebp
    db 033h, 0c0h ; XOR EAX, EAX, register-destination encoding.
    db 033h, 0dbh ; XOR EBX, EBX, register-destination encoding.
    call dword ptr [_pcm_selected_mixer]
    pop ebp
    mov dword ptr [_pcm_mix_cursor], edi
    db 08bh, 0feh ; MOV EDI, ESI, register-destination encoding.
    mov esi, dword ptr [_pcm_current_sample]
    db 08bh, 0c7h ; MOV EAX, EDI, register-destination encoding.
    sub eax, dword ptr [esi + 4]
    add dword ptr [esi + 4], eax
    add dword ptr [esi + 058h], eax
    mov eax, dword ptr [esi + 4]
    cmp eax, dword ptr [_pcm_sample_end]
    jb near ptr mix_check_voice_limit
    cmp dword ptr [esi + 030h], -1
    je near ptr mix_loop_sample
    cmp dword ptr [esi + 030h], 0
    je short mix_mark_sample_finished
    nop
    nop
    nop
    nop
    dec dword ptr [esi + 030h]
    jmp near ptr mix_loop_sample

mix_mark_sample_finished:
    or dword ptr [esi + 020h], 04000h
    cmp dword ptr [esi + 05ch], 0
    je near ptr mix_check_voice_limit
    mov dword ptr [esi], 0
    push ebx
    push ecx
    push edx
    push esi
    push edi
    push ebp
    push esi
    call dword ptr [esi + 05ch]
    add esp, 4
    pop ebp
    pop edi
    pop esi
    pop edx
    pop ecx
    pop ebx
    cmp dword ptr [esi], 0
    je near ptr mix_check_voice_limit
    and dword ptr [esi + 020h], 0ffffbfffh
    jmp short mix_loop_sample
    nop
    nop
    nop

mix_unlink_finished_sample:
    mov dword ptr [esi + 020h], 0
    cmp dword ptr [esi + 060h], 0
    je short mix_mark_sample_inactive
    nop
    nop
    nop
    nop
    push ebx
    push ecx
    push edx
    push esi
    push edi
    push ebp
    push esi
    call dword ptr [esi + 060h]
    add esp, 4
    pop ebp
    pop edi
    pop esi
    pop edx
    pop ecx
    pop ebx

mix_mark_sample_inactive:
    and dword ptr [esi + 020h], 0ffff7fffh
    or dword ptr [esi + 020h], 02000h
    cmp dword ptr [_pcm_previous_sample], 0
    jne short mix_link_previous_to_next
    mov eax, dword ptr [esi + 0ech]
    mov dword ptr [ebp + 030h], eax
    jmp short mix_advance_sample
    nop
    nop
    nop

mix_link_previous_to_next:
    mov eax, dword ptr [esi + 0ech]
    mov edi, dword ptr [_pcm_previous_sample]
    mov dword ptr [edi + 0ech], eax
    jmp short mix_advance_sample
    nop
    nop
    nop

mix_loop_sample:
    mov eax, dword ptr [esi]
    mov dword ptr [esi + 4], eax
    mov edi, dword ptr [_pcm_mix_cursor]
    cmp edi, dword ptr [ebp + 04ch]
    jb near ptr mix_mix_sample

mix_check_voice_limit:
    mov eax, dword ptr [ebp + 054h]
    cmp eax, dword ptr [ebp + 014h]
    jae short mix_select_output_format
    nop
    nop
    nop
    nop
    mov dword ptr [_pcm_previous_sample], esi

mix_advance_sample:
    mov esi, dword ptr [esi + 0ech]
    db 00bh, 0f6h ; OR ESI, ESI, register-destination encoding.
    jne near ptr mix_visit_sample

mix_select_output_format:
    db 033h, 0c0h ; XOR EAX, EAX, register-destination encoding.
    test dword ptr [ebp + 010h], 08000h
    je short mix_check_output_unsigned
    nop
    nop
    nop
    nop
    or eax, 2

mix_check_output_unsigned:
    test dword ptr [ebp + 010h], 04000h
    je short mix_check_output_width
    nop
    nop
    nop
    nop
    or eax, 8

mix_check_output_width:
    cmp dword ptr [ebp + 0ch], 8
    je short mix_check_output_stereo
    and eax, 0fffffffdh
    or eax, 1

mix_check_output_stereo:
    cmp dword ptr [ebp + 8], 1
    je short mix_check_multiple_voices
    or eax, 4

mix_check_multiple_voices:
    cmp dword ptr [ebp + 054h], 1
    jbe short mix_select_output_mixer
    or eax, 010h

mix_select_output_mixer:
    mov dword ptr [_pcm_output_flags], eax
    shl eax, 2
    add eax, offset _audio_output_dispatch
    mov eax, dword ptr [eax]
    mov dword ptr [_pcm_selected_mixer], eax
    mov edi, dword ptr [ebp + 028h]
    mov esi, dword ptr [ebp + 048h]
    mov ecx, dword ptr [_pcm_mix_buffer_bytes]
    shr ecx, 2
    db 08bh, 0d1h ; MOV EDX, ECX, register-destination encoding.
    cmp dword ptr [ebp + 8], 1
    je short mix_compute_output_bytes
    shr ecx, 1

mix_compute_output_bytes:
    cmp dword ptr [ebp + 0ch], 010h
    jne short mix_check_buffer_wrap
    shl edx, 1

mix_check_buffer_wrap:
    db 08bh, 0c7h ; MOV EAX, EDI, register-destination encoding.
    db 003h, 0c2h ; ADD EAX, EDX, register-destination encoding.
    cmp eax, dword ptr [ebp + 040h]
    jb short mix_write_contiguous
    nop
    nop
    nop
    nop
    db 08bh, 0c2h ; MOV EAX, EDX, register-destination encoding.
    mov ecx, dword ptr [ebp + 040h]
    sub ecx, dword ptr [ebp + 028h]
    db 02bh, 0c1h ; SUB EAX, ECX, register-destination encoding.
    push eax
    cmp dword ptr [ebp + 0ch], 8
    je short mix_scale_first_channels
    shr ecx, 1

mix_scale_first_channels:
    cmp dword ptr [ebp + 8], 1
    je short mix_write_first_part
    shr ecx, 1

mix_write_first_part:
    call dword ptr [_pcm_selected_mixer]
    pop ecx
    mov edi, dword ptr [ebp + 03ch]
    db 00bh, 0c9h ; OR ECX, ECX, register-destination encoding.
    je short mix_save_output_cursor
    cmp dword ptr [ebp + 0ch], 8
    je short mix_scale_second_channels
    shr ecx, 1

mix_scale_second_channels:
    cmp dword ptr [ebp + 8], 1
    je short mix_write_second_part
    shr ecx, 1

mix_write_second_part:
    call dword ptr [_pcm_selected_mixer]
    jmp short mix_save_output_cursor

mix_write_contiguous:
    call dword ptr [_pcm_selected_mixer]

mix_save_output_cursor:
    mov dword ptr [ebp + 028h], edi
    cmp dword ptr [ebp + 054h], 0
    jne short mix_return
    mov eax, dword ptr [ebp + 03ch]
    add eax, dword ptr [ebp + 01ch]
    add eax, dword ptr [ebp + 02ch]
    cmp eax, dword ptr [ebp + 040h]
    jb short mix_save_silent_cursor
    nop
    nop
    nop
    nop
    sub eax, dword ptr [ebp + 044h]

mix_save_silent_cursor:
    mov dword ptr [ebp + 028h], eax

mix_return:
    pop ebp
    pop edi
    pop esi
    pop edx
    pop ecx
    pop ebx
    pop ebp
    ret
