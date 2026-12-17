/* Legacy radix conversions use a stack buffer for reversed digits. */
extern const char format_digits[], integer_digits[];

/* The entry registers hold the output in EDX and the radix in EBX. */
extern void begin_format_digits(void);
#pragma aux begin_format_digits = "push ebp" "sub esp,28h" "push edx" \
    "mov ebp,ebx" \
    modify exact [ecx esi];
/* Bind the output after the frame setup so Watcom emits MOV ESI,EDX. */
extern void output_in_esi(char *);
#pragma aux output_in_esi = parm [esi] modify exact [];
/* Set DL before initializing the reversed-digit stack buffer. */
extern void set_low_byte(unsigned char);
#pragma aux set_low_byte = parm [dl] modify exact [];
extern void init_format_buffer(void);
#pragma aux init_format_buffer = "lea ecx,[esp+5]" "mov [esp+4],dl" modify exact [ecx];
extern void begin_ultoa_digits(void);
#pragma aux begin_ultoa_digits = "push ebp" "sub esp,28h" "mov ebp,edx" \
    modify exact [ecx esi];

/* Watcom's unsigned remainder uses DIV, leaving the quotient in EAX.
 * The two variants reuse the frame slot differently. The lookup tables
 * reside in CS, so their byte loads retain the segment override. */
/* Bind the radix after frame setup to preserve the original register order. */
extern void radix_in_edi(unsigned);
#pragma aux radix_in_edi = parm [edi] modify exact [];
extern void init_ultoa_buffer(void);
#pragma aux init_ultoa_buffer = "lea ecx,[esp+1]" "mov [esp],dl" modify exact [ecx];
extern unsigned *prepare_format_divisor(void);
#pragma aux prepare_format_divisor = "lea ebx,[esp+28h]" "mov [esp+28h],ebp" value [ebx] modify exact [ebx];
extern char format_digit_at(void);
#pragma aux format_digit_at = "mov edx,[esp+28h]" "mov dl,cs:[edx+format_digits]" value [dl] modify exact [edx];
extern unsigned *prepare_ultoa_divisor(void);
#pragma aux prepare_ultoa_divisor = "lea ebx,[esp+24h]" "mov [esp+24h],edi" value [ebx] modify exact [ebx];
extern char ultoa_digit_at(unsigned);
#pragma aux ultoa_digit_at = "mov al,cs:[edx+integer_digits]" parm [edx] value [al] modify exact [eax];
extern void read_saved_quotient(void);
#pragma aux read_saved_quotient = "mov eax,[esp+24h]" modify exact [eax];
extern unsigned long quotient(void);
#pragma aux quotient = value [eax] modify exact [];

extern char *digit_slot(void);
#pragma aux digit_slot = value [ecx] modify exact [];
extern char *output_slot(void);
#pragma aux output_slot = value [esi] modify exact [];
/* These bindings expose the live digit and output pointers to C. */
extern void set_output_slot(char *);
#pragma aux set_output_slot = parm [esi] modify exact [];
extern void set_digit_slot(char *);
#pragma aux set_digit_slot = parm [ecx] modify exact [];
extern char byte_in_al(char);
#pragma aux byte_in_al = parm [al] value [al] modify exact [];

extern char *finish_format_digits(void);
#pragma aux finish_format_digits = "mov eax,[esp]" "add esp,2ch" "pop ebp" value [eax] modify exact [eax];
extern char *ultoa_output_start(void);
#pragma aux ultoa_output_start = value [ebp] modify exact [];
extern char *finish_ultoa_digits(char *);
#pragma aux finish_ultoa_digits = "add esp,28h" "pop ebp" parm [eax] value [eax] modify exact [];

char *format_unsigned(unsigned long, char *, unsigned);
#pragma aux format_unsigned modify exact [eax ebx edx];
char *format_unsigned(unsigned long number, char *out, unsigned radix)
{
    char digit;

    begin_format_digits();
    output_in_esi(out);
    set_low_byte(0);
    init_format_buffer();
    do {
        unsigned *divisor = prepare_format_divisor();
        unsigned remainder = quotient() % *divisor;
        *divisor = remainder;
        *digit_slot() = format_digit_at();
        set_digit_slot(digit_slot() + 1);
    } while (quotient());
    do {
        set_digit_slot(digit_slot() - 1);
        digit = byte_in_al(*digit_slot());
        *output_slot() = digit;
        set_output_slot(output_slot() + 1);
    } while (digit);
    return finish_format_digits();
}

char *ultoa(unsigned long, char *, unsigned);
#pragma aux ultoa modify exact [eax ebx edx];
char *ultoa(unsigned long number, char *out, unsigned radix)
{
    char digit;

    begin_ultoa_digits();
    radix_in_edi(radix);
    output_in_esi(out);
    set_low_byte(0);
    init_ultoa_buffer();
    do {
        unsigned *divisor = prepare_ultoa_divisor();
        unsigned remainder = quotient() % *divisor;
        *divisor = quotient();
        *digit_slot() = ultoa_digit_at(remainder);
        read_saved_quotient();
        set_digit_slot(digit_slot() + 1);
    } while (quotient());
    do {
        set_digit_slot(digit_slot() - 1);
        digit = byte_in_al(*digit_slot());
        *output_slot() = digit;
        set_output_slot(output_slot() + 1);
    } while (digit);
    return finish_ultoa_digits(ultoa_output_start());
}
