/* The close entry transfers directly to the descriptor implementation. */
extern int close_descriptor(int);
#pragma aux close_descriptor aborts modify exact [eax];
int close_transfer(int handle);
#pragma aux close_transfer "close_";
int close_transfer(int handle)
{
    return close_descriptor(handle);
}
