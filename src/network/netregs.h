#ifndef NETWORK_REGISTERS_H
#define NETWORK_REGISTERS_H

/* Watcom 386 interrupt ABI. Byte BL is at offset four in the register block. */
union REGS {
    struct { unsigned int eax, ebx, ecx, edx, esi, edi, cflag; } x;
    struct { unsigned short ax, pad1, bx, pad2, cx, pad3; } w;
    struct { unsigned char al, ah; unsigned short pad1;
             unsigned char bl, bh; unsigned short pad2; } h;
};
struct SREGS { unsigned short es, cs, ss, ds, fs, gs; };
typedef char net_register_sizes[sizeof(union REGS) == 28 && sizeof(struct SREGS) == 12 ? 1 : -1];
int int386(int number, union REGS *input, union REGS *output);
int int386x(int number, union REGS *input, union REGS *output, struct SREGS *segments);
#define FP_OFF(p) ((unsigned)(p))
unsigned short FP_SEG(const void __far *);
#pragma aux FP_SEG = parm caller [eax dx] value [dx];

#endif
