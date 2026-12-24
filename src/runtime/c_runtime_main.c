extern unsigned long argument_workspace_size;
extern unsigned char *argument_workspace_end;
extern int argc_value;
extern char **argv_pointer;
extern unsigned stackavail(void);
#pragma aux stackavail modify exact [eax];
extern void common_init(void);
#pragma aux common_init modify exact [eax];
extern int game_main(int, char **);
#pragma aux game_main modify exact [eax edx];
extern void runtime_exit(int);
#pragma aux runtime_exit modify exact [eax];
/* Watcom's 386 alloca convention. Declaring the ESP change lets the
   compiler keep the workspace alive until the entry frame unwinds. */
extern void *reserve_argument_workspace(unsigned);
#pragma aux reserve_argument_workspace = "sub esp,eax" parm nomemory [eax] value [esp] modify exact nomemory [esp];

void runtime_main(void);
#pragma aux runtime_main "__CMain" modify exact [eax];
void runtime_main(void)
{
    unsigned long size;
    unsigned char *workspace;
    size = (argument_workspace_size + 3) & ~3UL;
    if (size < stackavail())
        workspace = reserve_argument_workspace(size);
    else
        workspace = 0;
    argument_workspace_end = (unsigned char *)((unsigned long)workspace + argument_workspace_size);
    common_init();
    runtime_exit(game_main(argc_value, argv_pointer));
}
