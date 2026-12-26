/* Write pairs in EAX and EDX. The old Watcom library tests CL with CMP,
 * where a C condition would generate the shorter TEST. WCC386 preserves
 * ECX. The two explicit stack operations retain the original result. */
extern void require_copy_byte(void);
#pragma aux require_copy_byte = "cmp cl,0" "db 74h,11h" /* marker-rel8 +1,+2 */ modify exact [];
extern void repeat_copy_pair(void);
#pragma aux repeat_copy_pair = "cmp cl,0" "db 75h,0e6h" /* marker-rel8 -2,-1 */ modify exact [];

extern unsigned long copy_from_ax(void);
#pragma aux copy_from_ax = value [eax] modify exact [];
extern unsigned long copy_from_dx(void);
#pragma aux copy_from_dx = value [edx] modify exact [];
extern void copy_in_ax(unsigned long);
#pragma aux copy_in_ax = parm [eax] modify exact [];
extern void copy_in_dx(unsigned long);
#pragma aux copy_in_dx = parm [edx] modify exact [];
extern unsigned char copy_in_cl(unsigned char);
#pragma aux copy_in_cl = parm [cl] value [cl] modify exact [];
extern unsigned char copy_from_cl(void);
#pragma aux copy_from_cl = value [cl] modify exact [];
extern void save_destination(char *, const char *);
#pragma aux save_destination = "push eax" parm [eax] [edx] modify exact [];
extern char *restore_destination(void);
#pragma aux restore_destination = "pop eax" value [eax] modify exact [eax];

char *strcpy(char *dest, const char *src)
{
    save_destination(dest, src);
    copy_in_cl(*(const volatile unsigned char *)copy_from_dx());
    *(volatile unsigned char *)copy_from_ax() = copy_from_cl();
    require_copy_byte();
    copy_in_cl(*(const volatile unsigned char *)(copy_from_dx() + 1));
    copy_in_dx(copy_from_dx() + 2);
    *(volatile unsigned char *)(copy_from_ax() + 1) = copy_from_cl();
    copy_in_ax(copy_from_ax() + 2);
    repeat_copy_pair();
    return restore_destination();
}
