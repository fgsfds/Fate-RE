/* Initialized shell names and extensions used by the DOS runtime. */
#pragma data_seg("CONST", "DATA")
struct RuntimeShellStrings {
    char comspec[8], cmd_exe[8], default_shell[12], cmd_name[4];
    char command_name[8], current_directory_prefix[3];
    char batch_extension[5], com_extension[5], exe_extension[5];
    char spawn_comspec[8], spawn_cmd[4], spawn_command[8];
};
struct RuntimeShellStrings runtime_shell_strings = {
    "COMSPEC", "CMD.EXE", "COMMAND.COM", "CMD", "COMMAND", ".\\",
    ".bat", ".com", ".exe", "COMSPEC", "CMD", "COMMAND"
};
#pragma data_seg()
