/* Records scanned by the runtime initializer and finalizer. */
#include "rtinit.h"

extern void crt_target_63415(void);
extern void crt_target_6463b(void);
extern void crt_target_6adc6(void);
extern void crt_target_67010(void);
extern void crt_target_6e6b9(void);
extern void crt_target_6ae3e(void);

typedef void (*RuntimeCallback)(void);

#pragma pack(1)
typedef struct {
    unsigned char sentinel, priority;
    RuntimeCallback callback;
} RuntimeRecord;
#pragma pack()

RuntimeRecord crt_initialization_records[8] = {
    { 0, 32, crt_target_63415 }, { 0, 1, runtime_init_thunk },
    { 0, 2, crt_target_6463b },  { 0, 32, crt_target_6adc6 },
    { 0, 32, crt_target_67010 }, { 0, 32, crt_target_6e6b9 },
    { 0, 1, runtime_fini_thunk }, { 0, 32, crt_target_6ae3e }
};
