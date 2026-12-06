unsigned short current_x87_status_word(void);
#pragma aux current_x87_status_word = "db 3eh,66h,8bh,45h,04h" value [ax] modify exact [];

void store_control_word_es_esi(unsigned short value);
#pragma aux store_control_word_es_esi = "db 26h,66h,89h,06h" parm [ax] modify exact [];

extern void decode_next(void);
#pragma aux decode_next "decode_next" aborts;

void fnstsw_m16(void)
{
    unsigned short status = current_x87_status_word();
    store_control_word_es_esi(status);
    decode_next();
}
