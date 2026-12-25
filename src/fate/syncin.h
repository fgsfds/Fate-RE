/* "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman.
 * Modified from GAME.C. See ../engine/BUILDLIC.TXT. */
#ifndef FATE_SYNCIN_H
#define FATE_SYNCIN_H

#pragma pack(1)
typedef struct {
    unsigned char forward, strafe, turn;
    short buttons;
} Input;
#pragma pack()

typedef char input_size[sizeof(Input) == 5 ? 1 : -1];
extern Input frame_current_input[16];

#endif
