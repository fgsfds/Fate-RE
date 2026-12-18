/* Preserve stream status while printf emits characters through its callback. */
typedef struct {
    char *current;
    unsigned pending;
    char *buffer;
    union {
        unsigned word;
        struct { unsigned char status, mode; } bytes;
    } flags;
} FormatStream;

typedef void (*StreamWriter)(void *, int);
extern void stream_format_putc(void *, int);
extern void allocate_stream_buffer(FormatStream *);
#pragma aux allocate_stream_buffer parm [eax] modify exact [eax];
extern int format_engine(FormatStream *, const char *, void *, StreamWriter);
#pragma aux format_engine modify exact [eax ebx ecx edx];
extern void flush_stream(FormatStream *);
#pragma aux flush_stream parm [eax] modify exact [eax];

/* Preserve the formatter's original byte registers and saved status in EBP. */
extern void reserve_stream_frame(void);
#pragma aux reserve_stream_frame = "push ebp" modify exact [esi];
extern void stream_in_esi(FormatStream *);
#pragma aux stream_in_esi = parm [esi] modify exact [];
extern unsigned char begin_stream_format(FormatStream *);
#pragma aux begin_stream_format = "mov ebp,[eax+0ch]" \
    "mov ah,[eax+0ch]" \
    parm [eax] value [ah] modify exact [eax ecx esi];
extern char *buffer_in_ecx(char *);
#pragma aux buffer_in_ecx = "" parm [ecx] value [ecx] modify exact [];
extern void mask_saved_flags(void);
#pragma aux mask_saved_flags = "and ebp,30h" modify exact [];
extern FormatStream *active_stream(void);
#pragma aux active_stream = value [esi] modify exact [];
/* Bind the flush argument after restoring the mode byte. */
extern FormatStream *stream_in_eax(FormatStream *);
#pragma aux stream_in_eax = parm [eax] value [eax] modify exact [];

extern char *original_buffer(void);
#pragma aux original_buffer = value [ecx] modify exact [];
extern unsigned char mode_in_cl(unsigned char);
#pragma aux mode_in_cl = parm [cl] value [cl] modify exact [];
extern void zero_in_edi(unsigned);
#pragma aux zero_in_edi = parm [edi] modify exact [];
extern void mode_in_ch(unsigned char);
#pragma aux mode_in_ch = parm [ch] modify exact [];
extern unsigned char mode_from_ch(void);
#pragma aux mode_from_ch = value [ch] modify exact [];
extern void mode_in_al(unsigned char);
#pragma aux mode_in_al = parm [al] modify exact [];
extern unsigned char mode_from_al(void);
#pragma aux mode_from_al = value [al] modify exact [];
extern void one_in_edi(unsigned);
#pragma aux one_in_edi = parm [edi] modify exact [];
extern int mode_changed(void);
#pragma aux mode_changed = value [edi] modify exact [];
extern const char *original_format(void);
#pragma aux original_format = value [edx] modify exact [];
extern void *original_arguments(void);
#pragma aux original_arguments = value [ebx] modify exact [];
extern int count_in_edx(int);
#pragma aux count_in_edx = parm [edx] value [edx] modify exact [];
extern void callback_in_ecx(StreamWriter);
#pragma aux callback_in_ecx = parm [ecx] modify exact [];
extern StreamWriter current_callback(void);
#pragma aux current_callback = value [ecx] modify exact [];

extern unsigned char mode_in_ah(unsigned char);
#pragma aux mode_in_ah = parm [ah] value [ah] modify exact [];
extern unsigned char mode_from_ah(void);
#pragma aux mode_from_ah = value [ah] modify exact [];
extern unsigned char mode_from_bl(void);
#pragma aux mode_from_bl = value [bl] modify exact [];
/* Conservatively reserve EAX until the mode has been restored. */
extern unsigned char restored_mode_in_bl(unsigned char);
#pragma aux restored_mode_in_bl = parm [bl] value [bl] modify exact [eax];
extern unsigned char mode_in_bl(unsigned char);
#pragma aux mode_in_bl = parm [bl] value [bl] modify exact [];
extern void status_in_edi(unsigned);
#pragma aux status_in_edi = parm [edi] modify exact [];
extern unsigned status_from_edi(void);
#pragma aux status_from_edi = value [edi] modify exact [];
extern unsigned saved_status(void);
#pragma aux saved_status = value [ebp] modify exact [];
extern int count_from_edx(void);
#pragma aux count_from_edx = value [edx] modify exact [];
extern void restore_status_frame(void);
#pragma aux restore_status_frame = "pop ebp" modify exact [];

int write_stream_format(FormatStream *, const char *, void *);
#pragma aux write_stream_format modify exact [eax ebx edx];
int write_stream_format(FormatStream *stream, const char *format, void *args)
{
    unsigned char mode;
    unsigned status;
    FormatStream *flush_target;
    int count;

    reserve_stream_frame();
    stream_in_esi(stream);
    mode_in_ah(begin_stream_format(stream));
    buffer_in_ecx(active_stream()->buffer);
    mode_in_ah(mode_from_ah() & 0xcf);
    mask_saved_flags();
    active_stream()->flags.bytes.status = mode_from_ah();
    if (!original_buffer())
        allocate_stream_buffer(active_stream());
    mode = mode_in_cl(active_stream()->flags.bytes.mode);
    zero_in_edi(0);
    if (mode & 4) {
        mode_in_ch(mode);
        mode_in_ch(mode_from_ch() & 0xfa);
        mode_in_al(mode_from_ch());
        active_stream()->flags.bytes.mode = mode_from_ch();
        mode_in_al(mode_from_al() | 1);
        one_in_edi(1);
        active_stream()->flags.bytes.mode = mode_from_al();
    }

    callback_in_ecx(stream_format_putc);
    count_in_edx(format_engine(stream_in_eax(active_stream()), original_format(), original_arguments(), current_callback()));
    if (mode_changed()) {
        mode_in_ah(active_stream()->flags.bytes.mode);
        mode_in_ah(mode_from_ah() & 0xfa);
        mode_in_bl(mode_from_ah());
        *(volatile unsigned char *)&active_stream()->flags.bytes.mode = mode_from_ah();
        mode = restored_mode_in_bl(mode_from_bl() | 4);
        flush_target = stream_in_eax(active_stream());
        active_stream()->flags.bytes.mode = mode;
        flush_stream(flush_target);
    }

    if (active_stream()->flags.bytes.status & 0x20)
        count_in_edx(-1);
    status_in_edi(active_stream()->flags.word);
    status_in_edi(status_from_edi() | saved_status());
    status = status_from_edi();
    count = count_from_edx();
    active_stream()->flags.word = status;
    restore_status_frame();
    return count;
}
