extern void reduce_extended_trigonometry(void *slot, int mode);
#pragma aux reduce_extended_trigonometry "trig_reduce_and_evaluate_" parm [eax] [esi] modify exact [eax esi];

void tangent_extended_c(void *slot);
#pragma aux tangent_extended_c "tangent_extended" parm [eax] modify exact [eax];

void tangent_extended_c(void *slot)
{
    reduce_extended_trigonometry(slot, 1);
}