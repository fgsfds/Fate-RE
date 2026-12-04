/* Read the genuine signed entry parameter through its C object. */
long render_parameter_player_si(volatile short player);
#pragma aux render_parameter_player_si parm [eax] value [esi] modify exact [eax];
long render_parameter_player_si(volatile short player) { return player; }
long render_parameter_player_ax(volatile short player);
#pragma aux render_parameter_player_ax parm [eax] value [eax] modify exact [eax];
long render_parameter_player_ax(volatile short player) { return player; }

long render_parameter_player_dx(volatile short player);
#pragma aux render_parameter_player_dx parm [eax] value [edx] modify exact [eax];
long render_parameter_player_dx(volatile short player) { return player; }
