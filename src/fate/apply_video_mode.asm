; Watcom alignment before the video switch tables.
BITS 32
ORG 0x370ec
    db 0x8b, 0xc0 ; mov eax,eax
