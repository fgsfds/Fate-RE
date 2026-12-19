/* Watcom's segmented-memory concatenation intrinsic. The original entry
   preserves ES and uses DS for the destination scan. */
extern char *strcat(char *, const char *);
#pragma intrinsic(strcat)
extern void destination_in_edi(char *);
#pragma aux destination_in_edi = parm [edi] modify exact [];

char *runtime_strcat_segmented(char *destination, const char *source)
{
    destination_in_edi(destination);
    return strcat(destination, source);
}
