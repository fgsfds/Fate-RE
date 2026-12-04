/* Matching C context: original owner inputs and bounds are verified at placement. */
typedef union { unsigned long full; unsigned short low; } CountWord;
typedef char CountWidths[sizeof(long)==4 && sizeof(short)==2 ? 1:-1];
extern volatile short board_final_board_state_7decc,board_final_board_state_1ceec[64];
unsigned long board_wall_append_context(unsigned long,int);
#pragma aux board_wall_append_context parm [eax] [ebx] value [eax] modify exact [eax edx];
/* The seed carries the live EAX upper word; old count is 0..63, index0..8191. */
unsigned long board_wall_append_context(unsigned long seed,int index)
{
    CountWord count;
    int slot;
    count.full=seed;
    count.low=(unsigned short)board_final_board_state_7decc;
    slot=(short)count.low;
    ++count.full;
    board_final_board_state_1ceec[slot]=(short)index;
    *(volatile unsigned short *)&board_final_board_state_7decc=count.low;
    return count.full;
}
