/* Set up the source registers and VGA write mode for planar uploads. */
extern void transfer_write_registers(void);
#pragma aux transfer_write_registers = 0x8e 0xde 0x8b 0xf0 0x8b 0xe9 0x8a 0xce 0x8a 0xea modify exact [esi ecx edx];
/* Conservative clobbers preserve the original port and value load order. */
extern unsigned write_port_register(unsigned port);
#pragma aux write_port_register = "" parm [edx] value [edx] modify exact [eax];
extern unsigned char write_low_register(unsigned char value);
#pragma aux write_low_register = "" parm [al] value [al] modify exact [eax];
extern void send_write_word(void);
#pragma aux send_write_word = "mov ah,0" "out dx,ax" modify exact [eax edx];
extern void send_write_byte(void);
#pragma aux send_write_byte = "out dx,al" modify exact [eax edx];
extern void keep_write_port(unsigned port);
#pragma aux keep_write_port = "" parm [edx] modify exact [eax];

void prepare_planar_write(void);
#pragma aux prepare_planar_write modify exact [eax ecx edx esi];
void prepare_planar_write(void)
{
    transfer_write_registers();
    keep_write_port(write_port_register(0x3ce));
    write_low_register(5);
    send_write_word();
    write_low_register(8);
    send_write_byte();
    keep_write_port(write_port_register(0x3c4));
    write_low_register(2);
    send_write_byte();
}
