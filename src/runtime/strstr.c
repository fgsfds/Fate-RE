extern const char *compare_left(const char *);
#pragma aux compare_left = parm [esi] value [esi] modify exact [];
extern unsigned char pattern_in_dl(unsigned char);
#pragma aux pattern_in_dl = "" parm [dl] value [dl] modify exact [];
extern void search_cursor(const char *);
#pragma aux search_cursor = parm [esi] modify exact [esi];
extern char *current_haystack(void);
#pragma aux current_haystack = value [esi] modify exact [];

/* Both WCC386 releases shorten the first zero test in intrinsic strchr.
 * Preserve the 10.0a library's two-byte scan and its near exit.
 */
extern unsigned char scan_in_al(unsigned char);
#pragma aux scan_in_al = parm [al] value [al] modify exact [];
extern void scan_first_test(void);
#pragma aux scan_first_test = 0x3a 0xc2 "db 74h,16h" /* marker-rel8 +2,+3 */ \
    "cmp al,0" 0x0f 0x84 0x0c 0x00 0x00 0x00 /* marker-rel32 +2,+2 */ modify exact [esi];
extern void scan_second_test(void);
#pragma aux scan_second_test = 0x3a 0xc2 "db 74h,07h" /* marker-rel8 +1,+2 */ modify exact [];
extern void scan_end_test(void);
#pragma aux scan_end_test = "cmp al,0" "db 75h,0e6h" /* marker-rel8 -3,-2 */ \
    0x2b 0xf6 modify exact [esi];

extern unsigned strlen(const char *);
extern void *memchr(const void *, int, unsigned);
extern int memcmp(const void *, const void *, unsigned);
#pragma intrinsic(memchr,strlen,memcmp)

char *strstr(const char *text, const char *pattern)
{
    const char *end;
    int available;
    int length;

    if (!*pattern)
        return (char *)text;
    if (!pattern[1]) {
        pattern_in_dl(*pattern);
        scan_in_al(*(const volatile unsigned char *)text);
        scan_first_test();
        search_cursor(current_haystack() + 1);
        scan_in_al(*(const volatile unsigned char *)current_haystack());
        scan_second_test();
        search_cursor(current_haystack() + 1);
        scan_end_test();
        return current_haystack();
    }

    /* Scan once for the terminator, then compare each candidate. */
    end = memchr(text, 0, ~0u);
    length = strlen(pattern);
    for (;;) {
        available = end - text;
        if (available < length)
            break;
        text = memchr(text, *pattern, available);
        if (!text)
            break;
        if (!memcmp(compare_left(text), pattern, length))
            return (char *)text;
        ++text;
    }
    return 0;
}
