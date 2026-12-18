/* Mask and unmask the DOS timer interrupt through the 8259 PIC. */
extern int pit_programming_enabled;

void mask_timer_irq(void);
#pragma aux mask_timer_irq aborts;
void unmask_timer_irq(void);
#pragma aux unmask_timer_irq aborts;
void program_pit(int divisor);
#pragma aux program_pit parm [] aborts;

extern void save_timer_registers(void);
#pragma aux save_timer_registers = "push ebp" "db 8bh, 0ech" "push esi" "push edi" "push ebx" \
    "push ecx" "push fs" "push gs" "push es" modify exact [];

/* Four NOPs pad the enabled path to the original alignment. */
extern void timer_padding(void);
#pragma aux timer_padding = "nop" "nop" "nop" "nop" modify exact [];

extern unsigned char read_pic_mask(void);
#pragma aux read_pic_mask = "mov dx,21h" "in al,dx" value [al] modify exact [eax edx];
extern void write_pic_mask(unsigned char value);
#pragma aux write_pic_mask = "out dx,al" parm [al] modify exact [];
/* Conservatively mark EAX clobbered to keep command loading after port selection. */
extern void select_pit_command_port(void);
#pragma aux select_pit_command_port = "mov dx,43h" modify exact [eax edx];
extern void write_pit_byte(unsigned char value);
#pragma aux write_pit_byte = "out dx,al" parm [al] modify exact [];

/* The divisor is the caller's first stack argument at [ebp + 8]. */
extern void program_pit_divisor(void);
#pragma aux program_pit_divisor = "mov dx,40h" "mov eax,[ebp+8]" "out dx,al" \
    "db 8ah, 0c4h" "out dx,al" modify exact [eax edx];

extern void restore_timer_registers(void);
#pragma aux restore_timer_registers = "pop es" "pop gs" "pop fs" "pop ecx" "pop ebx" \
    "pop edi" "pop esi" "pop ebp" "ret" modify exact [];

void mask_timer_irq(void)
{
    save_timer_registers();
    if (pit_programming_enabled) {
        timer_padding();
        write_pic_mask(read_pic_mask() | 1);
    }
    restore_timer_registers();
}

void unmask_timer_irq(void)
{
    save_timer_registers();
    if (pit_programming_enabled) {
        timer_padding();
        write_pic_mask(read_pic_mask() & 0xfe);
    }
    restore_timer_registers();
}

void program_pit(int divisor)
{
    save_timer_registers();
    if (pit_programming_enabled) {
        timer_padding();
        write_pic_mask(read_pic_mask() | 1);
        select_pit_command_port();
        write_pit_byte(0x36);
        program_pit_divisor();
        write_pic_mask(read_pic_mask() & 0xfe);
    }
    restore_timer_registers();
}
