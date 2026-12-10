typedef unsigned char Byte;
typedef unsigned long Dword;
typedef void (*InitCallback)(void);

#pragma pack(push, 1)
typedef struct {
    volatile Byte processed;
    Byte priority;
    InitCallback callback;
} InitRecord;
#pragma pack(pop)

typedef char init_record_must_be_six_bytes[sizeof(InitRecord) == 6 ? 1 : -1];
extern volatile InitRecord init_table[];
extern volatile InitRecord fini_table[];

extern void save_init_context(Dword priority);
#pragma aux save_init_context = \
    "push esi" "push edi" "push ebx" "push edx" "push es" "mov edx,eax" \
    parm nomemory [eax] modify exact [edx];
extern void restore_init_context(void);
#pragma aux restore_init_context = \
    "pop es" "pop edx" "pop ebx" "pop edi" "pop esi" modify exact [];
extern void load_scan_tables(void);
#pragma aux load_scan_tables = \
    0x3e "mov esi,offset init_table" \
    0x3e "mov edi,offset fini_table" "mov ebx,edi" "mov al,dl" \
    modify exact [eax ebx esi edi];
extern Dword current_esi(void);
#pragma aux current_esi = "" value [esi] modify exact [];
extern Dword current_edi(void);
#pragma aux current_edi = "" value [edi] modify exact [];
extern Dword current_ebx(void);
#pragma aux current_ebx = "" value [ebx] modify exact [];
extern Byte current_al(void);
#pragma aux current_al = "" value [al] modify exact [eax];
extern void set_esi(Dword value);
#pragma aux set_esi = "" parm [esi] modify exact [];
/* The short conditional jump skips the following five-byte C selection. */
extern void skip_priority_above(void);
#pragma aux skip_priority_above = 0x38 0x46 0x01 0x77 0x05 modify exact [];
extern void choose_current_entry(void);
#pragma aux choose_current_entry = "mov ebx,esi" "mov al,[esi+1]" \
    modify exact [eax ebx];
/* Reproduce the null callback gate and the original ES:DS callback ABI. */
extern void invoke_callback_if_present(void);
#pragma aux invoke_callback_if_present = \
    0x8b 0x43 0x02 0x09 0xc0 0x74 0x06 \
    "push ds" "pop es" "push edx" "call eax" "pop edx" \
    modify exact [eax];

void run_initializers(Dword priority);
#pragma aux run_initializers "__InitRtns" parm routine [eax] \
    modify exact [eax ebx ecx edx esi edi];
void run_initializers(Dword priority)
{
    volatile InitRecord *entry;

    save_init_context(priority);
    for (;;) {
        load_scan_tables();
        while (current_esi() < current_edi()) {
            entry = (volatile InitRecord *)current_esi();
            if (entry->processed != 2) {
                skip_priority_above();
                choose_current_entry();
            }
            set_esi(current_esi() + 6);
        }
        if (current_ebx() == current_edi())
            break;
        invoke_callback_if_present();
        *(volatile Byte *)current_ebx() = 2;
    }
    restore_init_context();
}
