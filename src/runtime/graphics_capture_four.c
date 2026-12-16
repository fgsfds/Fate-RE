/* Capture the four VGA planes in descending order. */
extern void save_frame(void);
#pragma aux save_frame = "push ebp" "push ds" modify exact [];
extern void restore_frame(void);
#pragma aux restore_frame = "pop ds" "pop ebp" modify exact [];
extern void prepare_planar_capture(void);
#pragma aux prepare_planar_capture modify exact [eax ebx ecx edx esi edi];
extern void capture_plane(void);
#pragma aux capture_plane modify exact [eax ecx edx esi edi];
extern unsigned char plane_reg(unsigned char);
#pragma aux plane_reg = "" parm [bl] value [bl] modify exact [];
extern void select_current(void);
/* MOV AL,BL in the original register-destination encoding. */
#pragma aux select_current = 0x8a 0xc3 modify exact [eax];
void capture_four_planes(void);
#pragma aux capture_four_planes modify exact [eax ebx ecx edx esi edi];
void capture_four_planes(void)
{
    unsigned char plane;
    save_frame();
    prepare_planar_capture();
    plane = plane_reg(3);
    do {
        select_current();
        capture_plane();
        plane = plane_reg(plane - 1);
    } while ((signed char)plane >= 0);
    restore_frame();
}
