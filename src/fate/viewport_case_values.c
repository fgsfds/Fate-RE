/* Original argument values in the retained viewport case routes. */
long viewport_case_top_origin(void);
#pragma aux viewport_case_top_origin value [edx] modify exact [edx];
long viewport_case_top_origin(void)
{
    return 0;
}

/* EBX already carries the full-height bottom edge from viewport setup. */
long viewport_case_max_bottom(long maximum_bottom);
#pragma aux viewport_case_max_bottom parm [ebx] value [ecx] modify exact [ecx];
long viewport_case_max_bottom(long maximum_bottom)
{
    return maximum_bottom;
}
