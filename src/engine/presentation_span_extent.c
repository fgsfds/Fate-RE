/* Inclusive span lengths in the presentation and masked-column paths. */
unsigned presentation_extent_edx(unsigned last, unsigned first);
#pragma aux presentation_extent_edx parm routine [edx] [eax] value [edx] modify exact [edx];
unsigned presentation_extent_edx(unsigned last, unsigned first)
{
    return last - first + 1;
}

unsigned presentation_extent_ebx(unsigned last, unsigned first);
#pragma aux presentation_extent_ebx parm routine [ebx] [ecx] value [ebx] modify exact [ebx];
unsigned presentation_extent_ebx(unsigned last, unsigned first)
{
    return last - first + 1;
}
