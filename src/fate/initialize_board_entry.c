/* Create a missing player sprite and install its board-entry palette ramp. */
typedef struct { long x, y, z; } Position;
typedef struct {
    Position position;
    short cstat, tile;
    unsigned char shade, palette, clip_distance, filler, xrepeat, yrepeat, xoffset, yoffset;
    short sector, status, angle, owner, xvel, yvel, zvel, lotag, hitag, extra;
} PlayerEntrySprite;
typedef char CheckSpriteSize[sizeof(PlayerEntrySprite) == 44 ? 1 : -1];

extern PlayerEntrySprite board_player_sprites[];
extern short board_player_sprite[], board_player_sector[], board_player_angle[];
extern long board_player_x[], board_player_y[], board_player_z[];
extern Position board_player_positions[];
extern unsigned char board_sprite_visibility[], board_player_palette[];

/* Build copies the three position coordinates with its copybuf helper. */
extern void copybuf(const void *, void *, long);
#pragma aux copybuf = "rep movsd" parm [esi] [edi] [ecx] modify exact [ecx esi edi];
extern int insert_board_sprite(int, int);
#pragma aux insert_board_sprite "insertsprite_" parm [eax] [edx] modify exact [eax edx];
extern void make_board_player_palookup(int, unsigned char *, int, int, int, int);
#pragma aux make_board_player_palookup "makepalookup_" parm routine [eax] [edx] [ebx] [ecx] modify exact [eax ebx ecx edx];

/* Player colors replace palette entries 192 through 223. */
#define PLAYER_RAMP(first) \
    for (i = 0; i < 32; ++i) \
        board_player_palette[i + 192] = i + (first)

void initialize_board_entry(short player)
{
    long i;
    PlayerEntrySprite *s;

    if (board_player_sprite[player] >= 0)
        return;

    board_player_sprite[player] = insert_board_sprite(board_player_sector[player], 8);
    s = &board_player_sprites[board_player_sprite[player]];

    s->position.x = board_player_x[player];
    s->position.y = board_player_y[player];
    s->position.z = (long)((unsigned long)board_player_z[player] + 8192);
    s->cstat = 0x101;
    s->shade = 0;
    s->clip_distance = 32;
    s->xrepeat = 64;
    s->yrepeat = 64;
    s->xoffset = 0;
    s->yoffset = 0;
    s->tile = 120;
    s->palette = player;
    s->angle = board_player_angle[player];
    s->xvel = 0;
    s->yvel = 0;
    s->zvel = 0;
    s->lotag = 0;
    s->hitag = 0;
    s->extra = 0;
    s->owner = player + 4096;

    copybuf(&s->position, &board_player_positions[board_player_sprite[player]], 3);
    board_sprite_visibility[board_player_sprite[player] >> 3] &=
        ~(1 << (board_player_sprite[player] & 7));

    switch (player) {
    case 1: PLAYER_RAMP(0x80); break;
    case 2: PLAYER_RAMP(0x20); break;
    case 3: PLAYER_RAMP(0xe0); break;
    case 4: PLAYER_RAMP(0x40); break;
    case 5: PLAYER_RAMP(0x60); break;
    case 6: PLAYER_RAMP(0xa0); break;
    case 7: PLAYER_RAMP(0xc0); break;
    default:
        for (i = 0; i < 256; ++i)
            board_player_palette[i] = i;
    }
    make_board_player_palookup(player, board_player_palette, 0, 0, 0, 1);
}

#undef PLAYER_RAMP
