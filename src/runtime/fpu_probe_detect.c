/* The callback returns its detected type in AL. The probe keeps it in DL. */
extern unsigned char initialize_callbacks(void);
#pragma aux initialize_callbacks "init_fpu_callbacks_" value [al] modify exact [eax];

unsigned char choose_fpu_probe_type(unsigned status);
#pragma aux choose_fpu_probe_type parm [eax] value [dl] modify exact [eax];

unsigned char choose_fpu_probe_type(unsigned status)
{
    unsigned char type = 0;
    if ((unsigned char)status == 3)
        type = initialize_callbacks();
    return type;
}
