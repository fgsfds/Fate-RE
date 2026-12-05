extern void reduce_extended_trigonometry(void *slot, int mode);
#pragma aux reduce_extended_trigonometry "trig_reduce_and_evaluate_" parm [eax] [esi] modify exact [eax esi];

void cosine_extended_c(void *slot);
#pragma aux cosine_extended_c "cosine_extended" parm [eax] modify exact [eax];

void cosine_extended_c(void *slot)
{
    reduce_extended_trigonometry(slot, 2);
}