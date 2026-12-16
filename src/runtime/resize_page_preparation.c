extern volatile unsigned char dos_extender_type, extender_subtype;
extern unsigned stack_request(void);
#pragma aux stack_request = "mov ebx,[esp]" value [ebx] modify exact [ebx];
extern unsigned bx_value(void);
#pragma aux bx_value = value [ebx] modify exact [];
extern void in_bx(unsigned);
#pragma aux in_bx = parm [ebx] modify exact [];
extern unsigned char type_in_dl(unsigned char);
#pragma aux type_in_dl = parm [dl] value [dl] modify exact [];
extern unsigned char dl_value(void);
#pragma aux dl_value = value [dl] modify exact [];
extern void shift_pages(void);
#pragma aux shift_pages = "shl ebx,8" modify exact [ebx];
extern void load_selector(void);
#pragma aux load_selector = 0x8c 0xd8 0x8e 0xc0 modify exact [eax];
extern void resume_resize(void);
#pragma aux resume_resize modify exact [] aborts;

void prepare_resize_pages(void);
#pragma aux prepare_resize_pages modify exact [ebx edx] aborts;
void prepare_resize_pages(void)
{
    stack_request();
    in_bx(bx_value() + 0xfff);
    in_bx(bx_value() >> 12);
    if (!bx_value()) in_bx(0xfffff);
    if (type_in_dl(dos_extender_type) == 1 && dl_value() == extender_subtype)
        in_bx(bx_value() << 8);
    load_selector();
    resume_resize();
}



