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

typedef union {
    unsigned long full;
    unsigned short word;
    unsigned char byte[4];
} WordHome;

#pragma pack(push,1)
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

extern unsigned long eax(unsigned long), ebx(unsigned long), edx(unsigned long), edi(unsigned long);
#pragma aux eax = "" parm [eax] value [eax] modify exact [];
#pragma aux ebx = "" parm [ebx] value [ebx] modify exact [];
#pragma aux edx = "" parm [edx] value [edx] modify exact [];
#pragma aux edi = "" parm [edi] value [edi] modify exact [];
extern unsigned char al(unsigned char), bh(unsigned char), ch(unsigned char), dl(unsigned char), dh(unsigned char);
#pragma aux al = "" parm [al] value [al] modify exact [];
#pragma aux bh = "" parm [bh] value [bh] modify exact [];
#pragma aux ch = "" parm [ch] value [ch] modify exact [];
#pragma aux dl = "" parm [dl] value [dl] modify exact [];
#pragma aux dh = "" parm [dh] value [dh] modify exact [];
extern unsigned short ax(unsigned short), dx(unsigned short);
#pragma aux ax = "" parm [ax] value [ax] modify exact [];
#pragma aux dx = "" parm [dx] value [dx] modify exact [];

extern void refresh_inventory(void);
#pragma aux refresh_inventory modify exact [eax];

#define STOCK_AT(table,offset) ((*(volatile PackedSignedWord *)((volatile unsigned char *)&(table)+(offset))).value)

void update_player_weapon_tail(long raw_player, volatile WeaponFrameSuffix frame);
#pragma aux update_player_weapon_tail parm caller [esi] [] modify exact [eax ebx ecx edx edi];

void update_player_weapon_tail(long raw_player, volatile WeaponFrameSuffix frame)
{
    unsigned long key, offset, charge, speed, mode;
    long slot, player, previous, input, status;
    WordHome bits;

    bits.full=eax(0);
    bits.byte[0]=al(weapon_primary_key);
    key=eax(bits.full);
    if (weapon_key_state[key]==0)
        goto secondary;
    if (weapon_selected.value==0)
        weapon_key_state[key]=bh(0);

    /* A selected inventory item has a slot in the eight-word stock tables. */
    slot=(long)eax(weapon_selected.value);
    if (slot==1 && weapon_primary_stock[slot].value<=0)
        weapon_action.value=2;
    if (weapon_motion_disabled.value!=0)
        goto secondary;
    slot=(long)eax(weapon_selected.value);
    if (slot<1)
        goto primary_default;
    if (weapon_primary_stock[slot].value>0)
        weapon_action.value=1;
    slot=(long)eax(weapon_selected.value);
    offset=eax((unsigned long)(slot+slot));
    if (STOCK_AT(weapon_primary_stock,offset)==0 && STOCK_AT(weapon_alternate_stock,offset)==0)
        refresh_inventory();
    goto secondary;

primary_default:
    weapon_action.value=1;

secondary:
    bits.full=eax(0);
    bits.byte[0]=al(weapon_secondary_key);
    key=eax(bits.full);
    if (weapon_key_state[key]==0)
        goto charge_key;
    weapon_key_state[key]=ch(0);
    slot=(long)eax(weapon_selected.value);
    if (slot<1)
        goto secondary_default;
    if (weapon_alternate_stock[slot].value>0)
        weapon_action.value=2;
    slot=(long)eax(weapon_selected.value);
    offset=eax((unsigned long)(slot+slot));
    if (STOCK_AT(weapon_primary_stock,offset)==0 && STOCK_AT(weapon_alternate_stock,offset)==0)
        refresh_inventory();
    goto charge_key;

secondary_default:
    weapon_action.value=2;

charge_key:
    bits.full=eax(0);
    bits.byte[0]=al(weapon_charge_key);
    key=eax(bits.full);
    if (weapon_key_state[key]!=0) {
        weapon_charge.value+=16;
        goto mode_key;
    }
    bits.full=eax(0);
    bits.word=ax(weapon_charge.value);
    charge=eax(bits.full);
    if (charge>0x100) {
        unsigned short reset;
        short action;
        charge=eax((long)charge>>8);
        weapon_effect_speed.value=(unsigned short)charge;
        bits.full=eax(0);
        bits.word=ax(weapon_effect_speed.value);
        speed=eax(bits.full);
        if (speed>4)
            weapon_effect_speed.value=4;
        reset=(unsigned short)edi(0x100);
        action=(short)eax(3);
        weapon_charge.value=reset;
        weapon_action.value=action;
    }

mode_key:
    player=(long)eax((short)raw_player);
    bits.word=dx(weapon_previous_buttons[player]);
    bits.byte[0]=dl(0);
    bits.byte[1]=dh(bits.byte[1]&0x10);
    previous=(long)ebx((short)bits.word);

    bits.full=edx(frame.input_home);
    bits.byte[0]=dl(0);
    bits.byte[1]=dh(bits.byte[1]&0x10);
    input=(long)edx((short)bits.word);
    if (input>previous) {
        status=(long)edx(weapon_status_flag.value);
        if (status==1) {
            ++weapon_player_mode[player];
            bits.full=edx(0);
            bits.byte[0]=dl(weapon_player_mode[player]);
            mode=edx(bits.full);
            if (mode>3)
                weapon_player_mode[player]=1;
        }
    }
    player=(long)eax((short)raw_player);
    bits.full=edx(frame.input_home);
    weapon_previous_buttons[player]=dx(bits.word);
}
