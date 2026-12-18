/* Calculate the last row preceding the exclusive row limit. */
extern unsigned end_row(void);
#pragma aux end_row = "" value [ebx] modify exact [];
extern void set_limit(unsigned);
#pragma aux set_limit = "" parm [eax] modify exact [eax];
void presentation_row_limit(void);
#pragma aux presentation_row_limit aborts modify exact [eax];
void presentation_row_limit(void)
{
    set_limit(end_row() - 1);
}
