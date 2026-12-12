typedef unsigned char Byte;
typedef unsigned long Dword;
typedef void (*FiniCallback)(void);
#pragma pack(push, 1)
typedef struct { volatile Byte processed; Byte priority; FiniCallback callback; } FiniRecord;
#pragma pack(pop)
typedef char fini_record_must_be_six_bytes[sizeof(FiniRecord) == 6 ? 1 : -1];
extern volatile FiniRecord fini_table[];
extern volatile FiniRecord fini_table_end[];
extern void save_fini_context(void);
#pragma aux save_fini_context = \
    "push esi" "push edi" "push ebx" "push es" \
    modify exact [];
/* The caller passes the upper limit in DL and the lower limit in AL. */
extern void save_high(Byte);
#pragma aux save_high = parm [dh] modify exact [dh];
extern void save_low(Byte);
#pragma aux save_low = parm [dl] modify exact [dl];
extern void restore_fini_context(void);
#pragma aux restore_fini_context = \
    "pop es" "pop ebx" "pop edi" "pop esi" modify exact [];
extern void load_fini_tables(void);
#pragma aux load_fini_tables = \
    0x3e "mov esi,offset fini_table" \
    0x3e "mov edi,offset fini_table_end" \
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
extern void select_entry(Dword);
#pragma aux select_entry = parm [ebx] modify exact [ebx];
extern void set_priority(Byte);
#pragma aux set_priority = parm [al] modify exact [al];
extern Byte current_al(void);
#pragma aux current_al = value [al] modify exact [eax];
extern Byte upper_limit(void);
#pragma aux upper_limit = value [dh] modify exact [];
extern void invoke_fini_if_present(FiniCallback);
#pragma aux invoke_fini_if_present = \
    "or eax,eax" "jz done" \
    "push ds" "pop es" "push edx" "call eax" "pop edx" "done:" parm [eax] modify exact [eax];
void run_finalizers(Dword thresholds);
#pragma aux run_finalizers "__FiniRtns" parm routine [eax] \
    modify exact [eax ebx ecx edx esi edi];
void run_finalizers(Dword thresholds)
{
    volatile FiniRecord *entry;
    save_fini_context();
    save_high(threshold());
    save_low((Byte)thresholds);
    /* Rescan after each callback. Equal priorities favor the later entry. */
    for (;;) {
        load_fini_tables();
        select_entry(current_edi());
        set_priority(threshold());
        while (current_esi() < current_edi()) {
            entry = (volatile FiniRecord *)current_esi();
            if (entry->processed != 2 && entry->priority >= current_al()) {
                select_entry((Dword)entry);
                set_priority(entry->priority);
            }
            set_esi(current_esi() + sizeof(FiniRecord));
        }
        if (current_ebx() == current_edi()) break;
        /* Mark entries above the upper bound complete without calling them. */
        if (current_al() <= upper_limit())
            invoke_fini_if_present(((volatile FiniRecord *)current_ebx())->callback);
        *(volatile Byte *)current_ebx() = 2;
    }
    restore_fini_context();
}
