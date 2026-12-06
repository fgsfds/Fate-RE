typedef unsigned long RegisterWord;

RegisterWord current_compare_left(void);
#pragma aux current_compare_left = "db 8dh,44h,2fh,1ch" value [eax] modify exact [eax];

RegisterWord current_compare_right(void);
#pragma aux current_compare_right = "db 8dh,54h,2eh,1ch" value [edx] modify exact [edx];

extern RegisterWord compare_extended_from_c(RegisterWord left, RegisterWord right);
#pragma aux compare_extended_from_c "compare_extended" parm [eax] [edx] value [eax] modify exact [eax edx];

extern void update_flags_pop_from_c(RegisterWord condition);
#pragma aux update_flags_pop_from_c "update_flags_pop" parm [eax] aborts modify exact [];

void fucomp_sti(void);
#pragma aux fucomp_sti aborts modify exact [eax edx];
void fucomp_sti(void)
{
    RegisterWord left = current_compare_left();
    RegisterWord right = current_compare_right();
    RegisterWord condition = compare_extended_from_c(left, right);
    update_flags_pop_from_c(condition);
}
