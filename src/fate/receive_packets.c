// "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
// See ../engine/BUILDLIC.TXT. Modified from the pinned historical GAME.C.
/* Watcom 10.0a builds the whole 916-byte function. The bundled compiler
 * supplies nine unchanged C sections (714 bytes). Native checksum
 * and parity fragments supply 112 more; the remaining C contexts supply 90.
 * Together the selected sections cover all 916 bytes without inline assembly.
 * The bundled compiler emits 910 bytes for this unit before selection.
 * Branch linking changes only validated displacements. See LEAF_CODE_SLICES.
 * Packets/chains must be valid; ring cursors are 0..255. A text packet copies
 * its byte-truncated length without a terminator. All storage is a fixed DOS
 * DS overlay; signed word views preserve the same bits as other unsigned views.
 * Only the low snapshot bit is observed. Timer arithmetic is unsigned. */
#pragma pack(1)
typedef struct {
    unsigned char forward, strafe, turn;
    short buttons;
} Input;
#pragma pack()

#ifdef RECEIVER_100
#define player_count numplayers
#define local_player myconnectindex
#define random_value rand
#endif
extern unsigned char network_enabled, packet[546];
extern short player_count, local_player, connecthead, connectpoint2[16];
extern Input current_input[16];
extern long event_write_index, received_write_index, event_read_index;
extern short received_checksum[256], generated_checksum[256];
#ifdef RECEIVER_100
extern unsigned short sync_error;
#else
extern short sync_error;
#endif
extern unsigned char message_text[255], message_length, peer_ready_stage[16];
extern unsigned char quit_requested;
#ifdef RECEIVER_100
extern unsigned long message_deadline, last_tick;
extern volatile long totalclock;
#else
extern unsigned long message_deadline, totalclock, last_tick;
#endif

extern short getpacket(short *, unsigned char *);
#pragma aux getpacket parm [eax] [edx] value [ax] modify exact [eax edx];
extern void sendpacket(int, unsigned char *, int);
#pragma aux sendpacket parm [eax] [edx] [ebx] modify exact [eax edx ebx];
#ifdef RECEIVER_100
extern void snapshot_input(void);
#pragma aux snapshot_input parm [] modify exact [eax ebx ecx edx];
#else
/* The real snapshot callee preserves ESI, so expose that same incoming value
 * as a passthrough result while retaining its real call and clobbers. */
extern unsigned long snapshot_with_count(unsigned long);
#pragma aux snapshot_with_count "snapshot_input_" parm [esi] value [esi] modify exact [eax ebx ecx edx];
#endif
extern int random_value(void);
#pragma aux random_value parm [] value [eax] modify exact [eax];

#ifdef RECEIVER_100
/* Force a fresh cursor read on each checksum iteration. Sample the
 * interrupt clock after computing the text delay. This emits no code. */
extern void memory_barrier(void);
#pragma aux memory_barrier = parm [] modify exact [];
void receive_packets(void);
#define FIELD(name) name
#define parity_word(count) (count)
#else
typedef struct {
    long flags;
    short length, reserved_length;
    unsigned long snapshots;
    short sender, reserved_sender;
} PacketFrame;
extern short checksum_sum(short);
#pragma aux checksum_sum = parm nomemory [di] value [di] modify exact nomemory [];
extern short parity_word(unsigned long);
#pragma aux parity_word = parm nomemory [eax] value [ax] modify exact nomemory [];
void receive_packets(void);
/* The entry saves EBX ECX EDX ESI EDI and leaves only EAX unspecified. */
#pragma aux receive_packets parm [] modify exact [eax];
#define FIELD(name) frame.name
#endif
void receive_packets(void)
{
#ifdef RECEIVER_100
    long flags, index, bit, player;
    short snapshots;
    short sender, length;
    /* This order places sender at ESP+12 and length at ESP+4. */
    long delay;
#else
    long index, bit, player;
    PacketFrame frame;
#endif

    if (network_enabled == 0)
        return;

    FIELD(snapshots) = 0;
    while ((FIELD(length) = getpacket(&FIELD(sender), packet)) > 0) {
        switch (packet[0]) {
        case 0:
            index = ((player_count + 1) >> 1) + 1;
            bit = 8;
            for (player = connecthead; player >= 0;
                 player = connectpoint2[player]) {
                FIELD(flags) = packet[bit >> 3] >> (bit & 7);
                if (FIELD(flags) & 1)
                    current_input[player].forward = packet[index++];
                if (FIELD(flags) & 2)
                    current_input[player].strafe = packet[index++];
                if (FIELD(flags) & 4)
                    current_input[player].turn = packet[index++];
                if (FIELD(flags) & 8) {
                    current_input[player].buttons = (short)packet[index] +
                        ((long)packet[index + 1] << 8);
                    index += 2;
                }
                bit += 4;
            }

            while (index != FIELD(length)) {
                /* Keep the original two stores and intervening packet read.
                 * A packed 16-bit source read would lose this access order. */
                received_checksum[received_write_index] = packet[index];
#ifdef RECEIVER_100
                received_checksum[received_write_index] += (long)packet[index + 1] << 8;
#else
                received_checksum[received_write_index] = checksum_sum(received_checksum[received_write_index] +
                    ((long)packet[index + 1] << 8));
#endif
                received_write_index = (received_write_index + 1) & 255;
                index += 2;
            }

            if (event_write_index != event_read_index &&
                event_read_index != received_write_index) {
                sync_error = 0;
                do {
#ifdef RECEIVER_100
                    memory_barrier();
                    sync_error |= generated_checksum[event_read_index] ^
                                  received_checksum[event_read_index];
                    event_read_index = (event_read_index + 1) & 255;
#else
                    long read = event_read_index + 1;
                    short error = sync_error;
                    error |= generated_checksum[read - 1] ^ received_checksum[read - 1];
                    event_read_index = read & 255;
                    sync_error = error;
#endif
                } while (event_write_index != event_read_index &&
                         event_read_index != received_write_index);
            }
#ifdef RECEIVER_100
            ++snapshots;
            snapshot_input();
#else
            FIELD(snapshots) = snapshot_with_count(FIELD(snapshots) + 1);
#endif
            break;

        case 1:
            bit = packet[1];
            index = 2;
            if (bit & 1)
                current_input[FIELD(sender)].forward = packet[index++];
            if (bit & 2)
                current_input[FIELD(sender)].strafe = packet[index++];
            if (bit & 4)
                current_input[FIELD(sender)].turn = packet[index++];
            if (bit & 8) {
                current_input[FIELD(sender)].buttons =
                    (current_input[FIELD(sender)].buttons & 0xff00) | (short)packet[index++];
            }
            if (bit & 16) {
                current_input[FIELD(sender)].buttons =
                    (current_input[FIELD(sender)].buttons & 255) |
                    ((short)packet[index] << 8);
            }
            break;

        case 2:
            /* Length truncation to a byte is part of the original behavior. */
            message_length = (unsigned char)(FIELD(length) - 1);
            for (index = (long)message_length - 1; index >= 0; --index)
                message_text[index] = packet[index + 1];
#ifdef RECEIVER_100
            delay = (unsigned long)message_length << 4;
            memory_barrier();
            message_deadline = totalclock + 360UL + delay;
#else
            message_deadline = totalclock + 360UL +
                               ((unsigned long)message_length << 4);
#endif
            break;

        case 5:
            peer_ready_stage[FIELD(sender)] = packet[1];
            if (FIELD(sender) == connecthead && (unsigned long)packet[1] == 2)
                sendpacket(connecthead, packet, 2);
            break;

        case 255:
            quit_requested = 1;
            break;
        }
    }

    if (local_player != connecthead && (parity_word(FIELD(snapshots)) & 1) == 0) {
        if (random_value() & 1)
            ++last_tick;
        else
            --last_tick;
    }
}
