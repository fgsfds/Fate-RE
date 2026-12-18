/* Save the DOS read result and initialize the translated-byte count. */
extern unsigned ax(void);
#pragma aux ax = "" value [eax] modify exact [];
extern void b(unsigned), v(unsigned);
#pragma aux b = "" parm [ebx] modify exact [ebx];
#pragma aux v = "" parm [esi] modify exact [esi];
void save_read_result(unsigned, unsigned, unsigned, unsigned, volatile unsigned);
#pragma aux save_read_result parm caller [] modify exact [ebx esi] aborts;
void save_read_result(unsigned p0, unsigned p1, unsigned p2, unsigned p3, volatile unsigned result)
{
    b(ax());
    v(ax());
    result = ax();
}
