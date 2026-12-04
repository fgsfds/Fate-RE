/* The 40-byte sector uses a five-times index and SIB scale 8. */
typedef struct {
    short first_wall;
    short wall_count;
    long ceiling_z;
} overhead_sector_wall_fields;

typedef struct {
    long floor_z;
    long reserved;
} overhead_sector_floor_field;

extern volatile overhead_sector_wall_fields sector_wall_fields[];
extern volatile overhead_sector_floor_field sector_floor_field[];

extern void bind_wall_range(long, long);
#pragma aux bind_wall_range = parm [edx] [ebx] modify exact [];

void overhead_wall_range(unsigned long);
#pragma aux overhead_wall_range parm [eax] modify exact [edx ebx];
void overhead_wall_range(unsigned long sector_times_five)
{
    long first = sector_wall_fields[sector_times_five].first_wall;
    long count = sector_wall_fields[sector_times_five].wall_count;
    bind_wall_range(first, count);
}

long overhead_ceiling_z(unsigned long);
#pragma aux overhead_ceiling_z parm [eax] value [ebx] modify exact [ebx];
long overhead_ceiling_z(unsigned long sector_times_five)
{
    return sector_wall_fields[sector_times_five].ceiling_z;
}

long overhead_floor_z(unsigned long);
#pragma aux overhead_floor_z parm [eax] value [eax] modify exact [eax];
long overhead_floor_z(unsigned long sector_times_five)
{
    return sector_floor_field[sector_times_five].floor_z;
}

unsigned long overhead_sector_index(unsigned long);
#pragma aux overhead_sector_index parm [ebx] value [eax] modify exact [eax];
unsigned long overhead_sector_index(unsigned long index)
{
    return (index << 2) + index;
}

long overhead_wall_end(long, long);
#pragma aux overhead_wall_end parm [edx] [ebx] value [ecx] modify exact [ecx];
long overhead_wall_end(long first, long count)
{
    return first + count;
}

unsigned long overhead_wall_byte_offset(unsigned long);
#pragma aux overhead_wall_byte_offset parm [edx] value [edx] modify exact [edx];
unsigned long overhead_wall_byte_offset(unsigned long first)
{
    return first << 5;
}
