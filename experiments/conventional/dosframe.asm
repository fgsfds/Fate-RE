; Load and save DOS register frames, then dispatch through three-byte interrupt slots.
.386
.model flat
_TEXT segment word public use32 'CODE'
public __int386x_, _DoINTR_
STORE_SEGMENT macro dest, selector
    mov word ptr dest, selector
endm
VECTOR_INDEX macro
    and eax, 0ffh
endm
__int386x_:
include dosframe.inc

; Each target is three bytes. INT 3 has a single-byte encoding, so it needs a NOP.
emit_four macro base_no
    int base_no
    ret
    int base_no + 1
    ret
    int base_no + 2
    ret
    if base_no eq 0
        int 3
        nop
    else
        int base_no + 3
    endif
    ret
endm

emit_row macro base_no
    emit_four base_no
    emit_four base_no + 4
    emit_four base_no + 8
    emit_four base_no + 12
endm

interrupt_vectors:
    emit_row 00h
    emit_row 010h
    emit_row 020h
    emit_row 030h
    emit_row 040h
    emit_row 050h
    emit_row 060h
    emit_row 070h
    emit_row 080h
    emit_row 090h
    emit_row 0a0h
    emit_row 0b0h
    emit_row 0c0h
    emit_row 0d0h
    emit_row 0e0h
    emit_row 0f0h
_TEXT ends
end
