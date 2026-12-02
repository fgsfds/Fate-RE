/* Draw the interface panels and diagnostics on the ordinary single-view path. */
#pragma pack(push,1)
typedef struct {
    short value;
} PackedHudMode;
#pragma pack(pop)

typedef char hud_mode_size[sizeof(PackedHudMode)==2 ? 1 : -1];

extern volatile unsigned char gameplay_hud_key, gameplay_hud_keys[256];
extern volatile unsigned char gameplay_hud_cursor_mode;
extern volatile PackedHudMode gameplay_hud_status_mode;
extern volatile long gameplay_hud_cachecount;
extern volatile long gameplay_hud_window_left, gameplay_hud_window_top;
extern volatile long gameplay_hud_window_right, gameplay_hud_window_bottom;
extern const char gameplay_hud_error_buffer[];

extern void draw_inventory_panel(void);
#pragma aux draw_inventory_panel modify exact [eax];
extern void draw_status_panel(void);
#pragma aux draw_status_panel modify exact [eax];
extern void draw_screen_text(long,long,long,long,const char *,int);
#pragma aux draw_screen_text parm routine [eax] [edx] [ebx] [ecx] [] modify exact [eax ebx ecx edx];
extern void rotatesprite(long,long,long,long,long,long,long,long,long,long,long,long);
#pragma aux rotatesprite parm routine [eax] [edx] [ebx] [ecx] [] modify exact [eax ebx ecx edx];

/* Register identities for the live scan code, clip dwords and zero stores. */
extern unsigned long hud_eax(unsigned long);
#pragma aux hud_eax = "" parm [eax] value [eax] modify exact [];
extern long hud_edx(long);
#pragma aux hud_edx = "" parm [edx] value [edx] modify exact [];
extern long hud_ebx(long);
#pragma aux hud_ebx = "" parm [ebx] value [ebx] modify exact [];
extern long hud_ecx(long);
#pragma aux hud_ecx = "" parm [ecx] value [ecx] modify exact [];
extern unsigned char hud_ch(unsigned char);
#pragma aux hud_ch = "" parm [ch] value [ch] modify exact [];

void render_gameplay_hud(void);
#pragma aux render_gameplay_hud modify exact [eax ebx ecx edx];
void render_gameplay_hud(void)
{
    unsigned long key=hud_eax(gameplay_hud_key);
    if (gameplay_hud_keys[key]>0) {
        gameplay_hud_keys[key]=hud_ch(0);
        gameplay_hud_cursor_mode=(unsigned char)~gameplay_hud_cursor_mode;
    }

    if (gameplay_hud_cursor_mode!=0)
        draw_inventory_panel();
    if (gameplay_hud_status_mode.value!=0)
        draw_status_panel();

    draw_screen_text(0,100,31,-1,gameplay_hud_error_buffer,1);
    if (gameplay_hud_cachecount!=0) {
        /* Each read sees the live clipping bounds after the text call. */
        long bottom=gameplay_hud_window_bottom;
        long right=(long)hud_eax((unsigned long)gameplay_hud_window_right);
        long top=hud_edx(gameplay_hud_window_top);
        long left=hud_ebx(gameplay_hud_window_left);
        rotatesprite(304L<<16,16L<<16,0x8000,0,0x35d,0,0,2,left,top,right,bottom);
        gameplay_hud_cachecount=hud_ecx(0);
    }
}
