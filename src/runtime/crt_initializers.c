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

extern Dword save_init_context(Dword);
#pragma aux save_init_context = \
    "push esi" "push edi" "push ebx" "push edx" "push es" \
    parm [eax] value [eax] modify exact [edx];
extern void save_limit(Dword);
#pragma aux save_limit = parm [edx] modify exact [edx];
extern void restore_init_context(void);
#pragma aux restore_init_context = \
    "pop es" "pop edx" "pop ebx" "pop edi" "pop esi" modify exact [];
extern void load_scan_tables(void);
#pragma aux load_scan_tables = \
    0x3e "mov esi,offset init_table" \
    0x3e "mov edi,offset fini_table" \
    modify exact [eax ebx esi edi];
extern Byte threshold(void);
#pragma aux threshold = value [dl] modify exact [];
extern Dword current_esi(void);
#pragma aux current_esi = "" value [esi] modify exact [];
extern Dword current_edi(void);
#pragma aux current_edi = "" value [edi] modify exact [];
extern Dword current_ebx(void);
#pragma aux current_ebx = "" value [ebx] modify exact [];
extern void set_esi(Dword value);
#pragma aux set_esi = "" parm [esi] modify exact [];
/* Memory-first CMP and the short skip over the five-byte selection. */
extern void skip_priority_above(void);
#pragma aux skip_priority_above = "cmp byte ptr [esi+1],al" "db 77h, 05h" /* marker-rel8 0,+1 */ modify exact [];
extern void select_entry(Dword);
#pragma aux select_entry = parm [ebx] modify exact [ebx];
extern void set_priority(Byte);
#pragma aux set_priority = parm [al] modify exact [al];
/* Reproduce the null callback gate and the original ES:DS callback ABI. */
extern void invoke_callback_if_present(InitCallback);
#pragma aux invoke_callback_if_present = \
    "or eax,eax" "jz done" \
    "push ds" "pop es" "push edx" "call eax" "pop edx" "done:" parm [eax] modify exact [eax];

void run_initializers(Dword priority);
#pragma aux run_initializers "__InitRtns" parm routine [eax] \
    modify exact [eax ebx ecx edx esi edi];
void run_initializers(Dword priority)
{
    volatile InitRecord *entry;

    save_limit(save_init_context(priority));
    /* Rescan after each callback. Equal priorities favor the later entry. */
    for (;;) {
        load_scan_tables();
        select_entry(current_edi());
        set_priority(threshold());
        while (current_esi() < current_edi()) {
            entry = (volatile InitRecord *)current_esi();
            if (entry->processed != 2) {
                skip_priority_above();
                select_entry(current_esi());
                set_priority(((volatile InitRecord *)current_esi())->priority);
            }
            set_esi(current_esi() + sizeof(InitRecord));
        }
        if (current_ebx() == current_edi())
            break;
        invoke_callback_if_present(((volatile InitRecord *)current_ebx())->callback);
        *(volatile Byte *)current_ebx() = 2;
    }
    restore_init_context();
}
