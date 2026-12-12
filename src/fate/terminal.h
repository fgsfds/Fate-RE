#ifndef FATE_TERMINAL_H
#define FATE_TERMINAL_H

#pragma pack(1)
typedef struct {
    long x, y, destination_x, destination_y;
    unsigned char level, reserved[3];
    short entry, extra;
} Terminal;
#pragma pack()

typedef char CheckTerminal[sizeof(Terminal) == 24 ? 1 : -1];

#endif
