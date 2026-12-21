/* Keyboard turn smoothing within the player movement frame.
   EDX is the widened player index. SI carries the original player word.
   The caller owns the two preceding slots and the button word at ESP+24.
   A private call adds the return address and three saved dwords before
   TurnInput. Only the body runs in the shared movement frame. */
typedef struct {
    long saved_offset, event;
    unsigned long buttons;
} TurnInput;
typedef char check_turn_input[sizeof(TurnInput)==12 ? 1 : -1];

extern signed char horizontal_turn[78];
extern short horizontal_turn_index;
extern unsigned short horizontal_turn_history[17];
extern short horizontal_angle[16];

/* Identity constraints describe live values. They emit no instructions. */
extern long eax(long);
#pragma aux eax = "" parm [eax] value [eax] modify exact [];
extern long ebx(long);
#pragma aux ebx = "" parm [ebx] value [ebx] modify exact [];
extern long ecx(long);
#pragma aux ecx = "" parm [ecx] value [ecx] modify exact [];
extern long edi(long);
#pragma aux edi = "" parm [edi] value [edi] modify exact [];
extern signed char bl(signed char);
#pragma aux bl = "" parm [bl] value [bl] modify exact [];
extern short cx(short);
#pragma aux cx = "" parm [cx] value [cx] modify exact [];
extern short di(short);
#pragma aux di = "" parm [di] value [di] modify exact [];
extern long result_ebp(void);
#pragma aux result_ebp = "" value [ebp] modify exact [];

long update_player_turn(long player, long raw, volatile TurnInput state);
#pragma aux update_player_turn parm routine [edx] [esi] [] value [ebp] modify exact [eax edi esi];

long update_player_turn(long player, long raw, volatile TurnInput state)
{
    long i, index, turn;
    short total;
    unsigned long input = eax(5 * player);
    signed char direction = bl(horizontal_turn[input]);

    if (direction != 0) {
        if (direction > 0) turn = 30;
        else turn = -30;
        if ((long)(short)(state.buttons & 256) > 0) {
            if (turn > 0) turn += 20;
            else turn -= 20;
        }
        if ((long)(horizontal_turn_index = (short)(cx(horizontal_turn_index) + 1)) > 16)
            horizontal_turn_index = edi(0);
        horizontal_turn_history[horizontal_turn_index] = turn;
        /* Sum in a 16-bit lane and divide the signed result toward zero. */
        total = ecx(0);
        for (i = 0; i <= 16; i++)
            total = cx(total) + di(horizontal_turn_history[i]);
        index = edi((short)raw);
        horizontal_angle[index] += total / ebx(17);
        horizontal_angle[index] &= 2047;
    } else {
        /* Leave the ring index untouched when the key is released. */
        for (i = 0; i <= 16; ) {
            horizontal_turn_history[i++] = 0;
        }
    }

    return result_ebp();
}
