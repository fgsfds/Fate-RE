/* Honor the adapter override before probing the display BIOS. */
extern short video_adapter_override;
extern short detect_video_adapter(void);
#pragma aux detect_video_adapter "detect_video_adapter_" value [ax] modify exact [eax];
short probe_video_adapter_override(void);
#pragma aux probe_video_adapter_override value [ax] modify exact [eax];
short probe_video_adapter_override(void)
{
    if (video_adapter_override)
        return video_adapter_override;
    return detect_video_adapter();
}
