/* Save the descriptor mode in the active DOS read frame. */
extern unsigned current_mode(void);
#pragma aux current_mode = value [eax] modify exact [];
extern void mode_in_edx(unsigned);
#pragma aux mode_in_edx = parm [edx] modify exact [edx];

void save_read_mode(unsigned, unsigned, unsigned, volatile unsigned);
#pragma aux save_read_mode parm caller [] modify exact [edx] aborts;
void save_read_mode(unsigned pad0, unsigned pad1, unsigned pad2, volatile unsigned mode)
{
    mode_in_edx(current_mode());
    mode = current_mode();
}
