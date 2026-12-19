/* Load the four word arguments expected by DPMI region services. */
extern unsigned short *region_frame(void);
#pragma aux region_frame = "" value [ebp] modify exact [];
extern void region_cx(unsigned short);
extern void region_bx(unsigned short);
extern void region_di(unsigned short);
extern void region_si(unsigned short);
#pragma aux region_cx = "" parm [cx] modify exact [ecx];
#pragma aux region_bx = "" parm [bx] modify exact [ebx];
#pragma aux region_di = "" parm [di] modify exact [edi];
#pragma aux region_si = "" parm [si] modify exact [esi];
void load_region_words(void);
#pragma aux load_region_words modify exact [ecx ebx edi esi];
void load_region_words(void)
{
    unsigned short *frame = region_frame();
    region_cx(frame[4]);
    region_bx(frame[5]);
    region_di(frame[6]);
    region_si(frame[7]);
}
