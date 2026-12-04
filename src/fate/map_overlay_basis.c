typedef unsigned long Dword;

typedef struct {
    Dword zoom, camera_y, camera_x;
    Dword scratch10[6], item_index, scratch2c[11], wall_end, scratch5c[6], sector_index, scratch78[2];
    Dword y_basis0, y_basis1, x_basis0, x_basis1;
    Dword second_y, second_x, scratch98, first_x, first_y, paired_wall, delta_y;
    unsigned char color;
} OverlayProjectionFrame;

extern Dword from_eax(void);
#pragma aux from_eax = "" value [eax] modify exact [];
extern Dword from_ebx(void);
#pragma aux from_ebx = "" value [ebx] modify exact [];
extern Dword from_edx(void);
#pragma aux from_edx = "" value [edx] modify exact [];

extern void eax(Dword);
#pragma aux eax = parm [eax] modify exact [];
extern void ebx(Dword);
#pragma aux ebx = parm [ebx] modify exact [];
extern void edx(Dword);
#pragma aux edx = parm [edx] modify exact [];

extern short from_cx(void);
#pragma aux from_cx = "" value [cx] modify exact [];
extern const volatile short sintable[];
extern const volatile Dword overlay_aspect_scale;

/* These slices use the caller frame after its four argument pushes. */
void overlay_basis_xy(volatile OverlayProjectionFrame);
#pragma aux overlay_basis_xy modify exact [eax ebx edx];
void overlay_basis_xy(volatile OverlayProjectionFrame frame)
{
    eax((long)from_cx());
    edx(from_eax());
    edx(0UL - from_edx());
    edx(from_edx() & 2047);
    edx(sintable[from_edx()]);
    ebx(from_ebx() * from_edx());

    edx(1536);
    edx(from_edx() - from_eax());
    eax(from_edx());
    eax(from_eax() & 2047);
    edx(frame.zoom);
    eax(sintable[from_eax()]);
    edx(from_edx() * from_eax());
    frame.x_basis1 = from_ebx();
    ebx(overlay_aspect_scale);
    eax(frame.x_basis1);
    frame.x_basis0 = from_edx();
}

void overlay_basis_adjust_y(volatile OverlayProjectionFrame);
#pragma aux overlay_basis_adjust_y modify exact [eax ebx];
void overlay_basis_adjust_y(volatile OverlayProjectionFrame frame)
{
    ebx(overlay_aspect_scale);
    frame.y_basis1 = from_eax();
    eax(frame.x_basis0);
}

void overlay_basis_finish(volatile OverlayProjectionFrame);
#pragma aux overlay_basis_finish modify exact [edx];
void overlay_basis_finish(volatile OverlayProjectionFrame frame)
{
    edx(0);
    frame.y_basis0 = from_eax();
    frame.sector_index = from_edx();
}
