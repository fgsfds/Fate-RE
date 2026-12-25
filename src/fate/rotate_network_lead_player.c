// "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
// Ken Silverman's official web site: "http://www.advsys.net/ken"
// See the included license file "../engine/BUILDLIC.TXT" for license info.
// This file has been modified from Ken Silverman's original release.
/* Adapted from GAME.C checkmasterslaveswitch. A player can take the
 * lead only when exactly one player requests it in this frame. */
#include "syncin.h"

typedef struct {
    char bytes[18];
} LeadMessage;

extern unsigned char network_enabled;
extern short connecthead, connectpoint2[16], myconnectindex;
extern Input current_input[16], previous_input[16];
extern Input local_input, previous_local_input;
extern long event_read_index, received_write_index, event_write_index;
extern unsigned long actor_clock, input_clock, last_tick;
extern volatile unsigned long totalclock;
extern const LeadMessage rotate_local_lead_message;
extern union {
    LeadMessage leader;
    char text[255];
} message_text;
extern const char rotate_remote_lead_format[];
extern unsigned char message_length;
extern unsigned long message_deadline;
extern int sprintf(char *, const char *, ...);
extern unsigned strlen(const char *);

#define REQUEST_LEAD 0x200

void rotate_network_lead_player(void)
{
    long i, j;

    if (!network_enabled)
        return;

    /* The unsigned test preserves the 16-bit mask and sign extension. */
    j = 0;
    for (i = connecthead; i >= 0; i = connectpoint2[i])
        if ((unsigned)(frame_current_input[i].buttons & REQUEST_LEAD))
            ++j;
    if (j != 1)
        return;

    /* Unlink the requesting successor and move it to the head. */
    i = connecthead;
    for (j = connectpoint2[i]; j >= 0; j = connectpoint2[j]) {
        if ((unsigned)(frame_current_input[j].buttons & REQUEST_LEAD)) {
            connectpoint2[i] = connectpoint2[j];
            connectpoint2[j] = connecthead;
            connecthead = (short)j;

            /* Force the next input delta to include every field. */
            previous_local_input.forward = local_input.forward + 1;
            previous_local_input.strafe = local_input.strafe + 1;
            previous_local_input.turn = local_input.turn + 1;
            previous_local_input.buttons = local_input.buttons + 1;
            for (i = 0; i < 16; i++) {
                previous_input[i].forward = current_input[i].forward + 1;
                previous_input[i].strafe = current_input[i].strafe + 1;
                previous_input[i].turn = current_input[i].turn + 1;
                previous_input[i].buttons = current_input[i].buttons + 1;
            }

            event_write_index = received_write_index = event_read_index = 0;
            totalclock = last_tick = input_clock = actor_clock;
            /* Announce our new one-based position in the list. */
            j = 1;
            for (i = connecthead; i >= 0; i = connectpoint2[i]) {
                if (myconnectindex == i)
                    break;
                ++j;
            }
            if (j == 1)
                message_text.leader = rotate_local_lead_message;
            else
                sprintf(message_text.text, rotate_remote_lead_format, j);
            message_length = (unsigned char)strlen(message_text.text);
            message_deadline = totalclock + 120;
            return;
        }
        i = j;
    }
}
