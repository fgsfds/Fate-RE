/* Exact register-level C for the profile-one sidestep transform slice. */
typedef unsigned long U32;

void profile_one_sidestep_transform(long dx, long dy, int action,
                                    long *out_dx, long *out_dy);
#pragma aux profile_one_sidestep_transform parm [edx] [ebx] [eax] [ecx] [esi] \
    modify exact [edx ebx];

void profile_one_sidestep_transform(long dx, long dy, int action,
                                    long *out_dx, long *out_dy)
{
    dx = (long)((U32)dx << 3);
    dy = (long)((U32)dy << 3);
    if (action == 2) {
        dx = (long)(-(U32)dx);
        dy = (long)(-(U32)dy);
    }
    *out_dx = dx;
    *out_dy = dy;
}
