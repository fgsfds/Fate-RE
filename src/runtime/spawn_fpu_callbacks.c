/* Adapted from Deer-RE e6ace45a for the Watcom DOS runtime. */
typedef unsigned char Byte;
typedef void (*FpuCall)(void *);
extern FpuCall __Save8087, __Rest8087;
extern Byte _real87, _8087, _no87;
extern unsigned short _8087cw;
extern Byte __init_80x87(unsigned short);
#pragma aux __init_80x87 "*" parm [eax] value [al] modify exact [eax];

extern void save_state(void *);
#pragma aux save_state = ".387" "fsave [eax]" "fwait" parm [eax] modify exact [];
extern void restore_state(void *);
#pragma aux restore_state = ".387" "frstor [eax]" "fwait" parm [eax] modify exact [];

/* FNINIT leaves 03h in the high byte of the default control word.
   The two register operations use the original direction-bit encodings
   for SUB EAX,EAX and MOV AL,AH. */
extern Byte probe_control(void);
#pragma aux probe_control = "db 2bh,0c0h" \
    "push eax" ".387" "fninit" "fnstcw word ptr [esp]" "pop eax" "db 8ah,0c4h" \
    value [al] modify exact [eax];

static void __save_8087(void *state)
{
    save_state(state);
}

static void __rest_8087(void *state)
{
    restore_state(state);
}

Byte __init_8087(void)
{
    if (_real87) {
        __Save8087 = __save_8087;
        __Rest8087 = __rest_8087;
    }
    return __init_80x87(_8087cw);
}

void _fpreset(void)
{
    if (_real87)
        __init_8087();
}

void __chk8087(void)
{
    Byte type;

    if (_8087)
        return;
    _real87 = type = 0;
    if (probe_control() == 3)
        type = __init_8087();
    if (!_no87) {
        _real87 = _8087 = type;
    }
}
