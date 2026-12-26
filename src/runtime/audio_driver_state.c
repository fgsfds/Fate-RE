/* The lockable HMI driver, scheduler and detector state. */
#include "hmidrv.h"
#include "hmitimer.h"

char driver_state_start[4] = { 0 };
AudioSystem audio_system = {
    0, { 0 }, { 0 }, { 0 }, { 0 },
    { { -1UL, -1UL, -1UL }, { -1UL } }
};

/* All unused timer fields except the callbacks start with every bit set. */
#define FOUR(x) x, x, x, x
#define SIXTEEN(x) FOUR(x), FOUR(x), FOUR(x), FOUR(x)
AudioTimers audio_timers = {
    { 0 }, -1UL, { 0 }, { SIXTEEN(-1UL) }, { SIXTEEN(-1UL) },
    { SIXTEEN({ -1UL }) }, { SIXTEEN({ -1UL }) }, -1UL
};
#undef SIXTEEN
#undef FOUR

AudioDetector audio_detector = { 0 };

const char *audio_errors[24] = {
    "Error Code Does Not Indicate An Error",
    "Specified Driver Is Not Loaded",
    "Specified Pointer Is NULL",
    "Detection System Is Already Initialized",
    "File Open Failure",
    "Memory Allocation Failure",
    "Invalid Driver ID",
    "Driver Not Found",
    "Detection System Failed To Find Hardware",
    "Driver Already Loaded Using Specified Handle",
    "Invalid Handle",
    "No Handles Available",
    "Hardware Already Paused",
    "Hardware Not Paused",
    "Data Is Not Valid",
    "HMI*.386 File Open Failure",
    "Incorrect Port",
    "Incorrect IRQ",
    "Incorrect DMA",
    "Incorrect DMA/IRQ",
    "Stream Already Playing",
    "Stream Empty",
    "Stream Already Paused",
    "Stream Not Paused"
};

unsigned long dma_count_ports[8] = { 1, 3, 5, 7, 0xc2, 0xc6, 0xca, 0xce };

extern void service_audio_driver_0(void);
extern void service_audio_driver_1(void);
extern void service_audio_driver_2(void);
extern void service_audio_driver_3(void);
extern void service_audio_driver_4(void);

void (*audio_driver_services[5])(void) = {
    service_audio_driver_0, service_audio_driver_1, service_audio_driver_2,
    service_audio_driver_3, service_audio_driver_4
};
char driver_state_end[4] = { 0 };
