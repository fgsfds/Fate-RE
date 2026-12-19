// "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
// Ken Silverman's official web site: "http://www.advsys.net/ken"
// See the included license file "../engine/BUILDLIC.TXT" for license info.
// This file has been modified from Ken Silverman's original release.
/* Adapted from the GAME.C keyboard handler. Fate acknowledges IRQ1
 * before reading the scan code. The ring stores a key and a state. */
#define KEY_FIFO_MASK 63
extern volatile unsigned char key_state[256], key_fifo[64], key_fifo_write;
extern volatile unsigned char scan_code, previous_scan_code;
extern volatile unsigned char extended_scan_offset, keyboard_port_scratch;

extern void write_port(unsigned, unsigned);
#pragma aux write_port = "out dx, al" parm [edx] [eax] modify exact [];
extern unsigned char read_port(unsigned);
#pragma aux read_port = "in al, dx" parm nomemory [edx] value [al] modify exact [eax];

void __interrupt __far keyboard_interrupt(void)
{
    write_port(0x20, 0x20);
    previous_scan_code = scan_code;
    scan_code = read_port(0x60);
    keyboard_port_scratch = read_port(0x61);
    write_port(0x61, keyboard_port_scratch | 128);
    write_port(0x61, keyboard_port_scratch & 127);

    if ((unsigned)(scan_code | 1) == 0xe1) {
        extended_scan_offset = 128;
        return;
    }
    if (previous_scan_code != scan_code) {
        if ((unsigned)(scan_code & 128) == 0) {
            keyboard_port_scratch = scan_code + extended_scan_offset;
            if (!key_state[keyboard_port_scratch]) {
                key_state[keyboard_port_scratch] = 1;
                key_fifo[key_fifo_write] = keyboard_port_scratch;
                key_fifo[(key_fifo_write + 1) & KEY_FIFO_MASK] = 1;
                key_fifo_write = (key_fifo_write + 2) & KEY_FIFO_MASK;
            }
        } else {
            keyboard_port_scratch = (scan_code & 127) + extended_scan_offset;
            key_state[keyboard_port_scratch] = 0;
            key_fifo[key_fifo_write] = keyboard_port_scratch;
            key_fifo[(key_fifo_write + 1) & KEY_FIFO_MASK] = 0;
            key_fifo_write = (key_fifo_write + 2) & KEY_FIFO_MASK;
        }
    }
    extended_scan_offset = 0;
}
