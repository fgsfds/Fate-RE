// "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
// See ../engine/BUILDLIC.TXT. Adapted from the pinned historical GAME.C.
/* Fate sends five-byte inputs. The host combines four change bits per
 * player, then appends the generated checksums in little-endian order.
 * The tick accumulator wraps modulo 2^32. The tick test is signed.
 * The keyboard and clock can change in interrupt handlers. */
#pragma pack(1)
typedef struct {
    unsigned char forward, strafe, turn;
    short buttons;
} Input;
#pragma pack()

extern volatile long totalclock;
extern unsigned long last_tick;
extern unsigned char timer_enabled, network_enabled, packet[546];
extern short numplayers, myconnectindex, connecthead, connectpoint2[16];
extern Input local_input, previous_local_input, second_player_input;
extern Input current_input[16], previous_input[16];
extern long event_write_index, event_read_index;
extern short event_queue[256];
extern volatile unsigned char key_state[];
extern long second_player_selection, second_player_forward, second_player_strafe, second_player_turn;
extern void receive_packets(void);
extern long getoutputcirclesize(void);
extern void collect_input(void);
extern void snapshot_input(void);
extern void sendpacket(long, unsigned char *, long);

#define MAX(a,b) ((a) > (b) ? (a) : (b))
#define MIN(a,b) ((a) < (b) ? (a) : (b))

void faketimerhandler(void)
{
    short other;
    long player, length, bit, mask;

    if (totalclock < (long)(last_tick + 3UL) || !timer_enabled) return;
    last_tick += 3UL;
    receive_packets();
    if (getoutputcirclesize() >= 16) return;
    collect_input();

    if (myconnectindex == connecthead || !network_enabled) {
        current_input[myconnectindex].forward = local_input.forward;
        current_input[myconnectindex].strafe = local_input.strafe;
        current_input[myconnectindex].turn = local_input.turn;
        current_input[myconnectindex].buttons = local_input.buttons;
        /* Each byte after the type holds two four-bit change masks. */
        if (network_enabled) {
            packet[0] = 0;
            length = ((numplayers + 1) >> 1) + 1;
            for (bit = 1; bit < length; ++bit)
                packet[bit] = 0;
            bit = 8;
            for (player = connecthead; player >= 0; player = connectpoint2[player]) {
                mask = 0;
                if (current_input[player].forward != previous_input[player].forward) {
                    packet[length++] = current_input[player].forward;
                    mask |= 1;
                }
                if (current_input[player].strafe != previous_input[player].strafe) {
                    packet[length++] = current_input[player].strafe;
                    mask |= 2;
                }
                if (current_input[player].turn != previous_input[player].turn) {
                    packet[length++] = current_input[player].turn;
                    mask |= 4;
                }
                if (current_input[player].buttons != previous_input[player].buttons) {
                    packet[length++] = current_input[player].buttons & 255;
                    packet[length++] = (current_input[player].buttons >> 8) & 255;
                    mask |= 8;
                }
                packet[bit >> 3] |= mask << (bit & 7);
                bit += 4;
                previous_input[player].forward = current_input[player].forward;
                previous_input[player].strafe = current_input[player].strafe;
                previous_input[player].turn = current_input[player].turn;
                previous_input[player].buttons = current_input[player].buttons;
            }
            while (event_write_index != event_read_index) {
                packet[length] = event_queue[event_read_index] & 255;
                packet[length + 1] = (event_queue[event_read_index] >> 8) & 255;
                length += 2;
                event_read_index = (event_read_index + 1) & 255;
            }
            for (player = connectpoint2[connecthead]; player >= 0; player = connectpoint2[player])
                sendpacket(player, packet, length);
        } else if ((long)numplayers == 2) {
            /* Local split-screen input uses a second set of keys. */
            if (key_state[0xb5] > 0) {
                key_state[0xb5] = 0;
                if (++second_player_selection >= 3) second_player_selection = 0;
            }
            second_player_input.forward = MIN(MAX(second_player_forward, -120), 119);
            second_player_input.strafe = MIN(MAX(second_player_strafe, -120), 119);
            second_player_input.turn = MIN(MAX(second_player_turn, -112), 111);
            second_player_input.buttons = second_player_selection << 13;
            second_player_input.buttons |= key_state[0x45];
            second_player_input.buttons |= key_state[0x47] << 1;
            second_player_input.buttons |= 1 << 8;
            second_player_input.buttons |= key_state[0x49] << 2;
            second_player_input.buttons |= key_state[0x37] << 3;
            second_player_input.buttons |= key_state[0x50] << 10;
            second_player_input.buttons |= key_state[0x52] << 11;
            other = connectpoint2[myconnectindex];
            if (other < 0) other = connecthead;
            current_input[other].forward = second_player_input.forward;
            current_input[other].strafe = second_player_input.strafe;
            current_input[other].turn = second_player_input.turn;
            current_input[other].buttons = second_player_input.buttons;
        }
        snapshot_input();
    } else {
        /* A client signals each half of the button word separately. */
        packet[0] = 1;
        packet[1] = 0;
        length = 2;
        if (local_input.forward != previous_local_input.forward) {
            packet[length++] = local_input.forward;
            previous_local_input.forward = local_input.forward;
            packet[1] |= 1;
        }
        if (local_input.strafe != previous_local_input.strafe) {
            packet[length++] = local_input.strafe;
            previous_local_input.strafe = local_input.strafe;
            packet[1] |= 2;
        }
        if (local_input.turn != previous_local_input.turn) {
            packet[length++] = local_input.turn;
            previous_local_input.turn = local_input.turn;
            packet[1] |= 4;
        }
        if ((local_input.buttons ^ previous_local_input.buttons) & 255) {
            packet[length++] = local_input.buttons & 255;
            packet[1] |= 8;
        }
        if ((local_input.buttons ^ previous_local_input.buttons) & 0xff00) {
            packet[length++] = (local_input.buttons >> 8) & 255;
            packet[1] |= 16;
        }
        previous_local_input.buttons = local_input.buttons;
        sendpacket(connecthead, packet, length);
    }
}
