char *strncpy(char *dst, const char *src, unsigned size)
{
    char *result = dst;
    goto check_count;
    do {
        char ch = *src;
        if (!ch)
            break;
        ++src;
        --size;
        *dst++ = ch;
check_count:
        ;
    } while (size);
    while (size) {
        --size;
        *dst++ = 0;
    }
    return result;
}

extern void format_unsigned(unsigned long, char *, unsigned);
#pragma aux format_unsigned modify exact [eax edx ebx];
char *format_integer(long number, char *dst, unsigned radix)
{
    char *result = dst;
    if (radix == 10 && number < 0) {
        number = (long)(-(unsigned long)number);
        *dst++ = '-';
    }
    format_unsigned(number, dst, radix);
    return result;
}

/* Match the original low/high register bytes and zero-extended subtraction. */
extern unsigned char load_left_byte(unsigned char);
#pragma aux load_left_byte = parm [cl] value [cl] modify exact [];
extern unsigned char load_right_byte(unsigned char);
#pragma aux load_right_byte = parm [ch] value [ch] modify exact [];

extern int widen_left_byte(int);
#pragma aux widen_left_byte = parm [ebx] value [ebx] modify exact [];
extern int widen_right_byte(int);
#pragma aux widen_right_byte = parm [eax] value [eax] modify exact [];

int strncmp(const char *left, const char *right, unsigned count)
{
    for (;;) {
        unsigned char a, b;
        if (!count)
            return 0;
        a = load_left_byte(*left);
        b = load_right_byte(*right);
        if (a != b)
            return widen_left_byte(a) - widen_right_byte(b);
        /* The original reloads the terminator from the left string. */
        if (!*(const volatile char *)left)
            return 0;
        ++left;
        ++right;
        --count;
    }
}

/* Watcom expands this intrinsic; selected scan and copy spans are verified separately. */
extern char *strcat(char *, const char *);
#pragma intrinsic(strcat);
extern void concat_dest_in_edi(char *);
#pragma aux concat_dest_in_edi = parm [edi] modify exact [];
char *runtime_strcat(char *, const char *);
#pragma aux runtime_strcat "strcat_" modify exact [eax];
char *runtime_strcat(char *destination, const char *source)
{
    concat_dest_in_edi(destination);
    return strcat(destination, source);
}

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
extern void save_copy_registers(void);
#pragma aux save_copy_registers = "push ecx" "push eax" modify exact [];
extern void require_copy_byte(void);
#pragma aux require_copy_byte = "cmp cl,0" "db 74h,11h" /* marker-rel8 +1,+2 */ modify exact [];
extern void repeat_copy_pair(void);
#pragma aux repeat_copy_pair = "cmp cl,0" "db 75h,0e6h" /* marker-rel8 -2,-1 */ modify exact [];

extern void restore_copy_registers(void);
#pragma aux restore_copy_registers = "pop eax" "pop ecx" modify exact [eax ecx];

/* Copy two bytes per iteration. The original epilogue restores EAX and ECX. */
void copy_string_pair(void);
#pragma aux copy_string_pair modify exact [eax edx ecx];
void copy_string_pair(void)
{
    save_copy_registers();
    copy_in_cl(*(const volatile unsigned char *)copy_from_dx());
    *(volatile unsigned char *)copy_from_ax() = copy_from_cl();
    require_copy_byte();
    copy_in_cl(*(const volatile unsigned char *)(copy_from_dx() + 1));
    copy_in_dx(copy_from_dx() + 2);
    *(volatile unsigned char *)(copy_from_ax() + 1) = copy_from_cl();
    copy_in_ax(copy_from_ax() + 2);
    repeat_copy_pair();
    restore_copy_registers();
}
