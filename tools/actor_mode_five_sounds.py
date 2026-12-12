"""Compiler contexts and placements for the two mode-five sound paths."""

# Start offsets within each mode-five routine. The first action reuses
# the sight path's indexed choice, the second scales DI into EDX instead.
CHOICES = (
    (0x2b8, 'sight_sound_31_'), (0x2e0, 'sight_sound_56_'),
    (0x308, 'sight_sound_84_'), (0x330, 'sight_sound_70_'),
    (0x356, 'emit_actor_sound_'),
    (0x415, 'sight_sound_31_'), (0x43d, 'action_sound_56_'),
    (0x45f, 'action_sound_84_'), (0x481, 'action_sound_70_'),
    (0x4a1, 'emit_actor_sound_'),
    (0x569, 'second_action_sound_'), (0x591, 'action_sound_56_'),
    (0x5b3, 'action_sound_84_'), (0x5d5, 'action_sound_70_'),
    (0x5f5, 'emit_actor_sound_'),
)
PROFILES = {'one': 0x17da9, 'two': 0x17784}
LAYOUT = {
    'm5sight': (169, (('sight_sound_31_', 0), ('sight_sound_56_', 39),
                      ('sight_sound_84_', 78), ('sight_sound_70_', 117),
                      ('emit_actor_sound_', 156))),
    'm5act': (138, (('action_sound_56_', 0), ('action_sound_84_', 33),
                    ('action_sound_70_', 66), ('second_action_sound_', 99))),
}


def size(public):
    if public == 'emit_actor_sound_':
        return 12
    return 32 if public.startswith('action_sound_') else 38


def placements():
    for profile, base in PROFILES.items():
        for offset, public in CHOICES:
            unit = 'm5sight' if public.startswith(('sight_', 'emit_')) else 'm5act'
            yield f'mode_five_{profile}_sound_{offset:x}_', base + offset, public, unit
