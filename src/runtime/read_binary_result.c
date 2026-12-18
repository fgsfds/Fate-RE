/* Save the binary DOS read result in ESI and the active stack slot. */
extern unsigned ax(void);
#pragma aux ax = "" value [eax] modify exact [];
extern void result_in_esi(unsigned);
#pragma aux result_in_esi = parm [esi] modify exact [esi];
void save_binary_read_result(unsigned, unsigned, volatile unsigned);
#pragma aux save_binary_read_result parm caller [] modify exact [esi] aborts;
void save_binary_read_result(unsigned pad, unsigned unused, volatile unsigned result)
{
    result_in_esi(ax());
    result = ax();
}

unsigned load_read_count(unsigned, volatile unsigned);
#pragma aux load_read_count parm caller [] value [eax] modify exact [eax];
unsigned load_read_count(unsigned pad, volatile unsigned count)
{
    return count;
}
