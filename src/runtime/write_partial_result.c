/* Record the completed byte count after a partial DOS write. */
extern unsigned frame_base(void), dx(void);
#pragma aux frame_base = value [ebp] modify exact [];
#pragma aux dx = value [edx] modify exact [];
extern void set_errno(int);
#pragma aux set_errno modify exact [eax];
void record_partial_write(void);
#pragma aux record_partial_write modify exact [eax] aborts;
void record_partial_write(void)
{
    set_errno(12);
    ((volatile unsigned *)frame_base())[-9] = dx();
}

extern void result_in_edx(unsigned);
#pragma aux result_in_edx = parm [edx] modify exact [edx];
void save_binary_result(unsigned result);
#pragma aux save_binary_result parm [eax] modify exact [edx] aborts;
void save_binary_result(unsigned result)
{
    result_in_edx(result);
    ((volatile unsigned *)frame_base())[-4] = result;
}

extern void result_in_esi(unsigned);
#pragma aux result_in_esi = parm [esi] modify exact [esi];
void save_text_result(unsigned result);
#pragma aux save_text_result parm [eax] modify exact [esi] aborts;
void save_text_result(unsigned result)
{
    result_in_esi(result);
    ((volatile unsigned *)frame_base())[-4] = result;
}
