/* Read the graphics action and pattern mode in the registers used by spans. */
extern unsigned short drawing_action, pattern_transparent;

unsigned action_in_ebx(void);
#pragma aux action_in_ebx value [ebx] modify exact [ebx];
unsigned action_in_ebx(void) { return drawing_action; }

unsigned action_in_esi(void);
#pragma aux action_in_esi value [esi] modify exact [esi];
unsigned action_in_esi(void) { return drawing_action; }

int drawing_is_replace(void);
#pragma aux drawing_is_replace modify exact [eax];
int drawing_is_replace(void) { return drawing_action == 0; }

unsigned char pattern_is_opaque(void);
#pragma aux pattern_is_opaque value [al] modify exact [eax];
unsigned char pattern_is_opaque(void) { return pattern_transparent == 0; }
