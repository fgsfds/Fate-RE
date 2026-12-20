/* Build Engine & Tools copyright (c) 1993-1997 Ken Silverman. See BUILDLIC.TXT. */

/* Standalone ABI oracle for check_tile_view_modes.py. The complete
 * setviewtotile function now emits all 42 bytes of these mode saves.
 * This independent CALL/RET version contributes no executable bytes. */
extern volatile long restored_stereo_mode;
extern volatile unsigned char chainstat;
extern volatile long saved_stereo_mode[], saved_chainstat[];
typedef union { long full; unsigned char low; } ModeBits;
long tile_modes_context(long);
#pragma aux tile_modes_context parm [eax] value [ebx] modify exact [ebx];
long tile_modes_context(long depth)
{
    ModeBits value;
    value.full=restored_stereo_mode;
    saved_stereo_mode[depth]=value.full;
    value.full=0;
    restored_stereo_mode=value.full;
    value.low=chainstat;
    saved_chainstat[depth]=value.full;
    value.low=0;
    chainstat=value.low;
    return value.full;
}
