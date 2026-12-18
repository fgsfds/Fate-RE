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

/* Append a computed byte to the line fragment. */
unsigned char *emit_line_byte(unsigned char *p, unsigned char value);
#pragma aux emit_line_byte parm [ebx] [eax] value [ebx] modify exact [ebx eax];
unsigned char *emit_line_byte(unsigned char *p, unsigned char value)
{
    *p++ = value;
    return p;
}

/* Emit the opcode and ModR/M byte before the line displacement. */
unsigned char *emit_line_sub_prefix(unsigned char *p);
#pragma aux emit_line_sub_prefix parm [ebx] value [ebx] modify exact [ebx eax];
unsigned char *emit_line_sub_prefix(unsigned char *p)
{
    *p++ = 0x81;
    *p++ = 0xee;
    return p;
}

/* Emit the opcode and ModR/M byte before the line displacement. */
unsigned char *emit_line_add_prefix(unsigned char *p);
#pragma aux emit_line_add_prefix parm [ebx] value [ebx] modify exact [ebx eax];
unsigned char *emit_line_add_prefix(unsigned char *p)
{
    *p++ = 0x81;
    *p++ = 0xc6;
    return p;
}
