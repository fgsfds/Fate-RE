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
    "push esi" "push edi" "push ebx" "push es" "mov dh,dl" "mov dl,al" \
    modify exact [edx];
extern void restore_fini_context(void);
#pragma aux restore_fini_context = \
    "pop es" "pop ebx" "pop edi" "pop esi" modify exact [];
extern void load_fini_tables(void);
#pragma aux load_fini_tables = \
    0x3e "mov esi,offset fini_table" \
    0x3e "mov edi,offset fini_table_end" "mov ebx,edi" "mov al,dl" \
    modify exact [eax ebx esi edi];
extern Dword current_esi(void);
#pragma aux current_esi = "" value [esi] modify exact [];
extern Dword current_edi(void);
#pragma aux current_edi = "" value [edi] modify exact [];
extern Dword current_ebx(void);
#pragma aux current_ebx = "" value [ebx] modify exact [];
extern void set_esi(Dword value);
#pragma aux set_esi = "" parm [esi] modify exact [];
extern void skip_if_processed(void);
#pragma aux skip_if_processed = \
    0x80 0x3e 0x02 0x74 0x0a modify exact [];
extern void skip_priority_lower(void);
#pragma aux skip_priority_lower = \
    0x3a 0x46 0x01 0x77 0x05 modify exact [];
extern void choose_fini_entry(void);
#pragma aux choose_fini_entry = "mov ebx,esi" "mov al,[esi+1]" \
    modify exact [eax ebx];
extern void skip_above_upper_limit(void);
#pragma aux skip_above_upper_limit = \
    0x38 0xf0 0x77 0x0d modify exact [];
extern void invoke_fini_if_present(void);
#pragma aux invoke_fini_if_present = \
    0x8b 0x43 0x02 0x09 0xc0 0x74 0x06 \
    "push ds" "pop es" "push edx" "call eax" "pop edx" modify exact [eax];
void run_finalizers(Dword thresholds);
#pragma aux run_finalizers "__FiniRtns" parm routine [eax] \
    modify exact [eax ebx ecx edx esi edi];
void run_finalizers(Dword thresholds)
{
    volatile FiniRecord *entry;
    save_fini_context();
    for (;;) {
        load_fini_tables();
        while (current_esi() < current_edi()) {
            entry = (volatile FiniRecord *)current_esi();
            skip_if_processed();
            skip_priority_lower();
            choose_fini_entry();
            set_esi(current_esi() + 6);
        }
        if (current_ebx() == current_edi()) break;
        skip_above_upper_limit();
        invoke_fini_if_present();
        *(volatile Byte *)current_ebx() = 2;
    }
    restore_fini_context();
}
