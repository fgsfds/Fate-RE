extern const volatile unsigned char dos_extender_type, extender_subtype;
extern volatile unsigned long minimum_heap_growth;
extern unsigned long available_at_break(void);
#pragma aux available_at_break "free_space_at_break_" modify exact [eax];
extern void save_request(unsigned long *);
#pragma aux save_request = parm [ebx] modify exact [];
extern unsigned long *incoming_request(void);
#pragma aux incoming_request = value [eax] modify exact [];
extern unsigned long *current_request(void);
#pragma aux current_request = value [ebx] modify exact [];
extern unsigned long in_edx(unsigned long);
#pragma aux in_edx = parm [edx] value [edx] modify exact [];
extern unsigned long in_esi(unsigned long);
#pragma aux in_esi = parm [esi] value [esi] modify exact [];
/* Bind the byte operations to the live size register. */
extern unsigned long current_edx(void);
#pragma aux current_edx = value [edx] modify exact [];
extern unsigned char byte_from_dl(void);
#pragma aux byte_from_dl = value [dl] modify exact [];
extern unsigned char byte_in_dl(unsigned char);
#pragma aux byte_in_dl = parm [dl] value [dl] modify exact [];
extern unsigned char byte_from_dh(void);
#pragma aux byte_from_dh = value [dh] modify exact [];
extern unsigned char byte_in_dh(unsigned char);
#pragma aux byte_in_dh = parm [dh] value [dh] modify exact [];
extern unsigned result_from_al(unsigned char);
#pragma aux result_from_al = parm [al] value [eax] modify exact [];

int round_heap_request(unsigned long *size);
#pragma aux round_heap_request modify exact [eax];
int round_heap_request(unsigned long *size)
{
    unsigned long rounded, minimum;
    save_request(size);

    in_edx(*incoming_request() + 3);
    byte_in_dl(byte_from_dl() & 0xfc);
    rounded = current_edx();
    if (rounded)
        goto check_extender;
failed:
    return 0;

check_extender:
    if ((dos_extender_type == 1 && extender_subtype == 0) || dos_extender_type == 9)
        rounded = in_edx(rounded + 8);
    else
        rounded = in_edx(rounded - available_at_break());

    *current_request() = rounded;
    rounded += 60;
    if (rounded < *(volatile unsigned long *)current_request())
        goto failed;
    minimum = in_esi(minimum_heap_growth);
    if (rounded < minimum) {
        in_edx(minimum);
        byte_in_dl(byte_from_dl() & 0xfe);
        rounded = current_edx();
    }

    *current_request() = rounded;
    rounded = in_edx(rounded + 4095);
    if (rounded < *(volatile unsigned long *)current_request())
        goto failed;
    byte_in_dh(byte_from_dh() & 0xf0);
    byte_in_dl(0);
    rounded = current_edx();
    *current_request() = rounded;
    return result_from_al(rounded != 0) & 0xff;

}

/* The optional near-heap expansion hook reports failure. */
int request_more_heap(void)
{
    return 0;
}
