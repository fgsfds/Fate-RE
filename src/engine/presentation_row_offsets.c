/* Load the row offsets and calculate the source and destination for a copy. */
extern unsigned row_offset[], source_rows[];
extern unsigned row_index(void);
#pragma aux row_index = "" value [edx] modify exact [];
extern void set_row_offset(unsigned);
#pragma aux set_row_offset = "" parm [ecx] modify exact [ecx];
extern void set_row_source(unsigned);
#pragma aux set_row_source = "" parm [esi] modify exact [esi];
void presentation_row_load(void);
#pragma aux presentation_row_load aborts modify exact [ecx esi];
void presentation_row_load(void)
{
    set_row_offset(row_offset[row_index()]);
    set_row_source(source_rows[row_index()]);
}

extern unsigned row_base(void);
#pragma aux row_base = "" value [ebp] modify exact [];
extern unsigned current_source(void);
#pragma aux current_source = "" value [esi] modify exact [];
extern unsigned remaining_width(void);
#pragma aux remaining_width = "" value [ecx] modify exact [];
extern unsigned current_dest(void);
#pragma aux current_dest = "" value [edi] modify exact [];
extern void set_width(unsigned);
#pragma aux set_width = "" parm [ecx] modify exact [ecx];
extern void set_dest(unsigned);
#pragma aux set_dest = "" parm [edi] modify exact [edi];
void presentation_row_offsets(void);
#pragma aux presentation_row_offsets aborts modify exact [ecx esi edi];
void presentation_row_offsets(void)
{
    set_width(remaining_width() - current_source());
    set_dest(current_dest() + row_base());
    set_row_source(row_base());
}

extern unsigned row_index_b(void);
#pragma aux row_index_b = "" value [ebx] modify exact [];
void presentation_row_load_b(void);
#pragma aux presentation_row_load_b aborts modify exact [ecx esi];
void presentation_row_load_b(void)
{
    set_row_offset(row_offset[row_index_b()]);
    set_row_source(source_rows[row_index_b()]);
}
