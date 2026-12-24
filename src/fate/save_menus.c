#include "menucall.h"
#include "saverow.h"

extern const char save_menu_title[], load_menu_title[];
extern const char save_names_filename[], save_names_open_error[], save_preview_format[];
extern char save_preview_filename[], save_names[10][17];
extern MenuRecord save_menu_records[];
extern unsigned char save_preview_lock, save_slot_preview_enabled;
extern unsigned char *save_preview_pixels;

extern int open(const char *, int, ...);
#pragma aux open parm caller [] modify exact [eax];
extern long lseek(int, long, int);
#pragma aux lseek parm [eax] [edx] [ebx] modify exact [eax];
extern int read(int, void *, unsigned);
#pragma aux read parm [eax] [edx] [ebx] modify exact [eax];
extern int write(int, const void *, unsigned);
#pragma aux write parm [eax] [edx] [ebx] modify exact [eax];
extern int close(int);
#pragma aux close parm [eax] modify exact [eax];
extern int sprintf(char *, const char *, ...);
#pragma aux sprintf parm caller [] modify exact [eax];
extern int access(const char *, int);
#pragma aux access parm [eax] [edx] modify exact [eax];
extern void report_game_error(const char *);
#pragma aux report_game_error parm [eax] modify exact [eax];
extern void allocache(unsigned char **, long, unsigned char *);
#pragma aux allocache parm [eax] [edx] [ebx] modify exact [eax];
extern void render_save_slot_preview(short);
#pragma aux render_save_slot_preview parm [eax] modify exact [eax];
extern int edit_save_slot_name(int, const char *);
#pragma aux edit_save_slot_name parm [eax] [edx] modify exact [eax edx];
extern void write_save_slot_preview(int);
#pragma aux write_save_slot_preview parm [eax] modify exact [eax];
extern void read_save_slot_preview(int);
#pragma aux read_save_slot_preview parm [eax] modify exact [eax];
extern void setviewtotile(short, long, long);
#pragma aux setviewtotile parm [eax] [edx] [ebx] modify exact [eax];
extern void setviewback(void);
#pragma aux setviewback modify exact [eax];

extern int save_row_index(void);
#pragma aux save_row_index = value [edx] modify exact [];
extern MenuRecord *save_row_in_ebx(MenuRecord *);
#pragma aux save_row_in_ebx = parm [ebx] value [ebx] modify exact [];
extern MenuRecord *save_row_in_eax(MenuRecord *);
#pragma aux save_row_in_eax = parm [eax] value [eax] modify exact [];

extern int menu_running(void);
#pragma aux menu_running = value [ecx] modify exact [];

/* Stage the tile before Watcom pushes the menu's row table. */
extern void stage_save_tile(int);
#pragma aux stage_save_tile = "" parm [esi] modify exact [];
extern int staged_save_tile(void);
#pragma aux staged_save_tile = "" value [esi] modify exact [];
extern short retain_tile(int, const char *, int);
#pragma aux retain_tile = "" parm [esi] [ecx] [edx] value [si] modify exact [];
extern const char *menu_caption(const char *);
#pragma aux menu_caption = "" parm [ecx] value [ecx] modify exact [];
extern char *save_name_in_esi(char *);
#pragma aux save_name_in_esi = parm [esi] value [esi] modify exact [];
extern unsigned name_offset_in_ebx(unsigned);
#pragma aux name_offset_in_ebx = parm [ebx] value [ebx] modify exact [];
/* Keep the scaled row offset live before loading the name buffer base. */
extern void keep_name_offset(unsigned);
#pragma aux keep_name_offset = "" parm [ebx] modify exact [esi];
extern void row_value_in_edx(int);
#pragma aux row_value_in_edx = "" parm [edx] modify exact [];
extern unsigned char unlock_in_dl(unsigned char);
#pragma aux unlock_in_dl = parm [dl] value [dl] modify exact [];
extern int finish_save_game_menu(int);
#pragma aux finish_save_game_menu "menu_restore_without_ebp_" aborts parm [eax] modify exact [eax];

/* Loading keeps the name base in ECX in place of the save loop's ESI. */
extern char *save_name_in_ecx(char *);
#pragma aux save_name_in_ecx = parm [ecx] value [ecx] modify exact [];
extern void keep_load_name_offset(unsigned);
#pragma aux keep_load_name_offset = "" parm [ebx] modify exact [ecx];
extern unsigned char preview_flag_in_dl(unsigned char);
#pragma aux preview_flag_in_dl = parm [dl] value [dl] modify exact [];
extern unsigned char preview_flag_in_dh(unsigned char);
#pragma aux preview_flag_in_dh = parm [dh] value [dh] modify exact [];
extern unsigned char lock_in_cl(unsigned char);
#pragma aux lock_in_cl = parm [cl] value [cl] modify exact [];
extern long slot_in_ebx(long);
#pragma aux slot_in_ebx = parm [ebx] value [ebx] modify exact [];
extern long slot_in_ecx(long);
#pragma aux slot_in_ecx = parm [ecx] value [ecx] modify exact [];
extern int keep_slot_before_preview(long, int, long);
#pragma aux keep_slot_before_preview = "" parm [edx] [eax] [ebx] value [eax] modify exact [];

/* Only the file name and flags go on the stack for open. Watcom keeps
   the preview buffer in ESI from here through sprintf and access. */
extern int open_load_names(char *, const char *, int);
#pragma aux open_load_names "open_" parm caller [esi] [] value [eax] modify exact [eax];
extern char *load_filename_buffer(void);
#pragma aux load_filename_buffer = value [esi] modify exact [];
extern const char *title_in_ecx(const char *);
#pragma aux title_in_ecx = parm [ecx] value [ecx] modify exact [];
/* Keep the initial preview tile store ahead of the menu arguments. */
extern void finish_load_preview(MenuRecord *);
#pragma aux finish_load_preview = "" parm [eax] modify exact [ebx];
extern void stage_load_background(int);
#pragma aux stage_load_background = "" parm [ebx] modify exact [eax];
extern int staged_load_background(void);
#pragma aux staged_load_background = "" value [ebx] modify exact [];

extern int preview_slot_in_eax(int);
#pragma aux preview_slot_in_eax = "" parm [eax] value [eax] modify exact [];

extern int run_save_game_menu(void);
#pragma aux run_save_game_menu modify exact [eax];
extern int run_load_game_menu(void);
#pragma aux run_load_game_menu modify exact [eax];

int run_save_game_menu(void)
{
    MenuRecord *last;
    char *name, *names_base;
    unsigned offset;
    short tile;
    int fd, writer, running;

    running = 1;
    fd = open(save_names_filename, 0x222, 0x180);
    writer = fd; /* Keep a copy across preview rendering and editing. */
    if (fd != -1) {
        lseek(fd, 0, 0);
        read(fd, save_names, sizeof save_names);
    } else {
        report_game_error(save_names_open_error);
    }

    row_value_in_edx(0);
    do {
        save_slot_menu_rows[save_row_index()] = save_row_in_ebx(&save_menu_records[save_row_index()]);
        offset = name_offset_in_ebx(save_row_index() * 16);
        keep_name_offset(offset);
        names_base = save_name_in_esi((char *)save_names);
        offset = name_offset_in_ebx(offset + save_row_index());
        name = save_name_in_esi(names_base + offset);
        save_row_in_ebx(save_slot_menu_rows[save_row_index()])->text.name = name;
        save_row_in_ebx(save_slot_menu_rows[save_row_index()])->enabled = 1;
        save_row_in_ebx(save_slot_menu_rows[save_row_index()])->kind = 6;
        save_row_in_ebx(save_slot_menu_rows[save_row_index()])->detail.preview.tile = 0;
        save_row_in_ebx(save_slot_menu_rows[save_row_index()])->detail.preview.scale = 0;
        last = save_row_in_eax(save_slot_menu_rows[save_row_index()]);
        row_value_in_edx(save_row_index() + 1);
        last->marker_scale = 0;
    } while (save_row_index() < 10);

    save_preview_lock = 255;
    if (!save_preview_pixels)
        allocache(&save_preview_pixels, 64000, &save_preview_lock);

    render_save_slot_preview((short)editing_save_slot);
    if (editing_save_slot >= 10)
        editing_save_slot = 0;
    while (running) {
        stage_save_tile(0x83d);
        /* Save the signed background tile for the name editor. */
        running = run_menu_loop(
            (unsigned *)&editing_save_slot, 10,
            (tile = retain_tile(staged_save_tile(), save_menu_title, 10)),
            menu_caption(save_menu_title), save_slot_menu_rows);
        if (!running)
            continue;
        if (edit_save_slot_name(tile, save_menu_title)) {
            lseek(writer, 0, 0);
            write(writer, save_names, sizeof save_names);
            write_save_slot_preview(editing_save_slot);
        }
        running = 0;
    }
    close(writer);
    save_preview_lock = unlock_in_dl(1);
    return finish_save_game_menu(menu_running());
}

int run_load_game_menu(void)
{
    MenuRecord *last, *row;
    char *name, *names_base;
    unsigned offset;
    int fd, slot, result;
    const char *title;
    unsigned char enabled, unlocked;

    fd = open_load_names(save_preview_filename, save_names_filename, 0x202);
    if (fd != -1) {
        lseek(fd, 0, 0);
        read(fd, save_names, sizeof save_names);
        close(fd);
    }

    row_value_in_edx(0);
    do {
        save_slot_menu_rows[save_row_index()] = save_row_in_ebx(&save_menu_records[save_row_index()]);
        offset = name_offset_in_ebx(save_row_index() * 16);
        keep_load_name_offset(offset);
        names_base = save_name_in_ecx((char *)save_names);
        offset = name_offset_in_ebx(offset + save_row_index());
        name = save_name_in_ecx(names_base + offset);
        save_row_in_ebx(save_slot_menu_rows[save_row_index()])->text.name = name;
        save_row_in_ebx(save_slot_menu_rows[save_row_index()])->enabled = 1;
        save_row_in_ebx(save_slot_menu_rows[save_row_index()])->kind = 6;
        row = save_row_in_ebx(save_slot_menu_rows[save_row_index()]);
        row->detail.preview.tile = 0;
        save_row_in_ebx(save_slot_menu_rows[save_row_index()])->detail.preview.scale = 0;
        last = save_row_in_eax(save_slot_menu_rows[save_row_index()]);
        row_value_in_edx(save_row_index() + 1);
        last->marker_scale = 0;
    } while (save_row_index() < 10);

    save_preview_lock = 255;
    if (!save_preview_pixels)
        allocache(&save_preview_pixels, 64000, &save_preview_lock);

    enabled = preview_flag_in_dl(1);
    slot = slot_in_ebx(editing_save_slot);
    save_slot_preview_enabled = enabled;
    if (slot >= 10)
        editing_save_slot = slot_in_ecx(0);

    slot = preview_slot_in_eax(editing_save_slot);
    read_save_slot_preview(keep_slot_before_preview(200, slot, 320));
    setviewtotile(0xffe, 200, 320);
    setviewback();

    row = save_row_in_eax(save_slot_menu_rows[editing_save_slot]);
    title = title_in_ecx(load_menu_title);
    row->detail.preview.tile = 0xffe;
    finish_load_preview(row);
    stage_load_background(0x83d);
    slot = preview_slot_in_eax(editing_save_slot);
    /* The preview maximum belongs to the row selected after setviewback.
       Set it as part of the cursor argument so Watcom stages the table first. */
    if (run_menu_loop(
            (save_slot_menu_rows[slot]->detail.preview.scale = 0x6000,
             (unsigned *)&editing_save_slot),
            10, (short)staged_load_background(), title, save_slot_menu_rows)) {
        slot = slot_in_ebx(editing_save_slot);
        sprintf(load_filename_buffer(), save_preview_format, slot);
        result = slot;
        if (access(load_filename_buffer(), 0) == -1)
            result = slot_in_ebx(-1);
    } else {
        result = slot_in_ebx(-1);
    }

    unlocked = lock_in_cl(1);
    enabled = preview_flag_in_dh(0);
    save_slot_preview_enabled = enabled;
    save_preview_lock = unlocked;
    return result;
}
