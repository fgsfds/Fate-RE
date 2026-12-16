/* Set DS, ESI, EBP and CL from the capture entry registers.
   The caller saves EBP and DS around the capture operation. */
extern void transfer_registers(void);
#pragma aux transfer_registers = 0x8e 0xde 0x8b 0xf0 0x8b 0xe9 0x8a 0xca modify exact [esi ecx];
extern void write_port(unsigned,unsigned char);
#pragma aux write_port = "out dx,al" parm [edx] [al] modify exact [];
extern unsigned port_reg(unsigned);
#pragma aux port_reg = "" parm [edx] value [edx] modify exact [];
extern void keep_port(unsigned);
#pragma aux keep_port = "" parm [edx] modify exact [];
void prepare_planar_capture(void);
#pragma aux prepare_planar_capture modify exact [eax ecx edx esi];
void prepare_planar_capture(void)
{
    unsigned port;
    transfer_registers();
    port = port_reg(0x3ce);
    write_port(port, 4);
    keep_port(port + 1);
}
