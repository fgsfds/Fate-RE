/* Move each active projectile and process its collision result. */
extern short projectile_count, projectile_list[], projectile_player_sprite;
extern long projectile_player_x, projectile_player_y, projectile_player_z;
extern long projectile_player_hit_x, projectile_player_hit_y;
extern short projectile_player_hit_timer, projectile_selected_weapon, projectile_close_hit_tile;
extern unsigned char projectile_player_mode;
extern long projectile_ticks;

#pragma pack(1)
typedef struct {
    long x, y, z;
    short cstat, picnum;
    signed char shade;
    unsigned char pal, clipdist, filler, xrepeat, yrepeat;
    signed char xoffset, yoffset;
    short sector, status, angle, owner, xvel, yvel, zvel, lotag, hitag, extra;
} Shot;
#pragma pack()
typedef char ShotMustBe44Bytes[sizeof(Shot) == 44 ? 1 : -1];
extern Shot projectile_x[];
#define SHOT_AT(offset) (*(Shot *)((char *)projectile_x + (offset)))

/* prepare_clip supplies the other three arguments on the stack. The
 * caller scales the velocities before the call. move_sprite_ pops all
 * three stack arguments on return. */
extern int move_updated_projectile(int, long, long, long);
#pragma aux move_updated_projectile "move_sprite_" parm routine [eax] [edx] [ebx] [ecx] modify exact [eax ecx edx];
extern long ksqrt(long);
#pragma aux ksqrt parm [eax] modify exact [eax];
extern void adjust_status_value(int);
#pragma aux adjust_status_value parm [eax] modify exact [eax];
extern void change_projectile_sector(int, int);
#pragma aux change_projectile_sector "changespritesect_" parm [eax] [edx] modify exact [eax edx];
extern void dispatch_hit_event(int);
#pragma aux dispatch_hit_event parm [eax] modify exact [eax];
extern void apply_projectile_hit(int, int, int);
#pragma aux apply_projectile_hit parm [eax] [edx] [ecx] modify exact [eax edx];
extern void start_sequence(int);
#pragma aux start_sequence parm [eax] modify exact [eax];
extern void remove_updated_projectile(int);
#pragma aux remove_updated_projectile "sequence_remove_sprite_" parm [eax] modify exact [eax];

/* Watcom allocates full slots but reloads the saved sector and list
 * index as signed words. Only the low half of sector is significant. */
typedef union {
    long value;
    short low;
} Word;

typedef struct {
    unsigned long x_square;
    long y, x;
    Word sector, slot;
} Motion;

/* Keep the three unscaled products live while passing the clip
 * distances and mask. The empty binding emits no call. */
extern void prepare_clip(long, long, long, long, long, long);
#pragma aux prepare_clip = "" parm routine [edx] [ebx] [ecx] modify exact [];

/* Decode a separate copy. apply_projectile_hit still receives all
 * 32 bits of the movement result in ECX. */
extern long target_bits(long);
#pragma aux target_bits = "" parm [ebx] value [ebx] modify exact [ebx];

/* Zero-byte bindings preserve the original Watcom register assignments. */
extern long in_eax(long);
#pragma aux in_eax = parm [eax] value [eax] modify exact [];
extern long in_ebx(long);
#pragma aux in_ebx = parm [ebx] value [ebx] modify exact [];
extern long in_ecx(long);
#pragma aux in_ecx = parm [ecx] value [ecx] modify exact [];
extern long in_edx(long);
#pragma aux in_edx = parm [edx] value [edx] modify exact [];
extern long in_esi(long);
#pragma aux in_esi = parm [esi] value [esi] modify exact [];
extern long in_edi(long);
#pragma aux in_edi = parm [edi] value [edi] modify exact [];
extern short in_ax(short);
#pragma aux in_ax = parm [ax] value [ax] modify exact [];
extern short in_di(short);
#pragma aux in_di = parm [di] value [di] modify exact [];
extern short in_dx(short);
#pragma aux in_dx = parm [dx] value [dx] modify exact [];
extern unsigned char in_al(unsigned char);
#pragma aux in_al = parm [al] value [al] modify exact [];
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
extern short bx_value(void);
#pragma aux bx_value = value [bx] modify exact [];
extern short ax_value(void);
#pragma aux ax_value = value [ax] modify exact [];
extern short cx_value(void);
#pragma aux cx_value = value [cx] modify exact [];
extern short dx_value(void);
#pragma aux dx_value = value [dx] modify exact [];
extern short di_value(void);
#pragma aux di_value = value [di] modify exact [];
extern short si_value(void);
#pragma aux si_value = value [si] modify exact [];

/* Keep the list slot store before decrementing the global count. */
extern void keep_projectile_list_publication_order(void);
#pragma aux keep_projectile_list_publication_order = "" modify exact [];

void update_projectiles(void);
#pragma aux update_projectiles modify exact [eax];

void update_projectiles(void)
{
    long dx, dy, squared, distance;
    short slot;
    volatile Motion old;
    long z;

    old.slot.value = 1;
    goto check_count;
step:
    in_di(projectile_list[in_edi(ax_value())]);
    in_esi(in_eax(di_value()) * sizeof(Shot));
    old.x = in_edx(SHOT_AT(esi_value()).x);
    old.y = in_edx(SHOT_AT(esi_value()).y);
    in_dx(SHOT_AT(esi_value()).sector);
    in_ebx(projectile_ticks);
    old.sector.value = edx_value();
    in_edx((unsigned long)in_edx(SHOT_AT(esi_value()).xvel) * ebx_value());
    in_ecx(projectile_ticks);
    in_ebx((unsigned long)in_ebx(SHOT_AT(esi_value()).yvel) * ecx_value());
    in_ecx((unsigned long)in_ecx(SHOT_AT(esi_value()).zvel) * projectile_ticks);
    prepare_clip(edx_value(), ebx_value(), ecx_value(), 16, 16, 1);
    in_edx((unsigned long)edx_value() * 4096);
    in_ebx((unsigned long)ebx_value() * 4096);
    in_ecx(ecx_value() >> 2);
    z = SHOT_AT(esi_value()).z;
    in_ecx(move_updated_projectile(eax_value(), edx_value(), ebx_value(), ecx_value()));
    if (!ax_value())
        goto advance;
    if (in_edx(in_dx(SHOT_AT(esi_value()).owner)) != 1)
        goto remove_from_list;
    in_eax(eax_value() & 0xffffL);
    in_edx(projectile_player_sprite);
    if (in_eax(eax_value() - 0xc000L) == edx_value())
        goto advance;

    /* The player-owned projectile can cause a close-range recoil effect. */
    in_eax(SHOT_AT(esi_value()).x - in_edx(projectile_player_x));
    in_ebx(projectile_player_y);
    dx = in_edx(eax_value());
    in_eax(SHOT_AT(esi_value()).y - ebx_value());
    dy = in_ebx(eax_value());
    old.x_square = in_eax((unsigned long)in_eax(dx) * dx);
    squared = in_eax((unsigned long)in_eax(dy) * dy) + old.x_square;
    distance = ksqrt(squared);
    if (distance >= 256)
        goto remove_from_list;
    in_esi(-50);
    in_eax(-350);
    in_edx(0UL - edx_value());
    in_ebx(0UL - ebx_value());
    in_edx((unsigned long)edx_value() * 16384);
    in_ebx((unsigned long)ebx_value() * 16384);
    projectile_player_hit_timer = si_value();
    projectile_player_hit_x = edx_value();
    projectile_player_hit_y = ebx_value();
    adjust_status_value(eax_value());
    in_eax(0);
    in_al(projectile_player_mode);
    if (eax_value() == 2)
        goto remove_from_list;
    if (in_eax(projectile_selected_weapon) == 1) {
        projectile_close_hit_tile = 0x323;
        goto remove_from_list;
    }
    if (eax_value() == 2 || eax_value() == 3)
        projectile_close_hit_tile = 0x327;

remove_from_list:
    /* Fill the vacated list slot with the last active projectile. */
    in_ebx(in_esi(di_value()) * sizeof(Shot));
    in_eax(projectile_count);
    in_edx(old.slot.low);
    in_ax(projectile_list[eax_value()]);
    projectile_list[edx_value()] = ax_value();
    keep_projectile_list_publication_order();
    --projectile_count;

    /* Resolve a hit halfway between the previous and current sprite positions. */
    in_eax(old.x);
    in_edx(SHOT_AT(ebx_value()).x - eax_value());
    SHOT_AT(ebx_value()).x -= in_eax(edx_value() / 2);
    in_eax(old.y);
    in_edx(SHOT_AT(ebx_value()).y - eax_value());
    SHOT_AT(ebx_value()).y -= in_eax(edx_value() / 2);
    in_edx(SHOT_AT(ebx_value()).z - z);
    distance = in_eax(edx_value() / 2);
    z = SHOT_AT(ebx_value()).z;
    in_edx(old.sector.low);
    z -= distance;
    in_eax(esi_value());
    SHOT_AT(ebx_value()).z = z;
    change_projectile_sector(eax_value(), edx_value());

    /* The low 16 bits of the collision result encode the hit type and index. */
    in_eax(0);
    in_ax(cx_value());
    if ((unsigned long)eax_value() >= 0xc000UL) {
        in_ebx((unsigned long)target_bits(ecx_value()) - 0xc000UL);
        in_eax(in_eax(bx_value()) * sizeof(Shot));
        if (in_edx((short)(in_dx(SHOT_AT(eax_value()).lotag) & 255)) == 4) {
            dispatch_hit_event((short)(in_ax(SHOT_AT(eax_value()).hitag) & 255));
        }
        apply_projectile_hit(bx_value(), di_value(), ecx_value());
        goto finish;
    }
    if ((unsigned long)eax_value() >= 0x8000UL)
        goto finish;
    if (in_edx(projectile_player_z) < SHOT_AT(ebx_value()).z)
        SHOT_AT(ebx_value()).extra |= 0x2000;

finish:
    if (projectile_close_hit_tile == 0) {
        start_sequence(in_eax(di_value()));
        goto advance;
    }
    remove_updated_projectile(in_eax(di_value()));
advance:
    ++old.slot.value;
check_count:
    slot = in_eax(old.slot.value);
    if (slot <= projectile_count)
        goto step;
}
