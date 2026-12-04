/* The owner tests only the signed strafe byte in CL. The return wrapper
   is private; placement uses its compiler-generated TEST and original JZ. */
int player_strafe_present(unsigned long raw);
#pragma aux player_strafe_present parm [ecx] value [eax] modify exact [eax];
int player_strafe_present(unsigned long raw)
{
    return (signed char)raw != 0;
}
