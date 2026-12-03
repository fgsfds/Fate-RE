/* Build Engine & Tools copyright (c) 1993-1997 Ken Silverman. See BUILDLIC.TXT. */

extern short tilesizx[], tilesizy[];
extern unsigned char art_tile_file[], walock[], debug_tile_loads;
extern long waloff[4096], art_tile_offsets[4096];
extern long loaded_art_number, art_file_position, shutdown_art_handle;
extern char art_filename[], tile_load_message[];

extern void finish_tile_load(void);
#pragma aux finish_tile_load aborts modify exact [];
extern void shutdown_close_art(long handle);
#pragma aux shutdown_close_art parm [eax] modify exact [eax];
extern long open_tile_art(const char *file, long mode);
#pragma aux open_tile_art parm [eax] [edx] value [eax] modify exact [eax edx];
extern void seek_tile_art(long handle, long distance, long origin);
#pragma aux seek_tile_art parm [eax] [edx] [ebx] modify exact [eax edx ebx];
extern void read_tile_art(long handle, void *pixels, long bytes);
#pragma aux read_tile_art parm [eax] [edx] [ebx] modify exact [eax edx ebx];
extern void faketimerhandler(void);
#pragma aux faketimerhandler modify exact [eax];
extern void allocache(void *slot, long size, void *lock);
#pragma aux allocache parm [eax] [edx] [ebx] modify exact [eax edx ebx];
extern void printf(void);
#pragma aux printf modify exact [eax];

/* Preserve the shared return frame and reject IDs outside the tile table. */
extern void begin_tile_load(short tile);
#pragma aux begin_tile_load = "push ebx" "push ecx" "push edx" "push esi" "push edi" "push ebp" \
    "mov ecx,eax" "test ax,ax" "jl finish_tile_load" "movsx ebx,ax" "cmp ebx,4096" \
    "jge finish_tile_load" parm [ax] modify exact [ebx ecx];
extern long tile_index_in_ebx(void);
#pragma aux tile_index_in_ebx = value [ebx] modify exact [];
extern long load_tile_width(long width);
#pragma aux load_tile_width = "" parm [eax] value [eax] modify exact [];
extern long load_tile_height(long height);
#pragma aux load_tile_height = "" parm [esi] value [esi] modify exact [];
extern void validate_tile_bytes(long bytes);
#pragma aux validate_tile_bytes = "test esi,esi" "jle finish_tile_load" parm [esi] modify exact [];
extern long read_new_art_number(void);
#pragma aux read_new_art_number = "mov bl,[ebx+art_tile_file]" "mov edx,loaded_art_number" "and ebx,255" \
    value [ebx] modify exact [edx ebx];
extern long current_art_number(void);
#pragma aux current_art_number = value [edx] modify exact [];
extern long art_handle_in_edi(long handle);
#pragma aux art_handle_in_edi = "" parm [edi] value [edi] modify exact [];
extern long close_art_argument(long handle);
#pragma aux close_art_argument = "mov eax,edi" parm [edi] value [eax] modify exact [eax];
/* Keep the hundreds divisor separate from EDI's earlier decimal divisor. */
extern long art_hundreds_divisor(void);
#pragma aux art_hundreds_divisor = "mov ebx,10" value [ebx] modify exact [ebx];
/* The saved EBP register carries zero into begin_art_open below, with no
 * intervening external call. Retain this original Watcom-only dependency. */
extern long clear_art_position_base(void);
#pragma aux clear_art_position_base = "xor ebp,ebp" value [ebp] modify exact [];
extern long begin_art_open(void);
#pragma aux begin_art_open = "xor edx,edx" "mov art_file_position,ebp" value [edx] modify exact [edx];
extern const char *art_open_path(void);
#pragma aux art_open_path = value [eax] modify exact [];
extern void print_tile_request(void);
#pragma aux print_tile_request = "movsx eax,cx" "push eax" "push offset tile_load_message" "call printf" \
    "add esp,8" modify exact [eax];

extern long tile_cache_byte_offset(void);
#pragma aux tile_cache_byte_offset = value [ebx] modify exact [];
extern void *tile_address_slot(void);
#pragma aux tile_address_slot = value [eax] modify exact [];
extern void *tile_lock_slot(void);
#pragma aux tile_lock_slot = value [ebx] modify exact [];
extern long tile_allocation_bytes(void);
#pragma aux tile_allocation_bytes = value [edx] modify exact [];

extern long tile_file_offset(void);
#pragma aux tile_file_offset = value [ebx] modify exact [];
extern long current_art_handle(void);
#pragma aux current_art_handle = value [eax] modify exact [];
extern long art_seek_distance(void);
#pragma aux art_seek_distance = value [edx] modify exact [];
extern long art_seek_origin(void);
#pragma aux art_seek_origin = value [ebx] modify exact [];
extern void *tile_read_destination(void);
#pragma aux tile_read_destination = value [edx] modify exact [];
extern long tile_read_bytes(void);
#pragma aux tile_read_bytes = value [ebx] modify exact [];
extern long tile_size_bytes(void);
#pragma aux tile_size_bytes = value [esi] modify exact [];
extern long art_position_in_eax(long position);
#pragma aux art_position_in_eax = "" parm [eax] value [eax] modify exact [];
extern void select_tile_cache_slot(void);
#pragma aux select_tile_cache_slot = "movsx edx,cx" "mov ebx,edx" "shl ebx,2" modify exact [edx ebx];

extern void lock_current_art_tile(void);
#pragma aux lock_current_art_tile = "mov byte ptr [edx+walock],199" modify exact [];

extern void prepare_tile_allocation(void);
#pragma aux prepare_tile_allocation = "mov eax,offset waloff" "add edx,offset walock" "add eax,ebx" \
    "mov ebx,edx" "mov edx,esi" modify exact [eax ebx edx];

/* These identities bind real values to the original Watcom argument registers. */
extern long in_eax(long);
#pragma aux in_eax = parm [eax] value [eax] modify exact [];
extern long in_ebx(long);
#pragma aux in_ebx = parm [ebx] value [ebx] modify exact [];
extern void in_edi(long);
#pragma aux in_edi = "" parm [edi] modify exact [];
extern long edi_value(void);
#pragma aux edi_value = value [edi] modify exact [];
extern long in_ecx(long);
#pragma aux in_ecx = parm [ecx] value [ecx] modify exact [];
extern long in_edx(long);
#pragma aux in_edx = parm [edx] value [edx] modify exact [];
extern long eax_value(void);
#pragma aux eax_value = value [eax] modify exact [];
extern long ebx_value(void);
#pragma aux ebx_value = value [ebx] modify exact [];
extern long ecx_value(void);
#pragma aux ecx_value = value [ecx] modify exact [];
extern long edx_value(void);
#pragma aux edx_value = value [edx] modify exact [];
extern long esi_value(void);
#pragma aux esi_value = value [esi] modify exact [];
extern short cx_value(void);
#pragma aux cx_value = value [cx] modify exact [];

#pragma aux loadtile modify exact [eax ebx ecx edx esi edi];

void loadtile(short tile)
{
    long width, height, old_handle;

    begin_tile_load(tile);
    width = load_tile_width(tilesizx[tile_index_in_ebx()]);
    height = load_tile_height(tilesizy[tile_index_in_ebx()]);
    validate_tile_bytes(height * width);
    if (read_new_art_number() != current_art_number()) {
        old_handle = art_handle_in_edi(shutdown_art_handle);
        if (old_handle != -1)
            shutdown_close_art(close_art_argument(old_handle));
        /* The archive number in EBX came from the unsigned tile table byte. */
        in_edi(10);
        in_edx(ebx_value() % edi_value());
        in_edx(edx_value() + '0');
        art_filename[7] = (char)edx_value();
        in_eax(ebx_value() / edi_value());
        in_edx(eax_value() % edi_value());
        in_edx(edx_value() + '0');
        in_edi(100);
        art_filename[6] = (char)edx_value();
        in_eax(ebx_value() / edi_value());
        loaded_art_number = ebx_value();
        in_edx(eax_value() % art_hundreds_divisor());
        clear_art_position_base();
        in_edx(edx_value() + '0');
        in_eax((long)art_filename);
        art_filename[5] = (char)edx_value();
        shutdown_art_handle = open_tile_art(art_open_path(), begin_art_open());
        faketimerhandler();
    }
    if (debug_tile_loads)
        print_tile_request();

    select_tile_cache_slot();
    if (!*(long *)((unsigned char *)&waloff + tile_cache_byte_offset())) {
        lock_current_art_tile();
        prepare_tile_allocation();
        allocache(tile_address_slot(), tile_allocation_bytes(), tile_lock_slot());
    }
    /* The entry guard bounds CX to 0..4095. EDX is the four-byte table
     * offset; file-position subtraction/addition wrap in 32 bits. */
    in_edx(cx_value());
    in_edx(edx_value() * 4);
    in_eax(art_file_position);
    in_ebx(*(const long *)((const unsigned char *)&art_tile_offsets + edx_value()));
    if (eax_value() != tile_file_offset()) {
        in_edx(ebx_value());
        in_ebx(1);
        in_edx((long)((unsigned long)edx_value() - (unsigned long)eax_value()));
        in_eax(shutdown_art_handle);
        seek_tile_art(current_art_handle(), art_seek_distance(), art_seek_origin());
        faketimerhandler();
    }
    in_eax(shutdown_art_handle);
    in_ecx(cx_value());
    in_ebx(esi_value());
    in_edx(waloff[ecx_value()]);
    read_tile_art(current_art_handle(), tile_read_destination(), tile_read_bytes());
    faketimerhandler();
    in_eax(art_tile_offsets[ecx_value()]);
    art_file_position = art_position_in_eax((long)((unsigned long)eax_value() + (unsigned long)tile_size_bytes()));
    finish_tile_load();
}
