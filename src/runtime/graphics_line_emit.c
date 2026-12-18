/* Emit the rotate and conditional jump opcodes into the line fragment. */
unsigned char *emit_line_opcodes(unsigned char *p);
#pragma aux emit_line_opcodes parm [ebx] value [ebx] modify exact [ebx eax];
unsigned char *emit_line_opcodes(unsigned char *p)
{
    *p++ = 0xd1;
    *p++ = 0xc3;
    *p++ = 0x73;
    return p;
}
