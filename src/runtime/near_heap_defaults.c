/* No regions or cached free space before the first allocation. */
#include "heapreg.h"

#pragma data_seg("_DATA", "DATA")
HeapRegion *near_heap_head = 0;
HeapRegion *near_heap_rover = 0;
unsigned largest_prior_free_block = 0;
#pragma data_seg()
