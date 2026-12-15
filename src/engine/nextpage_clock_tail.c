typedef unsigned long U32;

extern volatile long pageoffset;
extern volatile long lastageclock;
extern volatile long totalclock;
extern void faketimerhandler(void);
extern void agecache(void);

void nextpage_clock_tail(U32 next_pageoffset);
#pragma aux nextpage_clock_tail parm [eax] modify exact [eax ecx edx];

void nextpage_clock_tail(U32 next_pageoffset)
{
    pageoffset = next_pageoffset;
    faketimerhandler();
    if (totalclock >= lastageclock + 8 || totalclock < lastageclock) {
        lastageclock = totalclock;
        agecache();
    }
}
