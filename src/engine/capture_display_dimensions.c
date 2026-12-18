/* Load the display dimensions for the planar capture path. */
extern unsigned long presentation_width, presentation_height;
extern unsigned long dimension_in_eax(unsigned long);
#pragma aux dimension_in_eax = "" parm [eax] value [eax] modify exact [];
extern unsigned long dimension_in_edi(unsigned long);
#pragma aux dimension_in_edi = "" parm [edi] value [edi] modify exact [];
void capture_display_dimensions(void);
#pragma aux capture_display_dimensions aborts modify exact [eax edi];
void capture_display_dimensions(void) {
    dimension_in_eax(presentation_width);
    dimension_in_edi(presentation_height);
}
