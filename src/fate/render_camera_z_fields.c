/* Read the prior Z sample and subtract it in the owner's genuine registers. */
extern volatile long previous_z[16];
long camera_prior_z(long);
#pragma aux camera_prior_z parm [esi] value [ebp];
long camera_prior_z(long player) { return previous_z[player]; }
extern unsigned long camera_previous_ebp(void);
#pragma aux camera_previous_ebp = "" value [ebp] modify exact [];
unsigned long camera_z_delta(unsigned long);
#pragma aux camera_z_delta parm [eax] value [eax] modify exact [eax];
unsigned long camera_z_delta(unsigned long current) { return current - camera_previous_ebp(); }
