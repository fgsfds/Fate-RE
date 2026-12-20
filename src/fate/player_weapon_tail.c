/* Isolated weapon-input continuation. The enclosing frame supplies each
   inherited word and the genuine input dword. Only input_home is live here. */
typedef struct {
    long positioned_x;
    long geometry_player;
    long sprite_player;
    unsigned long prior_offset_or_pointer;
    long event_or_sprite_tile;
    unsigned long input_home;
} WeaponFrameSuffix;

#pragma pack(push, 1)
typedef struct { short value; } PackedSignedWord;
typedef struct { unsigned short value; } PackedUnsignedWord;
#pragma pack(pop)

typedef char weapon_suffix_size[sizeof(WeaponFrameSuffix)==24 ? 1 : -1];
typedef char weapon_stock_word_size[sizeof(PackedSignedWord)==2 ? 1 : -1];

extern volatile unsigned char weapon_key_state[256];
extern volatile unsigned char weapon_primary_key, weapon_secondary_key, weapon_charge_key;
extern volatile unsigned char weapon_player_mode[16];
extern volatile unsigned short weapon_previous_buttons[16];
extern volatile PackedSignedWord weapon_selected, weapon_action, weapon_motion_disabled, weapon_status_flag;
extern volatile PackedSignedWord weapon_primary_stock[8], weapon_alternate_stock[8];
extern volatile PackedUnsignedWord weapon_charge, weapon_effect_speed;

/* Empty contracts constrain live registers and emit no instructions. */
extern unsigned long eax(unsigned long), ebx(unsigned long), edx(unsigned long), edi(unsigned long);
#pragma aux eax = "" parm [eax] value [eax] modify exact [];
#pragma aux ebx = "" parm [ebx] value [ebx] modify exact [];
#pragma aux edx = "" parm [edx] value [edx] modify exact [];
#pragma aux edi = "" parm [edi] value [edi] modify exact [];
extern unsigned char bh(unsigned char), ch(unsigned char);
#pragma aux bh = "" parm [bh] value [bh] modify exact [];
#pragma aux ch = "" parm [ch] value [ch] modify exact [];

extern void refresh_inventory(void);
#pragma aux refresh_inventory modify exact [eax];

/* The private test call adds a RET. The complete 441-byte body falls through
   to the enclosing motion routine for its real frame cleanup. */
void update_player_weapon_tail(long raw_player, volatile WeaponFrameSuffix frame);
#pragma aux update_player_weapon_tail parm caller [esi] [] modify exact [eax ebx ecx edx edi];

void update_player_weapon_tail(long raw_player, volatile WeaponFrameSuffix frame)
{
    unsigned long key;
    long charge, speed, mode;
    long slot, player, previous, input, status;

    key = weapon_primary_key;
    if (weapon_key_state[key] <= 0)
        goto secondary;
    if (weapon_selected.value == 0)
        weapon_key_state[key] = bh(0);

    /* A selected inventory item has a slot in the eight-word stock tables. */
    slot = weapon_selected.value;
    if (slot == 1 && weapon_primary_stock[slot].value <= 0)
        weapon_action.value = 2;
    if (weapon_motion_disabled.value != 0)
        goto secondary;
    slot = weapon_selected.value;
    if (slot < 1)
        goto primary_default;
    if (weapon_primary_stock[slot].value > 0)
        weapon_action.value = 1;
    slot = weapon_selected.value;
    if (weapon_primary_stock[slot].value == 0 && weapon_alternate_stock[slot].value == 0)
        refresh_inventory();
    goto secondary;

primary_default:
    weapon_action.value = 1;

secondary:
    key = weapon_secondary_key;
    if (weapon_key_state[key] <= 0)
        goto charge_key;
    weapon_key_state[key] = ch(0);
    slot = weapon_selected.value;
    if (slot < 1)
        goto secondary_default;
    if (weapon_alternate_stock[slot].value > 0)
        weapon_action.value = 2;
    slot = weapon_selected.value;
    if (weapon_primary_stock[slot].value == 0 && weapon_alternate_stock[slot].value == 0)
        refresh_inventory();
    goto charge_key;

secondary_default:
    weapon_action.value = 2;

charge_key:
    key = weapon_charge_key;
    if (weapon_key_state[key] > 0) {
        weapon_charge.value += 16;
        goto mode_key;
    }
    charge = eax(weapon_charge.value);
    if (charge > 0x100) {
        unsigned short reset;
        short action;
        charge >>= 8;
        weapon_effect_speed.value = (unsigned short)charge;
        speed = weapon_effect_speed.value;
        if (speed > 4)
            weapon_effect_speed.value = 4;
        reset = (unsigned short)edi(0x100);
        action = (short)eax(3);
        weapon_charge.value = reset;
        weapon_action.value = action;
    }

mode_key:
    /* Cycle on the rising edge only. Save every input bit for the next frame. */
    player = (short)raw_player;
    previous = (long)ebx((short)(weapon_previous_buttons[player] & 0x1000));
    input = (short)(frame.input_home & 0x1000);
    if (input > previous) {
        status = weapon_status_flag.value;
        if (status == 1) {
            ++weapon_player_mode[player];
            mode = weapon_player_mode[player];
            if (mode > 3)
                weapon_player_mode[player] = 1;
        }
    }
    player = (short)raw_player;
    weapon_previous_buttons[player] = edx(frame.input_home);
}
