// "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
// See ../engine/BUILDLIC.TXT. Modified from the pinned historical GAME.C.
#include "syncin.h"

/* The network clock and ring cursors wrap. Only snapshot parity matters.
 * Text length is truncated to one byte and the packet supplies no terminator. */
extern short in_ax(short);
#pragma aux in_ax = parm nomemory [ax] value [ax] modify exact nomemory [];
extern long in_eax(long);
#pragma aux in_eax = parm nomemory [eax] value [eax] modify exact nomemory [];

extern unsigned char network_enabled, packet[546];
extern short numplayers, myconnectindex, connecthead, connectpoint2[16];
extern Input current_input[16];
extern long event_write_index, received_write_index, event_read_index;
extern short received_checksum[256], generated_checksum[256];
extern unsigned short sync_error;
extern unsigned char message_text[255], message_length, peer_ready_stage[16];
extern unsigned char quit_requested;
extern unsigned long message_deadline, last_tick;
extern volatile long totalclock;

extern short getpacket(short *, unsigned char *);
#pragma aux getpacket parm [eax] [edx] value [ax] modify exact [eax edx];
extern void sendpacket(int, unsigned char *, int);
#pragma aux sendpacket parm [eax] [edx] [ebx] modify exact [eax edx ebx];
extern void snapshot_input(void);
#pragma aux snapshot_input parm [] modify exact [eax ebx ecx edx];
extern int rand(void);
#pragma aux rand parm [] value [eax] modify exact [eax];

/* Force a fresh cursor read on each checksum iteration. Sample the
 * interrupt clock after computing the text delay. This emits no code. */
extern void memory_barrier(void);
#pragma aux memory_barrier = parm [] modify exact [];

void receive_packets(void)
{
    long flags, index, bit, player;
    unsigned short snapshots;
    short sender, length;
    long delay;

    if (network_enabled == 0)
        return;

    snapshots = 0;
    while ((length = getpacket(&sender, packet)) > 0) {
        switch (packet[0]) {
        case 0:
            index = ((numplayers + 1) >> 1) + 1;
            bit = 8;
            for (player = connecthead; player >= 0;
                 player = connectpoint2[player]) {
                flags = packet[bit >> 3] >> (bit & 7);
                if (flags & 1)
                    current_input[player].forward = packet[index++];
                if (flags & 2)
                    current_input[player].strafe = packet[index++];
                if (flags & 4)
                    current_input[player].turn = packet[index++];
                if (flags & 8) {
                    current_input[player].buttons = (short)packet[index] +
                        ((long)packet[index + 1] << 8);
                    index += 2;
                }
                bit += 4;
            }

            while (index != length) {
                /* Keep the original two stores and intervening packet read.
                 * A packed 16-bit source read would lose this access order. */
                received_checksum[received_write_index] = packet[index];
                received_checksum[received_write_index] += (long)packet[index + 1] << 8;
                received_write_index = (received_write_index + 1) & 255;
                index += 2;
            }

            if (event_write_index != event_read_index &&
                event_read_index != received_write_index) {
                sync_error = 0;
                do {
                    memory_barrier();
                    sync_error |= generated_checksum[event_read_index] ^
                                  received_checksum[event_read_index];
                    event_read_index = (event_read_index + 1) & 255;
                } while (event_write_index != event_read_index &&
                         event_read_index != received_write_index);
            }
            ++snapshots;
            snapshot_input();
            break;

        case 1:
            bit = packet[1];
            index = 2;
            if (bit & 1)
                current_input[sender].forward = packet[index++];
            if (bit & 2)
                current_input[sender].strafe = packet[index++];
            if (bit & 4)
                current_input[sender].turn = packet[index++];
            if (bit & 8) {
                unsigned short low = packet[index++];
                current_input[sender].buttons = (current_input[sender].buttons & 0xff00) | low;
            }
            if (bit & 16) {
                current_input[sender].buttons = ((short)packet[index] << 8) |
                                                (current_input[sender].buttons & 255);
            }
            break;

        case 2:
            /* Length truncation to a byte is part of the original behavior. */
            message_length = (unsigned char)(length - 1);
            for (index = (long)message_length - 1; index >= 0; --index)
                message_text[index] = packet[index + 1];
            delay = in_eax((unsigned long)message_length << 4);
            memory_barrier();
            message_deadline = totalclock + 360UL + delay;
            break;

        case 5:
            peer_ready_stage[sender] = packet[1];
            if (sender == connecthead && (unsigned long)packet[1] == 2)
                sendpacket(connecthead, packet, 2);
            break;

        case 255:
            quit_requested = 1;
            break;
        }
    }

    /* Only clients adjust the tick after an even number of snapshots. */
    if (myconnectindex != connecthead && in_eax(in_ax((short)(snapshots & 1))) == 0) {
        if (rand() & 1)
            ++last_tick;
        else
            --last_tick;
    }
}
