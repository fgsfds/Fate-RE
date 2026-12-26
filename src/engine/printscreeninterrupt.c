/* The historical engine places this BIOS service between mouse input
 * and the editor. INT 5 is the real-mode Print Screen interrupt. */
extern void bios_print_screen_body(void);
#pragma aux bios_print_screen_body = "int 5" modify exact [];

void printscreeninterrupt(void);
#pragma aux printscreeninterrupt modify exact [];
void printscreeninterrupt(void)
{
    bios_print_screen_body();
}
