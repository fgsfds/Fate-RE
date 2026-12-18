/* Reset the PCX buffer cursor and test whether a full buffer was written.
 * The capture paths use the comparison flags directly. */
extern void reset_capture_cursor(unsigned);
#pragma aux reset_capture_cursor = "" parm [edi] modify exact [edi];

int capture_flush_complete(int);
#pragma aux capture_flush_complete parm [eax] value [eax] modify exact [eax edi];
int capture_flush_complete(int written)
{
    reset_capture_cursor(0);
    return written >= 4096;
}
