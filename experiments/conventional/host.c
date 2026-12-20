/* Exercise symbol resolution from a test caller. Link only. */
extern void setinterpolation(long *), stopinterpolation(long *);
extern void updateinterpolations(void), dointerpolations(void), restoreinterpolations(void);
extern int krand(void);
extern long ksqrt(long);
extern long getceilzofslope(short, long, long), getflorzofslope(short, long, long);
extern void getzsofslope(short, long, long, long *, long *);

int main(void)
{
    long x, y, ceiling, floor;

    x = krand();
    y = ksqrt(x);
    setinterpolation(&x);
    updateinterpolations();
    dointerpolations();
    getzsofslope(0, x, y, &ceiling, &floor);
    restoreinterpolations();
    stopinterpolation(&x);
    return ceiling != getceilzofslope(0, x, y) || floor != getflorzofslope(0, x, y);
}
