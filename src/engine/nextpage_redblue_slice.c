typedef unsigned long U32;

U32 nextpage(U32 source0, U32 offset);
#pragma aux nextpage parm routine [ecx] [edx] value [eax] modify exact [eax];
U32 nextpage(U32 source0, U32 offset)
{
    return *(U32 *)(source0 + offset);
}

U32 nextpage_shift(U32 value);
#pragma aux nextpage_shift parm routine [eax] value [eax] modify exact [eax];
U32 nextpage_shift(U32 value)
{
    return value << 4;
}

U32 nextpage_add(U32 value, U32 source1, U32 offset);
#pragma aux nextpage_add parm routine [eax] [ecx] [ebx] value [eax] modify exact [eax];
U32 nextpage_add(U32 value, U32 source1, U32 offset)
{
    value += *(U32 *)(source1 + offset);
    return value;
}

void nextpage_store(U32 value, U32 offset);
#pragma aux nextpage_store parm routine [eax] [ecx] modify exact [];
void nextpage_store(U32 value, U32 offset)
{
    *(volatile U32 *)(0xa0000 + offset) = value;
}

U32 nextpage_advance(U32 offset);
#pragma aux nextpage_advance parm routine [ecx] value [ecx] modify exact [ecx];
U32 nextpage_advance(U32 offset)
{
    return offset + 4;
}
