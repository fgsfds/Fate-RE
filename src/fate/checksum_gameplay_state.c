/* Watcom 32-bit ABI: long is 32 bits, short is 16 bits. */
#include "bsprite.h"

extern long randomseed;
extern long crctable[256];
extern long player_x[], player_y[], player_z[];
extern long player_horizon[], status_right_tenths[];
extern short player_angle[], player_sector[];
extern short connecthead, connectpoint2[];
extern short headspritestat[], nextspritestat[];

/* Four-byte table slots contribute only their low word. Each assignment
 * truncates the promoted, nonnegative shifted accumulator back to 16 bits. */
#define CHECKSUM_BYTE(value) \
    checksum = (checksum << 8) ^ (unsigned short)crctable[ \
        ((unsigned short)checksum >> 8) ^ ((value) & 255L)]
/* Operand order preserves Watcom temporary lifetimes at two byte feeds. */
#define CHECKSUM_BYTE_INPUT_FIRST(value) \
    checksum = (checksum << 8) ^ (unsigned short)crctable[ \
        ((value) & 255L) ^ ((unsigned short)checksum >> 8)]
#define CHECKSUM_WORD(value) \
    CHECKSUM_BYTE(value); \
    CHECKSUM_BYTE((value) >> 8)
#define CHECKSUM_LONG(value) \
    CHECKSUM_WORD(value); \
    CHECKSUM_BYTE((value) >> 16); \
    CHECKSUM_BYTE((value) >> 24)

/* Returns an unsigned, zero-extended 16-bit checksum in EAX, including when
 * there are no players or sprites. Upper randomseed bytes are excluded. */
unsigned long checksum_gameplay_state(void)
{
    unsigned short checksum;
    long player, index;
    spritetype *item;

    checksum = (unsigned short)crctable[randomseed & 255L];
    CHECKSUM_BYTE(randomseed >> 8);

    for (player = connecthead; player >= 0; player = connectpoint2[player]) {
        CHECKSUM_LONG(player_x[player]);
        CHECKSUM_LONG(player_y[player]);
        CHECKSUM_LONG(player_z[player]);
        CHECKSUM_BYTE(player_angle[player]);
        CHECKSUM_BYTE_INPUT_FIRST(player_angle[player] >> 8);
        CHECKSUM_LONG(player_horizon[player]);
        CHECKSUM_LONG(status_right_tenths[player]);
        CHECKSUM_WORD(player_sector[player]);
    }

    for (player = 7; player >= 0; --player) {
        for (index = headspritestat[player]; index >= 0;
             index = nextspritestat[index]) {
            item = &sprite[index];
            CHECKSUM_LONG(item->x);
            CHECKSUM_WORD(item->y);
            CHECKSUM_BYTE(item->y >> 16);
            CHECKSUM_BYTE_INPUT_FIRST(item->y >> 24);
            CHECKSUM_LONG(item->z);
            CHECKSUM_WORD(item->ang);
        }
    }
    return checksum & 65535UL;
}
