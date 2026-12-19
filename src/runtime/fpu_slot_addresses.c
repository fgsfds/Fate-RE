/* Address calculation for the emulated x87 register slots. */
typedef struct { char prefix[0x1c]; char slots[80]; } EmulatorFrame;
extern EmulatorFrame *current_frame(void);
#pragma aux current_frame = "" value [ebp] modify exact [];
extern unsigned current_slot(void);
#pragma aux current_slot = "" value [edi] modify exact [];

/* Addresses passed to extended arithmetic helpers. */
extern unsigned source_slot(void);
#pragma aux source_slot = "" value [esi] modify exact [];

char *slot_address_eax(void);
#pragma aux slot_address_eax value [eax] modify exact [eax];
char *slot_address_eax(void) { return (char *)current_slot() + (unsigned)current_frame() + 0x1c; }
char *slot_address_edx(void);
#pragma aux slot_address_edx value [edx] modify exact [edx];
char *slot_address_edx(void) { return (char *)current_slot() + (unsigned)current_frame() + 0x1c; }
char *slot_address_ebx(void);
#pragma aux slot_address_ebx value [ebx] modify exact [ebx];
char *slot_address_ebx(void) { return (char *)current_slot() + (unsigned)current_frame() + 0x1c; }
char *source_address_eax(void);
#pragma aux source_address_eax value [eax] modify exact [eax];
char *source_address_eax(void) { return (char *)source_slot() + (unsigned)current_frame() + 0x1c; }
char *source_address_edx(void);
#pragma aux source_address_edx value [edx] modify exact [edx];
char *source_address_edx(void) { return (char *)source_slot() + (unsigned)current_frame() + 0x1c; }
char *source_address_ebx(void);
#pragma aux source_address_ebx value [ebx] modify exact [ebx];
char *source_address_ebx(void) { return (char *)source_slot() + (unsigned)current_frame() + 0x1c; }

/* The temporary extended value follows the eight register slots. */
char *temporary_address_eax(void);
#pragma aux temporary_address_eax value [eax] modify exact [eax];
char *temporary_address_eax(void) { return (char *)current_frame() + 0x6c; }

char *slot_address_esi(void);
#pragma aux slot_address_esi value [esi] modify exact [esi];
char *slot_address_esi(void) { return (char *)current_slot() + (unsigned)current_frame() + 0x1c; }
