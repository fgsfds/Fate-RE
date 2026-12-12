; Final movement arguments after pushing the clip type and one distance.
; The X displacement is at local offset 4 plus the two pending dwords.
; The full Watcom object schedules these two independent moves in reverse.
BITS 32
sequence_start_retained_355:
    mov edx,[esp+4+2*4]
    mov eax,ebp
