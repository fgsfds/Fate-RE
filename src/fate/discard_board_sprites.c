extern const char discard_error[];

/* Discard uses EDI for the same invalid slot that save holds in ESI. */
extern int discard_invalid_sprite(int);
#pragma aux discard_invalid_sprite = parm [edi] value [edi] modify exact [];

int discard_level_and_load_board(int level, const char *extension)
{
    char filename[80];
    int actor;

    deletesprite(player_sprite[0]);
    if (holding_sprite)
        deletesprite(held_sprite);
    if ((short)level) {
        actor = 0;
        goto check_actor;
        do {
            if (actor_enabled[actor] != ACTOR_DISABLED && (short)actor_board[actor] == (short)level) {
                deletesprite(hold_actor_sprite(actor_sprite_index[actor]));
                actor_sprite_index[actor] = discard_invalid_sprite(-1);
            }
            ++actor;
        check_actor:
            ;
        } while (actor <= ACTOR_SLOTS - 1);

        actor = 0;
        goto check_slot;
        do {
            if (actor_sprite_index[actor] != -1)
                report_game_error(discard_error);
            ++actor;
        check_slot:
            ;
        } while (actor <= ACTOR_SLOTS - 1);
    }
    /* The shared board writer records the remaining sprites in the new file. */
    strcpy(filename, level_names[(short)level]);
    strcat(filename, extension);
    return save_build_map(filename, player_x, player_y, player_z, player_angle, player_sector);
}
