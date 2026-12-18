/* Count the inclusive text window height. */
extern unsigned short text_window_bottom,text_window_top;
extern unsigned short dx_value(void);
#pragma aux dx_value = "" value [dx] modify exact [];
extern unsigned edx_value(void);
#pragma aux edx_value = "" value [edx] modify exact [];
extern void set_dx(unsigned short),set_edx(unsigned);
#pragma aux set_dx = "" parm [dx] modify exact [edx];
#pragma aux set_edx = "" parm [edx] modify exact [edx];
void scroll_count(void);
#pragma aux scroll_count aborts modify exact [edx];
void scroll_count(void) { set_dx(text_window_bottom); set_dx(dx_value()-text_window_top); set_edx(edx_value()+1); }
