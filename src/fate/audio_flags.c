extern unsigned long audio_flag_a, audio_flag_b;

int get_audio_flag_a(void)
{
    return audio_flag_a == 1;
}

int get_audio_flag_b(void)
{
    return audio_flag_b == 1;
}

/* Keep the zero-case store in EBX, as in the original Watcom output. */
extern unsigned long audio_flag_store_value(unsigned long);
#pragma aux audio_flag_store_value = parm [ebx] value [ebx] modify exact [];

void set_audio_flag_a(unsigned long flag)
{
    switch (flag) {
    case 0:
        audio_flag_a = audio_flag_store_value(0);
        break;
    case 1:
        audio_flag_a = flag;
        break;
    }
}

void set_audio_flag_b(unsigned long flag)
{
    switch (flag) {
    case 0:
        audio_flag_b = audio_flag_store_value(0);
        break;
    case 1:
        audio_flag_b = flag;
        break;
    }
}
