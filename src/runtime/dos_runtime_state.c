typedef void (*RuntimeHook)(void);
extern RuntimeHook runtime_hook;

RuntimeHook exchange_runtime_hook(RuntimeHook replacement)
{
    RuntimeHook previous = runtime_hook;
    runtime_hook = replacement;
    return previous;
}
