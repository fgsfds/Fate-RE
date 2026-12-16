typedef union {
    unsigned long value;
    unsigned char bytes[4];
} DescriptorMode;

extern unsigned descriptor_count;
extern DescriptorMode *descriptor_modes;
extern int isatty(int);
#pragma aux isatty modify exact [eax];

/* Preserve the original registers for mode table addressing and the flag byte. */
extern int keep_mode_offset(int);
#pragma aux keep_mode_offset = parm [ebx] value [ebx] modify exact [];
extern unsigned char keep_mode_flags(unsigned char);
#pragma aux keep_mode_flags = parm [cl] value [cl] modify exact [];
extern unsigned char keep_detected_flags(unsigned char);
#pragma aux keep_detected_flags = parm [ch] value [ch] modify exact [];
extern int keep_descriptor_index(int);
#pragma aux keep_descriptor_index = parm [edx] value [edx] modify exact [];
extern DescriptorMode *keep_mode_table(DescriptorMode *);
#pragma aux keep_mode_table = parm [eax] value [eax] modify exact [];
extern unsigned long keep_new_mode(unsigned long);
#pragma aux keep_new_mode = parm [ebx] value [ebx] modify exact [];

unsigned long get_io_mode(int descriptor)
{
    if ((unsigned)descriptor >= descriptor_count)
        return 0;
    if (descriptor <= 5) {
        int offset = keep_mode_offset(descriptor);
        DescriptorMode *table = keep_mode_table(descriptor_modes);
        DescriptorMode *mode;
        unsigned char flags;
        offset = keep_mode_offset(offset * sizeof(DescriptorMode));
        mode = (DescriptorMode *)((unsigned char *)table + offset);
        flags = keep_mode_flags(mode->bytes[1]);
        if (!(flags & 0x40)) {
            mode->bytes[1] = keep_detected_flags(flags) | 0x40;
            if (isatty(descriptor))
                ((DescriptorMode *)((unsigned char *)descriptor_modes + offset))->bytes[1] |= 0x20;
        }
    }
    return keep_mode_table(descriptor_modes)[keep_descriptor_index(descriptor)].value;
}

void set_io_mode(int descriptor, DescriptorMode mode)
{
    unsigned long value;
    int offset;
    DescriptorMode *table;
    mode.bytes[1] |= 0x40;
    value = keep_new_mode(mode.value);
    offset = keep_descriptor_index(descriptor);
    table = keep_mode_table(descriptor_modes);
    offset = keep_descriptor_index(offset * sizeof(DescriptorMode));
    ((DescriptorMode *)((unsigned char *)table + offset))->value = value;
}

/* DOS close reports failure in carry. Move it to the sign bit. */
extern int dos_close_descriptor(int, int);
#pragma aux dos_close_descriptor = "mov ah,3eh" "int 21h" "rcl eax,1" "ror eax,1" parm [eax] [ebx] value [eax] modify exact [eax];
extern void reset_descriptor_mode(DescriptorMode, int);
#pragma aux reset_descriptor_mode "set_io_mode_" parm [edx] [eax] modify exact [eax edx];
extern void set_errno(int);
#pragma aux set_errno modify exact [eax];

int close_descriptor(int descriptor)
{
    int saved = keep_descriptor_index(descriptor);
    DescriptorMode mode;
    if (dos_close_descriptor(descriptor, descriptor) >= 0) {
        mode.value = 0;
        reset_descriptor_mode(mode, keep_descriptor_index(saved));
        return 0;
    }
    set_errno(4);
    return -1;
}

/* Preserve the standalone tail entry used by the C runtime. */
extern int dos_remove_transfer(const char *);
#pragma aux dos_remove_transfer "remove_file_dos_" aborts modify exact [eax];
int remove(const char *filename)
{
    return dos_remove_transfer(filename);
}

/* DOS function 41h expects the filename in DS:EDX. */
extern int dos_remove_file(const char *, const char *);
#pragma aux dos_remove_file = "mov ah,41h" "int 21h" "rcl eax,1" "ror eax,1" parm [eax] [edx] value [eax] modify exact [eax edx];
extern int set_dos_errno(int);
#pragma aux set_dos_errno modify exact [eax];

int remove_file_dos(const char *filename)
{
    int status = dos_remove_file(filename, filename);
    if (status < 0)
        return set_dos_errno(status & 0xffff);
    return 0;
}

/* DOS ioctl 4400h returns the device flags in DX. */
extern int dos_device_flags(int, int);
#pragma aux dos_device_flags = "mov al,0" "mov ah,44h" "int 21h" "rcl edx,1" "ror edx,1" parm [eax] [ebx] value [edx] modify exact [eax ecx edx];
int isatty(int);
#pragma aux isatty parm routine [eax] modify exact [eax];
int isatty(int descriptor)
{
    return (dos_device_flags(descriptor, descriptor) & 0x80) != 0;
}

/* DOS read takes the descriptor in BX, size in CX and destination in DS:EDX. */
extern int dos_read_descriptor(int, void *, unsigned, int);
#pragma aux dos_read_descriptor = "mov ah,3fh" "int 21h" "rcl eax,1" "ror eax,1" parm [eax] [edx] [ecx] [ebx] value [eax] modify exact [eax];
extern void keep_read_status(int);
#pragma aux keep_read_status = parm [edx] modify exact [];
int read_descriptor_raw(int, void *, unsigned);
#pragma aux read_descriptor_raw modify exact [eax ebx edx];
int read_descriptor_raw(int descriptor, void *buffer, unsigned size)
{
    int status = dos_read_descriptor(descriptor, buffer, size, descriptor);
    keep_read_status(status);
    if (status < 0)
        return set_dos_errno(status & 0xffff);
    return status;
}

extern int pending_console_char;
extern int clear_value_in_edx(int);
#pragma aux clear_value_in_edx = parm [edx] value [edx] modify exact [];
/* DOS input service 01h echoes the character, while 08h reads without echo. */
extern unsigned dos_read_console(unsigned char);
#pragma aux dos_read_console = "int 21h" parm [ah] value [eax] modify exact [eax];
int read_console_character(void);
#pragma aux read_console_character modify exact [eax];
int read_console_character(void)
{
    int zero = clear_value_in_edx(0);
    int key = pending_console_char;
    pending_console_char = zero;
    if (!key)
        return dos_read_console(1) & 0xff;
    return key;
}

int getch(void);
#pragma aux getch modify exact [eax];
int getch(void)
{
    int zero = clear_value_in_edx(0);
    int key = pending_console_char;
    pending_console_char = zero;
    if (!key)
        return dos_read_console(8) & 0xff;
    return key;
}

extern long lseek(int, long, int);
#pragma aux lseek modify exact [eax edx ebx];
extern int initial_origin_in_ebx(int);
#pragma aux initial_origin_in_ebx = parm [ebx] value [ebx] modify exact [];
extern int descriptor_in_ecx(int);
#pragma aux descriptor_in_ecx = parm [ecx] value [ecx] modify exact [];
extern long position_in_esi(long);
#pragma aux position_in_esi = parm [esi] value [esi] modify exact [];
extern long position_in_edi(long);
#pragma aux position_in_edi = parm [edi] value [edi] modify exact [];
long filelength(int descriptor);
#pragma aux filelength modify exact [eax];
long filelength(int descriptor)
{
    int handle = descriptor_in_ecx(descriptor);
    int origin = initial_origin_in_ebx(1);
    long position = lseek(descriptor, 0, origin);
    long saved = position_in_esi(position);
    long length;
    if (position == -1)
        return position;
    length = position_in_edi(lseek(handle, 0, 2));
    lseek(handle, saved, 0);
    return length;
}

/* Copy a byte after the text reader has excluded EOF and carriage return. */
extern unsigned long read_ax(void);
#pragma aux read_ax = value [eax] modify exact [];
extern unsigned long read_bx(void);
#pragma aux read_bx = value [ebx] modify exact [];
extern unsigned long read_dx(void);
#pragma aux read_dx = value [edx] modify exact [];
extern unsigned long read_si(void);
#pragma aux read_si = value [esi] modify exact [];
extern unsigned long read_di(void);
#pragma aux read_di = value [edi] modify exact [];
extern unsigned long read_bp(void);
#pragma aux read_bp = value [ebp] modify exact [];
extern unsigned char read_cl(void);
#pragma aux read_cl = value [cl] modify exact [];
extern void put_cl(unsigned char);
#pragma aux put_cl = parm [cl] modify exact [];
extern void put_ax(unsigned long);
#pragma aux put_ax = parm [eax] modify exact [];
extern void put_bx(unsigned long);
#pragma aux put_bx = parm [ebx] modify exact [];
extern void put_dx(unsigned long);
#pragma aux put_dx = parm [edx] modify exact [];
extern void put_si(unsigned long);
#pragma aux put_si = parm [esi] modify exact [];
extern void put_di(unsigned long);
#pragma aux put_di = parm [edi] modify exact [];

void copy_read_text_byte(void);
#pragma aux copy_read_text_byte modify exact [eax ebx ecx edx esi edi] aborts;
void copy_read_text_byte(void)
{
    put_bx(read_dx());
    put_si(read_si() + 1UL);
    put_cl(*(const volatile unsigned char *)read_ax());
    put_dx(read_dx() + 1UL);
    *(volatile unsigned char *)(read_bp() + read_bx()) = read_cl();
    put_ax(read_ax() + 1UL);
    put_di(read_di() + 1UL);
}

extern unsigned char read_bl(void);
#pragma aux read_bl = value [bl] modify exact [];
extern void put_bl(unsigned char);
#pragma aux put_bl = parm [bl] modify exact [];

/* Classify DOS EOF and carriage return before translating a byte. */
int classify_read_text_byte(void);
#pragma aux classify_read_text_byte value [eax] modify exact [eax ebx];
int classify_read_text_byte(void)
{
    put_bl(*(const volatile unsigned char *)read_ax());
    if (read_bl() == 0x1a)
        return 1;
    if (read_bl() == 0x0d)
        return 2;
    return 0;
}

/* Rewind unread bytes after the DOS text EOF marker. */
void rewind_read_text_eof(void);
#pragma aux rewind_read_text_eof modify exact [eax ebx edx] aborts;
void rewind_read_text_eof(void)
{
    put_dx(read_di());
    put_dx(read_dx() - read_bp());
    put_bx(1);
    put_dx(read_dx() + 1UL);
    lseek((int)read_ax(), (long)read_dx(), (int)read_bx());
    put_ax(read_si());
}

/* DOS ignores leading spaces in the filename passed to the open service. */
void skip_dos_path_spaces(const char *path);
#pragma aux skip_dos_path_spaces parm [esi] modify exact [esi] aborts;
void skip_dos_path_spaces(const char *path)
{
    while (*path == ' ')
        ++path;
    put_si((unsigned long)path);
}

extern unsigned char read_al(void);
#pragma aux read_al = value [al] modify exact [];
extern unsigned char read_dl(void);
#pragma aux read_dl = value [dl] modify exact [];
extern void put_al(unsigned char);
#pragma aux put_al = parm [al] modify exact [];

/* Combine the DOS access bits with the sharing byte for an open request. */
void combine_dos_open_mode(unsigned long access, unsigned long share);
#pragma aux combine_dos_open_mode parm [eax] [edx] modify exact [eax] aborts;
void combine_dos_open_mode(unsigned long access, unsigned long share)
{
    put_ax(read_ax() & 0x83UL);
    put_al(read_al() | read_dl());
}

extern unsigned long read_di(void);
#pragma aux read_di = value [edi] modify exact [];
extern void put_di(unsigned long);
#pragma aux put_di = parm [edi] modify exact [];
extern void put_ah(unsigned char);
#pragma aux put_ah = parm [ah] modify exact [];
/* DOS open returns the handle or an error, with carry encoded in the sign. */
extern void dos_handle_service(void);
#pragma aux dos_handle_service = "int 21h" "rcl eax,1" "ror eax,1" modify exact [eax];

void open_existing_dos_file(void);
#pragma aux open_existing_dos_file modify exact [eax edx edi] aborts;
void open_existing_dos_file(void)
{
    put_dx(read_si());
    put_di(~0UL);
    put_ah(0x3d);
    dos_handle_service();
}

/* Retain the low word as the handle only on a successful DOS open. */
void select_open_dos_handle(void);
#pragma aux select_open_dos_handle modify exact [edi] aborts;
void select_open_dos_handle(void)
{
    if ((long)read_ax() >= 0)
        put_di((unsigned short)read_ax());
}

extern unsigned char open_access_flags(void);
#pragma aux open_access_flags = value [dh] modify exact [];
/* Check whether an existing handle needs the nonterminal access checks. */
int check_existing_dos_handle(void);
#pragma aux check_existing_dos_handle value [eax] modify exact [eax];
int check_existing_dos_handle(void)
{
    if (!(open_access_flags() & 3) || read_di() == ~0UL)
        return 0;
    return !isatty((int)read_di());
}

/* Close an existing file before reporting an incompatible open mode. */
void reject_existing_dos_file(void);
#pragma aux reject_existing_dos_file modify exact [eax ebx] aborts;
void reject_existing_dos_file(void)
{
    put_bx(read_di());
    put_ah(0x3e);
    dos_handle_service();
    set_errno(7);
    put_ax(~0UL);
}

extern unsigned long read_cx(void);
#pragma aux read_cx = value [ecx] modify exact [];
extern void put_cx(unsigned long);
#pragma aux put_cx = parm [ecx] modify exact [];

/* A zero-length DOS write truncates the file at its current position. */
void truncate_open_dos_file(void *buffer);
#pragma aux truncate_open_dos_file parm [edx] modify exact [eax ebx ecx] aborts;
void truncate_open_dos_file(void *buffer)
{
    put_bx(read_di());
    put_cx(0);
    put_ah(0x40);
    dos_handle_service();
}

/* Create a DOS file using the low attribute byte and the saved path. */
void create_open_dos_file(void);
#pragma aux create_open_dos_file modify exact [eax ecx edx] aborts;
void create_open_dos_file(void)
{
    put_dx(read_si());
    put_cx(read_cx() & 0xffUL);
    put_ah(0x3c);
    dos_handle_service();
}

extern unsigned short read_si_word(void);
#pragma aux read_si_word = value [si] modify exact [];
extern void put_ax_word(unsigned short);
#pragma aux put_ax_word = parm [ax] modify exact [];

/* Translate the low DOS error word to the runtime error code. */
void translate_read_dos_error(void);
#pragma aux translate_read_dos_error modify exact [eax] aborts;
void translate_read_dos_error(void)
{
    put_ax(0);
    put_ax_word(read_si_word());
    set_dos_errno((int)read_ax());
}

extern unsigned long file_creation_mask;
/* Apply the default permissions and DOS read-only attribute for a new file. */
void prepare_dos_creation_attributes(void);
#pragma aux prepare_dos_creation_attributes modify exact [eax ecx] aborts;
void prepare_dos_creation_attributes(void)
{
    if (!read_ax())
        put_ax(0x180);
    put_ax(read_ax() ^ file_creation_mask);
    put_cx(0);
    if (!(read_al() & 0x80))
        put_cx(1);
}

extern unsigned char read_dh(void);
#pragma aux read_dh = value [dh] modify exact [];
extern void put_dh(unsigned char);
#pragma aux put_dh = parm [dh] modify exact [];
/* Combine the DOS access flags with the terminal status. */
void derive_dos_handle_flags(void);
#pragma aux derive_dos_handle_flags modify exact [eax edx] aborts;
void derive_dos_handle_flags(void)
{
    put_al(read_al() & 0x3c);
    put_dx(read_ax());
    if (isatty((int)read_di()))
        put_dh(read_dh() | 0x20);
}

extern unsigned char read_dl(void);
#pragma aux read_dl = value [dl] modify exact [];
extern void put_dl(unsigned char);
#pragma aux put_dl = parm [dl] modify exact [];
/* Set the access and translation flags for the opened descriptor. */
void apply_dos_access_mode(unsigned mode);
#pragma aux apply_dos_access_mode parm [eax] modify exact [eax edx] aborts;
void apply_dos_access_mode(unsigned mode)
{
    if (mode == 2)
        put_dl(read_dl() | 3);
    if (mode == 0)
        put_dl(read_dl() | 1);
    if (mode == 1)
        put_dl(read_dl() | 2);
    put_ax(read_dx());
    put_al(read_al() | 0x40);
}

extern unsigned char read_bl(void);
#pragma aux read_bl = value [bl] modify exact [];
extern unsigned long default_translation_mode;
void select_dos_translation(void);
#pragma aux select_dos_translation modify exact [edx] aborts;
void select_dos_translation(void)
{
    if (read_bl() & 3) {
        if (!(read_bl() & 2))
            return;
    } else if (default_translation_mode != 0x200UL) {
        return;
    }
    put_dx(read_ax());
}

/* Read into the current DOS buffer, preserving the carry result in EAX. */
void read_dos_buffer(void);
#pragma aux read_dos_buffer modify exact [eax edx] aborts;
void read_dos_buffer(void)
{
    put_dx(read_bp());
    put_ah(0x3f);
    dos_handle_service();
}

extern unsigned short read_bx_word(void);
#pragma aux read_bx_word = value [bx] modify exact [];
/* Translate a DOS read failure returned in the low word of EBX. */
void translate_text_dos_error(void);
#pragma aux translate_text_dos_error modify exact [eax] aborts;
void translate_text_dos_error(void)
{
    put_ax(0);
    put_ax_word(read_bx_word());
    set_dos_errno((int)read_ax());
}
