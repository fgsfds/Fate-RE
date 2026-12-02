/* Isolated field and flag operations from the vertical velocity selection. */
extern volatile long vertical_target_clock;
extern volatile long vertical_target_deadline[16], vertical_target_z[16];
extern volatile unsigned long vertical_target_velocity[16];

/* EBP contains the real clock or Z value loaded by the owner at each use. */
extern long vertical_target_ebp(void);
#pragma aux vertical_target_ebp = "" value [ebp] modify exact [];

#define SIGNED_AT(array,offset) (*(volatile long *)((volatile unsigned char *)&(array)+(offset)))
#define UNSIGNED_AT(array,offset) (*(volatile unsigned long *)((volatile unsigned char *)&(array)+(offset)))

long vertical_target_load_clock(void);
#pragma aux vertical_target_load_clock value [ebp];
long vertical_target_load_clock(void)
{
    return vertical_target_clock;
}

/* The live EDX byte offset equals four times the valid player slot. */
int vertical_target_before_deadline(unsigned long offset);
#pragma aux vertical_target_before_deadline parm [edx] value [eax] modify exact [eax];
int vertical_target_before_deadline(unsigned long offset)
{
    long clock=vertical_target_ebp();
    return clock<SIGNED_AT(vertical_target_deadline,offset);
}

long vertical_target_load_z(unsigned long offset);
#pragma aux vertical_target_load_z parm [edx] value [ebp];
long vertical_target_load_z(unsigned long offset)
{
    return SIGNED_AT(vertical_target_z,offset);
}

int vertical_target_above_z(long target);
#pragma aux vertical_target_above_z parm [edi] value [eax] modify exact [eax];
int vertical_target_above_z(long target)
{
    return target>vertical_target_ebp();
}

/* The velocity word preserves its signed representation across dword wrapping. */
void vertical_target_add_acceleration(unsigned long offset);
#pragma aux vertical_target_add_acceleration parm [edx] modify exact [];
void vertical_target_add_acceleration(unsigned long offset)
{
    UNSIGNED_AT(vertical_target_velocity,offset)+=0x60UL;
}

/* EBX already contains the target; EBP still contains the real current Z. */
unsigned long vertical_target_delta(unsigned long target);
#pragma aux vertical_target_delta parm [ebx] value [ebx] modify exact [ebx];
unsigned long vertical_target_delta(unsigned long target)
{
    return target-(unsigned long)vertical_target_ebp();
}
