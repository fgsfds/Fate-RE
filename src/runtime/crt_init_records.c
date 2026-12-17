/* Records scanned by the runtime initializer and finalizer. */
typedef void (*RuntimeCallback)(void);

extern void crt_target_63415(void);
extern void crt_target_60322(void);
extern void crt_target_6463b(void);
extern void crt_target_6adc6(void);
extern void crt_target_67010(void);
extern void crt_target_6e6b9(void);
extern void crt_target_60327(void);
extern void crt_target_6ae3e(void);

#pragma pack(push, 1)
typedef struct {
    unsigned char sentinel, priority;
    RuntimeCallback callback;
} RuntimeRecord;
#pragma pack(pop)

RuntimeRecord crt_initialization_records[8] = {
    { 0, 32, crt_target_63415 }, { 0, 1, crt_target_60322 },
    { 0, 2, crt_target_6463b },  { 0, 32, crt_target_6adc6 },
    { 0, 32, crt_target_67010 }, { 0, 32, crt_target_6e6b9 },
    { 0, 1, crt_target_60327 },  { 0, 32, crt_target_6ae3e }
};
