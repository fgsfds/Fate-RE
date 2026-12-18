/* Initialize the legacy capture width and pixel coordinate. */
extern unsigned capture_coordinate(void);
#pragma aux capture_coordinate = "" value [ebx] modify exact [];
extern unsigned capture_eax(unsigned);
#pragma aux capture_eax = "" parm [eax] value [eax] modify exact [];
extern unsigned capture_ecx(unsigned);
#pragma aux capture_ecx = "" parm [ecx] value [ecx] modify exact [];

void capture_legacy_geometry(void);
#pragma aux capture_legacy_geometry aborts modify exact [eax ecx];
void capture_legacy_geometry(void)
{
    capture_eax(capture_coordinate());
    capture_ecx(640);
}
