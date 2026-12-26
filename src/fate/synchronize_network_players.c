// "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
// See ../engine/BUILDLIC.TXT. Adapted from waitforeverybody in the pinned GAME.C.
extern short numplayers, myconnectindex, connecthead, connectpoint2[16];
extern unsigned char packet[546], peer_ready_stage[16];
extern volatile long totalclock;
extern void receive_packets(void);
#pragma aux receive_packets modify exact [eax edx ebx ecx];
extern void sendpacket(long, unsigned char *, long);
#pragma aux sendpacket modify exact [eax edx ebx];

/* The empty constraints keep Watcom 10.5 from comparing byte and word memory directly. */
extern long in_eax(long);
#pragma aux in_eax = parm nomemory [eax] value [eax] modify exact nomemory [];
extern long in_ecx(long);
#pragma aux in_ecx = parm nomemory [ecx] value [ecx] modify exact nomemory [];

void synchronize_network_players(void)
{
    long player, stage, last_send;

    if (in_eax(numplayers) < 2)
        return;

    if (myconnectindex == connecthead) {
        for (stage = 1; stage <= 2; ++stage) {
            for (player = connectpoint2[connecthead]; player >= 0; player = connectpoint2[player])
                peer_ready_stage[player] = 0;

            /* Let the first poll send immediately, then retry every eight ticks. */
            last_send = (long)((unsigned long)totalclock - 8UL);
            do {
                receive_packets();
                if (totalclock >= (long)((unsigned long)last_send + 8UL)) {
                    last_send = totalclock;
                    packet[0] = 5;
                    packet[1] = (unsigned char)stage;
                    for (player = connectpoint2[connecthead]; player >= 0; player = connectpoint2[player])
                        if (peer_ready_stage[player] != stage)
                            sendpacket(player, packet, 2);
                }
                for (player = connectpoint2[connecthead]; player >= 0; player = connectpoint2[player])
                    if (peer_ready_stage[player] != stage)
                        break;
            } while (player >= 0);
        }
    } else {
        /* Acknowledge stage one and leave as soon as stage two arrives. */
        peer_ready_stage[connecthead] = 0;
        while (in_eax(peer_ready_stage[connecthead]) != 2) {
            receive_packets();
            if (in_ecx(peer_ready_stage[connecthead]) == 1) {
                peer_ready_stage[connecthead] = 0;
                sendpacket(connecthead, packet, 2);
            }
        }
    }
}
