/* Scale the scroll count to the graphics text cell dimensions. */
typedef long S32;
extern short pixel_height, pixel_width, text_rows, text_columns;
extern S32 scroll_height(S32);
#pragma aux scroll_height = "" parm [ebx] value [ebx] modify exact [];
extern void scroll_width(S32);
#pragma aux scroll_width = "" parm [eax] modify exact [];
extern void scroll_scaled_count(S32);
#pragma aux scroll_scaled_count = "" parm [esi] modify exact [];
/* Watcom emits a longer sign extension for C division; the target uses CDQ. */
extern void scroll_eax_arg(S32);
#pragma aux scroll_eax_arg = "" parm [eax] modify exact [];
extern S32 scroll_eax_value(void);
#pragma aux scroll_eax_value = "" value [eax] modify exact [];
extern S32 scroll_divide_b(S32, S32);
#pragma aux scroll_divide_b = "cdq" "idiv ebx" parm [eax] [ebx] value [eax] modify exact [eax edx];
extern S32 scroll_divide_c(S32, S32);
#pragma aux scroll_divide_c = "cdq" "idiv ecx" parm [eax] [ecx] value [eax] modify exact [eax edx];
void scroll_height_size(void);
#pragma aux scroll_height_size modify exact [eax ebx edx] aborts;
void scroll_height_size(void)
{
    scroll_eax_arg((S32)pixel_height);
    scroll_height(scroll_divide_b(scroll_eax_value(), (S32)text_rows));
}
void scroll_width_size(void);
#pragma aux scroll_width_size modify exact [eax ecx edx] aborts;
void scroll_width_size(void)
{
    scroll_eax_arg((S32)pixel_width);
    scroll_width(scroll_divide_c(scroll_eax_value(), (S32)text_columns));
}
void scroll_scale_count(S32 count, S32 height);
#pragma aux scroll_scale_count parm [esi] [ebx] modify exact [esi] aborts;
void scroll_scale_count(S32 count, S32 height)
{
    scroll_scaled_count(count * height);
}
