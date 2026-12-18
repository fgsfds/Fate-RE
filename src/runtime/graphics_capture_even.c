typedef union {
    unsigned full;
    unsigned char byte[4];
} PlaneRegister;
extern unsigned plane_eax(void);
#pragma aux plane_eax = "" value [eax] modify exact [];
extern void set_plane_eax(unsigned);
#pragma aux set_plane_eax = "" parm [eax] modify exact [];
/* Capture the even VGA planes while preserving the caller frame and DS. */
extern void save_frame(void);
#pragma aux save_frame = "push ebp" "push ds" modify exact [];
extern void restore_frame(void);
#pragma aux restore_frame = "pop ds" "pop ebp" modify exact [];
extern void prepare_planar_capture(void);
#pragma aux prepare_planar_capture modify exact [eax ecx edx esi];
extern void capture_plane(void);
#pragma aux capture_plane modify exact [eax ebx ecx edx esi edi];
#define select_even() do { \
    PlaneRegister w; \
    w.full = plane_eax(); \
    w.byte[0] = 2; \
    set_plane_eax(w.full); \
} while (0)
extern void select_zero(void);
#pragma aux select_zero = "mov al,0" modify exact [eax];
void capture_even_planes(void);
#pragma aux capture_even_planes modify exact [eax ebx ecx edx esi edi];
void capture_even_planes(void)
{
    save_frame();
    prepare_planar_capture();
    select_even();
    capture_plane();
    select_zero();
    capture_plane();
    restore_frame();
}
