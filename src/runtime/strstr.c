extern unsigned char pattern_in_dl(unsigned char);
#pragma aux pattern_in_dl = "" parm [dl] value [dl] modify exact [];
/* Search a NUL-terminated string using the Watcom near-string convention.
   Watcom owns EBX/ECX/ESI/EDI preservation; EBP and real scratch storage stay
   explicit because the existing search helpers address that saved frame. */
extern void begin_search(void);
#pragma aux begin_search = "push ebp" "sub esp,4" \
    modify exact [];
extern const char *save_haystack(const char *, const char *);
#pragma aux save_haystack = parm [esi] [edx] value [edx] modify exact [esi];
extern void search_cursor(const char *);
#pragma aux search_cursor = parm [esi] modify exact [esi];
extern void search_pattern(const char *);
#pragma aux search_pattern = parm [ebx] modify exact [ebx];
extern const char *needle_argument(void);
#pragma aux needle_argument = value [edx] modify exact [];
extern char *current_haystack(void);
#pragma aux current_haystack = value [esi] modify exact [];
/* Two characters per iteration, stopping at the first NUL or match.
 * The encoded branches keep the original short jumps and first near jump.
 */
extern unsigned char scan_in_al(unsigned char);
#pragma aux scan_in_al = parm [al] value [al] modify exact [];
extern void scan_first_test(void);
#pragma aux scan_first_test = 0x3a 0xc2 "db 74h,16h" /* marker-rel8 +2,+3 */ \
    "cmp al,0" 0x0f 0x84 0x0c 0x00 0x00 0x00 /* marker-rel32 +2,+2 */ modify exact [];
extern void scan_second_test(void);
#pragma aux scan_second_test = 0x3a 0xc2 "db 74h,07h" /* marker-rel8 +1,+2 */ modify exact [];
extern void scan_end_test(void);
#pragma aux scan_end_test = "cmp al,0" "db 75h,0e6h" /* marker-rel8 -3,-2 */ \
    0x2b 0xf6 modify exact [esi];
/* The two SCAS paths return the found address in EDI, or zero on exhaustion.
 * The overlapping TEST skips the fallback register move on a successful scan.
 */
#define FIND_BYTE "push es" 0xe3 0x0b 0x8c 0xda 0x8e 0xc2 \
    "repne scasb" 0x75 0x03 "dec edi" 0x66 0xa9 "mov edi,ecx" "pop es"
extern const char *pattern(void);
#pragma aux pattern = value [ebx] modify exact [];
extern void scan_at(const char *);
#pragma aux scan_at = parm [edi] modify exact [edi];
extern void scan_count(int);
#pragma aux scan_count = parm [ecx] modify exact [ecx];
extern void scan_byte(unsigned char);
#pragma aux scan_byte = parm [al] modify exact [al];
extern void scan_haystack_end(void);
#pragma aux scan_haystack_end = FIND_BYTE \
    "mov [esp],edi" modify exact [eax ecx edx edi];
extern unsigned strlen(const char *);
#pragma intrinsic(strlen)
extern void begin_needle_scan(void);
#pragma aux begin_needle_scan = "push es" 0x8c 0xd8 0x8e 0xc0 modify exact [];
extern void finish_needle_scan(void);
#pragma aux finish_needle_scan = "pop es" "mov ebp,ecx" modify exact [];
extern const char *scan_position(void);
#pragma aux scan_position = value [edi] modify exact [];
extern char *haystack_end(void);
#pragma aux haystack_end = "mov ecx,[esp]" value [ecx] modify exact [ecx];
extern int needle_length(void);
#pragma aux needle_length = value [ebp] modify exact [];
extern const char *find_candidate(void);
#pragma aux find_candidate = FIND_BYTE \
    "mov edx,edi" value [edi] modify exact [eax ecx edx edi];
/* The intrinsic uses ES:EDI and DS:ESI. Restore ES on both outcomes. */
extern int memcmp(const void *, const void *, unsigned);
#pragma intrinsic(memcmp)
extern void begin_candidate_compare(void);
#pragma aux begin_candidate_compare = "push es" 0x8c 0xd8 0x8e 0xc0 modify exact [];
extern int finish_candidate_compare(int);
#pragma aux finish_candidate_compare = "pop es" parm [eax] value [eax] modify exact [];
extern const char *compare_left(void);
#pragma aux compare_left = value [esi] modify exact [];
extern const char *compare_right(void);
#pragma aux compare_right = value [edi] modify exact [];
extern unsigned compare_length(void);
#pragma aux compare_length = value [ecx] modify exact [];
extern char *candidate(void);
#pragma aux candidate = value [edx] modify exact [];
extern char *finish_search(char *);
#pragma aux finish_search = "add esp,4" "pop ebp" \
    parm [eax] value [eax] modify exact [];

char *strstr(const char *, const char *);
#pragma aux strstr modify exact [eax edx];
char *strstr(const char *haystack, const char *needle)
{
    char *result;

    begin_search();
    needle = save_haystack(haystack, needle);
    search_pattern(needle);
    if (!*needle_argument()) {
single_result_path:
        result = current_haystack();
        goto done;
    }
    if (!*(needle_argument() + 1)) {
        pattern_in_dl(*pattern());
        scan_in_al(*(const volatile unsigned char *)current_haystack());
        scan_first_test();
        search_cursor(current_haystack() + 1);
        scan_in_al(*(const volatile unsigned char *)current_haystack());
        scan_second_test();
        search_cursor(current_haystack() + 1);
        scan_end_test();
        goto single_result_path;
    }

    /* Locate the terminator once, then compare only complete candidates. */
    scan_count(-1);
    scan_at(current_haystack());
    scan_byte(0);
    scan_haystack_end();
    scan_at(pattern());
    begin_needle_scan();
    scan_count((int)strlen(scan_position()));
    finish_needle_scan();
    for (;;) {
        if (haystack_end() - current_haystack() < needle_length())
            break;
        scan_at(current_haystack());
        scan_byte(*pattern());
        if (!find_candidate())
            break;
        search_cursor(scan_position());
        scan_count(needle_length());
        scan_at(pattern());
        begin_candidate_compare();
        if (!finish_candidate_compare(memcmp(compare_left(), compare_right(), compare_length()))) {
            result = candidate();
            goto done;
        }
        search_cursor(candidate() + 1);
    }
    result = 0;

done:
    return finish_search(result);
}
