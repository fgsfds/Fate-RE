/* Check file access with the DOS 43h attribute service. */
extern int dosret0(int code, int flag);
#pragma aux dosret0 parm [eax] [edx] value [eax] modify exact [eax];

/* These stages share the caller's frame. EAX enters with the filename and
 * EDX with the mode; the final stage returns the translated errno. */
void access(void);
#pragma aux access aborts;
void access_translate(void);
#pragma aux access_translate aborts;

extern void save_access_registers(void);
#pragma aux save_access_registers = "push ebx" "push ecx" modify exact [];

/* DOS 43h returns the attribute word in CX and sets carry on error. */
extern void dos_get_attributes(void);
#pragma aux dos_get_attributes = "int 21h" "db 72h, 0fh" /* marker-rel8 +4,+5 */ modify exact [eax ecx];

extern void check_write_mode(void);
#pragma aux check_write_mode = "test bl,2" "db 74h, 0ah" /* marker-rel8 +3,+4 */ modify exact [];

extern void check_readonly(void);
#pragma aux check_readonly = "test cl,1" "db 74h, 05h" /* marker-rel8 +2,+3 */ modify exact [];

extern unsigned char access_ah(unsigned char);
#pragma aux access_ah = "" parm [ah] value [ah] modify exact [];
extern void access_carry(void);
#pragma aux access_carry = "stc" modify exact [];
extern void deny_access(void);
#pragma aux deny_access = "mov al,0" modify exact [eax];

extern unsigned short access_ax_word(void);
#pragma aux access_ax_word = value [ax] modify exact [];
extern unsigned short access_cx_word(unsigned short);
#pragma aux access_cx_word = "" parm [cx] value [cx] modify exact [];
extern void translate_carry(void);
#pragma aux translate_carry = "sbb ecx,ecx" modify exact [ecx];


extern void restore_access_registers(void);
#pragma aux restore_access_registers = "pop ecx" "pop ebx" "ret" modify exact [];

extern unsigned long from_cx(void);
#pragma aux from_cx = value [ecx] modify exact [];
extern unsigned long from_ax(void);
#pragma aux from_ax = value [eax] modify exact [];
extern void in_ax(unsigned long);
#pragma aux in_ax = parm [eax] modify exact [];
extern unsigned long from_bx(void);
#pragma aux from_bx = value [ebx] modify exact [];
extern void in_bx(unsigned long);
#pragma aux in_bx = parm [ebx] modify exact [];
extern unsigned long from_dx(void);
#pragma aux from_dx = value [edx] modify exact [];
extern void in_dx(unsigned long);
#pragma aux in_dx = parm [edx] modify exact [];

void access(void)
{
    save_access_registers();
    in_bx(from_dx());
    in_dx(from_ax());
    in_ax(0);
    access_ah(0x43);
    dos_get_attributes();
    check_write_mode();
    check_readonly();
    deny_access();
    access_ah(6);
    access_carry();
}

/* Conservative clobbers keep the compiler from coalescing the result copies. */
extern void copy_to_ax(unsigned long);
#pragma aux copy_to_ax = "" parm [eax] modify exact [ecx];
extern void copy_to_bx(unsigned long);
#pragma aux copy_to_bx = "" parm [ebx] modify exact [ebx];
void access_translate(void)
{
    translate_carry();
    access_cx_word(access_ax_word());
    copy_to_ax(from_cx());
    copy_to_bx(from_ax());
    in_dx(from_ax());
    in_bx(from_bx() & 0xffffUL);
    in_dx(from_dx() >> 16);
    in_ax(from_bx());
    dosret0(from_ax(), from_dx());
    restore_access_registers();
}
