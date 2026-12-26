/* Partial compiler contexts for opening DOS files. */
extern int isatty(int);
#pragma aux isatty modify exact [eax];

extern void set_errno(int);
#pragma aux set_errno modify exact [eax];

extern unsigned long read_ax(void);
#pragma aux read_ax = value [eax] modify exact [];
extern unsigned long read_dx(void);
#pragma aux read_dx = value [edx] modify exact [];
extern unsigned long read_si(void);
#pragma aux read_si = value [esi] modify exact [];
extern void put_ax(unsigned long);
#pragma aux put_ax = parm [eax] modify exact [];
extern void put_bx(unsigned long);
#pragma aux put_bx = parm [ebx] modify exact [];
extern void put_dx(unsigned long);
#pragma aux put_dx = parm [edx] modify exact [];
extern void put_si(unsigned long);
#pragma aux put_si = parm [esi] modify exact [];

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
