/* Inventory slot selection and pickups in the player's sector and its neighbors. */
typedef unsigned long U32;
#pragma pack(1)
typedef struct {
    long x, y, z;
    short cstat, picnum;
    signed char shade;
    unsigned char pal, clipdist, filler, xrepeat, yrepeat;
    signed char xoffset, yoffset;
    short sectnum, statnum, ang, owner, xvel, yvel, zvel, lotag, hitag, extra;
} Sprite;
#pragma pack()
typedef char check_sprite_stride[sizeof(Sprite) == 44 ? 1 : -1];

extern Sprite sprite[];
extern short numsectors, headspritesect[], nextspritesect[], tilesizy[];
extern long player_x[], player_y[], player_z[];
extern unsigned char left_icon, middle_icon, right_icon;
extern short effect_count, status_flag, status_left_tenths;
extern long status_right_tenths, selected_inventory_slot;
extern short interaction_state_729dc[16], inventory_grid[6][6];
extern short item_enabled[8], item_stock[8], item_alternate_stock[8];

extern int lookup_record_value(short);
extern int select_item(int);
extern void play_sound(int, long, long, int);
extern void adjust_status_value(short);
extern void remove_listed_sprite(short);

/* klabs from Build Engine & Tools, Copyright (c) 1993-1997 Ken Silverman.
   Used under the Build source code license. */
extern long klabs(long);
#pragma aux klabs = "test eax,eax" "jns skipnegate" "neg eax" "skipnegate:" parm nomemory [eax];

/* Empty register bindings keep the original sign extensions and Z order. */
extern long in_eax(long);
#pragma aux in_eax = parm [eax] value [eax] modify exact [];
extern long in_edx(long);
#pragma aux in_edx = parm [edx] value [edx] modify exact [];

#define DELTA(x, y) ((long)((U32)(x) - (U32)(y)))

void refresh_inventory(void)
{
    short slot;
    for (slot = 7; slot >= 0; --slot) {
        long available = item_enabled[slot];
        if (available != 1)
            continue;
        if (item_stock[slot] > 0 || item_alternate_stock[slot] > 0) {
            selected_inventory_slot = slot;
            break;
        }
    }
    if ((int)slot == -1)
        selected_inventory_slot = 0;
}

void interact_with_sector_sprites(short player, short sector)
{
    int tag, column;
    short i, next, row, col, item;
    long dx, dy, dz;

    if (sector < 0 || sector >= numsectors)
        return;

    for (i = headspritesect[sector]; i >= 0; i = next) {
        /* Removing this sprite may change the list. */
        next = nextspritesect[i];
        if (sprite[i].cstat & 0x8000)
            continue;
        dx = klabs(DELTA(player_x[player], sprite[i].x));
        dy = klabs(DELTA(player_y[player], sprite[i].y));
        if ((long)((U32)dy + dx) >= 512)
            continue;
        dz = (sprite[i].z >> 8) - (tilesizy[sprite[i].picnum] >> 1);
        dz = in_edx(player_z[player] >> 8) - dz;
        dz = klabs(dz);
        if (dz > 55)
            continue;

        /* The low tag is recorded even for unhandled tiles or a full grid. */
        tag = sprite[i].hitag & 255;
        if (tag >= 1 && tag <= 15)
            interaction_state_729dc[tag] = 1;

        switch (sprite[i].picnum) {
        case 647: case 655: case 663:
            select_item(20);
            play_sound(8, 0, 0, 0);
            goto store_item;
        case 610:
            select_item(5);
            play_sound(10, 0, 0, 0);
            goto store_item;
        case 442: case 458: case 474:
            select_item(21);
            play_sound(6, 0, 0, 0);
            goto store_item;
        case 548:
            select_item(11);
            play_sound(10, 0, 0, 0);
            /* fall through */
        case 268:
        case 387: case 388:
        case 394: case 395: case 396: case 397: case 398: case 399:
        case 401: case 402:
        case 440: case 490: case 511: case 527:
        case 595: case 601: case 602: case 604: case 646:
        store_item:
            /* A full grid leaves the sprite in its sector. */
            item = lookup_record_value(sprite[i].picnum);
            for (row = 0; in_eax(row) <= 5; row++) {
                for (col = 0; (column = col) <= 5; col++) {
                    if (inventory_grid[row][column] == 0) {
                        inventory_grid[row][column] = item;
                        goto consume;
                    }
                }
            }
            continue;

        case 590:
            status_flag = 1;
            select_item(7);
            play_sound(8, 0, 0, 0);
            break;

        case 507: case 672:
            left_icon |= 1;
            select_item(12);
            play_sound(6, 0, 0, 0);
            break;
        case 508: case 673:
            middle_icon |= 1;
            select_item(13);
            play_sound(6, 0, 0, 0);
            break;
        case 509: case 674:
            right_icon |= 1;
            select_item(14);
            play_sound(6, 0, 0, 0);
            break;

        case 603:
            if (status_right_tenths >= 1000) continue;
            adjust_status_value(250);
            select_item(6);
            play_sound(9, 0, 0, 0);
            break;
        case 608:
            if (status_right_tenths >= 1000) continue;
            adjust_status_value(250);
            select_item(10);
            play_sound(9, 0, 0, 0);
            break;
        case 638:
            if (status_right_tenths >= 1000) continue;
            adjust_status_value(150);
            select_item(9);
            play_sound(9, 0, 0, 0);
            break;
        case 578:
            status_left_tenths += 500;
            select_item(4);
            play_sound(6, 0, 0, 0);
            break;
        case 577:
            effect_count += 20;
            select_item(1);
            play_sound(8, 0, 0, 0);
            break;
        case 588:
            effect_count++;
            select_item(1);
            play_sound(8, 0, 0, 0);
            break;
        case 589:
            effect_count += 5;
            select_item(1);
            play_sound(8, 0, 0, 0);
            break;

        /* Existing slots become current only when restocking an empty one. */
        case 1209:
            select_item(0);
            if (!item_stock[1] && selected_inventory_slot < 1 && in_eax(item_enabled[1]) == 1)
                selected_inventory_slot = 1;
            item_stock[1] += 30;
            play_sound(8, 0, 0, 0);
            break;

        case 586:
            select_item(0);
            if (!item_stock[2] && selected_inventory_slot < 2 && in_eax(item_enabled[2]) == 1)
                selected_inventory_slot = 2;
            item_stock[2] += 15;
            play_sound(8, 0, 0, 0);
            break;

        case 587:
            select_item(0);
            if (!item_stock[2] && selected_inventory_slot < 2 && in_eax(item_enabled[2]) == 1)
                selected_inventory_slot = 2;
            item_stock[2] += 50;
            play_sound(8, 0, 0, 0);
            break;

        case 641:
            select_item(0);
            if (!item_stock[3] && selected_inventory_slot < 3 && in_eax(item_enabled[3]) == 1)
                selected_inventory_slot = 3;
            item_stock[3] += 50;
            play_sound(8, 0, 0, 0);
            break;

        case 642:
            select_item(0);
            if (!item_stock[3] && selected_inventory_slot < 3 && in_eax(item_enabled[3]) == 1)
                selected_inventory_slot = 3;
            item_stock[3] += 150;
            play_sound(8, 0, 0, 0);
            break;

        /* The last three groups enable slots as well as adding stock. */
        case 564:
            if (!item_enabled[1] && selected_inventory_slot < 1)
                selected_inventory_slot = 1;
            item_stock[1] += 5;
            item_enabled[1] = 1;
            select_item(8);
            play_sound(8, 0, 0, 0);
            break;

        case 556: case 611:
            if (!item_enabled[2] && selected_inventory_slot < 2)
                selected_inventory_slot = 2;
            item_stock[2] += 25;
            item_enabled[2] = 1;
            select_item(2);
            play_sound(8, 0, 0, 0);
            break;

        case 613:
            if (!item_enabled[3] && selected_inventory_slot < 3)
                selected_inventory_slot = 3;
            item_stock[3] += 50;
            item_enabled[3] = 1;
            select_item(3);
            play_sound(8, 0, 0, 0);
            break;
        default:
            continue;
        }
    consume:
        remove_listed_sprite(i);
    }
}
