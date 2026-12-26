; Fill memory, flush streams, format strings and handle console text.
BITS 32
ORG 0x62dce


    times 14 db 0    ; toupper is placed here from C.

toupper_padding:
    times 4 db 0

%include "src/runtime/rtfill.inc"

    times 52 db 0    ; flushall and flush_matching_streams are placed here from C.

    times 40 db 0    ; vsprintf and its callback are placed here from C.

    times 29 db 0    ; getch is supplied by C.

    times 31 db 0    ; strupr is placed here from C.

    times 194 db 0    ; strstr is supplied by C.

    times 149 db 0    ; strtok is supplied by C.
