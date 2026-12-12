/* Slot conversions shared by the startup initializer. Each caller supplies
 * a nonnegative slot below 501. Offset results are byte or element indices. */
#if defined(PROMOTE_SLOT)
long actor_slot_index(long slot);
#pragma aux actor_slot_index parm [eax] value [edx] modify exact [edx];
long actor_slot_index(long slot)
{
    return (short)slot;
}
#elif defined(PROMOTE_ROW)
long actor_row_index(long slot);
#pragma aux actor_row_index parm [eax] value [ebx] modify exact [ebx];
long actor_row_index(long slot)
{
    return (short)slot;
}
#elif defined(DEST_OFFSET)
long actor_destination_offset(long slot);
#pragma aux actor_destination_offset parm [eax] value [edx] modify exact [edx];
long actor_destination_offset(long slot)
{
    return (long)(short)slot * 16;
}
#elif defined(SAVED_OFFSET)
long actor_position_index(long slot);
#pragma aux actor_position_index parm [ebx] value [edx] modify exact [edx];
long actor_position_index(long slot)
{
    return slot * 3;
}
#elif defined(TILE_OFFSET)
extern long tile_offset(long);
#pragma aux tile_offset = parm [edx] value [edx] modify exact [];
long actor_tile_index(long slot);
#pragma aux actor_tile_index parm [ebx] value [edx] modify exact [edx];
long actor_tile_index(long slot)
{
    return tile_offset(tile_offset(slot) << 3) + slot;
}
#endif
