"""Verify HMI data against the complete OMF providers and the loaded image."""
from bind_initialized_data import bind_data_fields, local_string, verify_data_span
from match_objects import read_object
from omf_fixups import read_externals, read_fixups
from verify_c_leaf import DATA_OFFSETS, LEAVES

# Complete audio modules, including their original resident-range entry points.
HMI_GROUPS = {
    'timercb': (1858, (
        'timer_module_noop_', 'timer_initialize_', 'timer_shutdown_', 'timer_register_callback_',
        'timer_set_frequency_', 'timer_remove_callback_', 'timer_get_frequency_',
        'timer_set_divisor_', 'timer_dispatch_callbacks_', 'default_timer_callback_',
        'timer_tail_noop_')),
    'hmictrl': (195, (
        'audio_init_noop_', 'audio_system_init_', 'audio_system_shutdown_', 'audio_noop_61816_')),
    'drvinit': (2415, (
        'audio_noop_6182b_', 'audio_driver_init_', 'audio_driver_shutdown_',
        'allocate_audio_buffer_', 'allocate_dpmi_audio_buffer_', 'release_dpmi_audio_buffer_',
        'service_audio_driver_0_', 'service_audio_driver_1_', 'service_audio_driver_2_',
        'service_audio_driver_3_', 'service_audio_driver_4_', 'audio_noop_62185_')),
    'audstart': (650, (
        'audio_noop_6219f_', 'queue_audio_sample_', 'request_sample_stop_',
        'request_all_samples_stop_', 'audio_noop_62414_')),
    'audctrl': (1646, (
        'audio_noop_62429_', 'read_driver_field_1c_', 'set_sample_field_2c_',
        'get_sample_field_2c_', 'get_sample_field_58_', 'get_sample_field_30_',
        'set_sample_field_44_', 'get_sample_field_44_', 'set_sample_field_34_',
        'get_sample_field_34_', 'get_sample_field_48_', 'get_sample_identifier_',
        'find_sample_by_identifier_', 'read_driver_field_54_', 'sample_is_inactive_',
        'audio_noop_62a82_')),
    'hmilock': (1806, (
        'audio_empty_range_stub_657ed_', 'initialize_audio_backend_', 'shutdown_audio_backend_',
        'audio_empty_range_stub_65ee6_')),
    'hmiimage': (722, (
        'audio_empty_range_stub_65efb_', 'load_audio_driver_image_', 'unload_audio_driver_image_',
        'audio_empty_range_stub_661b8_')),
    'hmiwork': (276, (
        'audio_empty_range_stub_661cd_', 'allocate_driver_workspace_',
        'release_driver_workspace_', 'set_workspace_allocate_hook_',
        'set_workspace_release_hook_', 'audio_empty_range_stub_662cc_')),
    'hmicaps': (175, (
        'audio_empty_range_stub_662e1_', 'query_driver_interface_', 'audio_dispatch_noop_')),
    'hmindet': (3193, (
        'audio_detection_noop_', 'open_audio_detector_', 'close_audio_detector_',
        'detect_audio_driver_', 'load_detector_command_table_', 'find_working_audio_driver_',
        'find_next_working_audio_driver_', 'query_detected_audio_parameters_',
        'apply_detected_audio_parameters_', 'audio_detection_end_')),
    'hmierr': (84, (
        'audio_detection_lookup_start_', 'lookup_audio_detector_value_',
        'audio_detection_lookup_end_')),
}

# Each driver file name belongs to the object that actually loads it.
LOADERS = {'hmindet': ('open_audio_detector_', 2), 'hmiimage': ('load_audio_driver_image_', 1)}
# The two bridge blocks have no pointer initializers. The original assembler
# gave each its own end marker before the linker's inter-module alignment.
STORAGE = {
    'dmstate': ('audio driver exchange', 250, (
        ('_dpmi_state_start', 0), ('_copied_driver_record', 4),
        ('_driver_records', 84), ('_driver_records_selector', 88),
        ('_driver_callbacks', 92), ('_driver_callbacks_selector', 96),
        ('_dpmi_memory_info', 100), ('_real_mode_audio_registers', 148),
        ('_detector_parameter_ax', 228), ('_detector_parameter_cl', 232),
        ('_detector_parameter_ch', 236), ('_detector_parameter_dx', 240),
        ('_driver_selector', 244), ('_dpmi_state_end', 246))),
    'mixstate': ('software mixer state', 72, (
        ('_mixer_state_start', 0), ('_pcm_current_sample', 4), ('_pcm_mix_end', 8),
        ('_pcm_mix_buffer_bytes', 12), ('_pcm_mix_cursor', 16), ('_pcm_previous_sample', 20),
        ('_pcm_sample_end', 24), ('_pcm_fractional_step', 28), ('_pcm_source_step', 32),
        ('_pcm_mix_flags', 40), ('_pcm_output_flags', 48), ('_pcm_left_gain', 52),
        ('_pcm_right_gain', 56), ('_pcm_selected_mixer', 64), ('_mixer_state_end', 68))),
}
UNITS = ('timstate', 'hmidata', *STORAGE, *LOADERS)


def check_storage(name, size, expected, shapes, data, publics):
    base = DATA_OFFSETS[expected[0][0]]
    if (shapes != [('_DATA', 'DATA', size)]
            or publics != [(data, off, symbol) for symbol, off in expected]
            or any(DATA_OFFSETS.get(k, base + off) != base + off for k, off in expected)):
        raise ValueError(f'{name} initialized layout differs')
    return base


def sections(name, blob, *, layout=None):
    """Return complete initialized segments, using OMF fixups for all pointers."""
    segments, publics = read_object(blob)
    parts = [(i, s['name'], s['cls'], len(s['data'])) for i, s in enumerate(segments)
             if s and s['data']]
    shapes = [item[1:] for item in parts]
    externals = read_externals(blob)
    fixes = read_fixups(blob, allow_unfixed_lidata=name not in LOADERS)

    if name in LOADERS:
        owner, count = LOADERS[name]
        size, routines = HMI_GROUPS[name]
        if shapes != [('_TEXT', 'CODE', size), ('CONST', 'DATA', 11)]:
            raise ValueError(f'{name} segment layout differs')
        code, pool = (item[0] for item in parts)
        if layout is None:
            first = LEAVES[routines[0]][0]
            layout = [(sym, LEAVES[sym][0] - first) for sym in routines]
        if publics != [(code, off, sym) for sym, off in layout]:
            raise ValueError(f'{name} CODE publics differ')
        start = dict(layout)[owner]
        end = start + LEAVES[owner][1]
        local = [f for f in fixes if f.target[0] == 0]
        if (any(f.segment != code for f in fixes) or len(local) != count
                or any(f.target != (0, pool) or not start < f.offset <= end-4 for f in local)):
            raise ValueError(f'{name} file name references differ')
        for fix in local:
            insn = segments[code]['data'][fix.offset-1:fix.offset+4]
            anchor = local_string(owner, segments, fix, insn)
        return {'CONST': ('HMI ' + ('detector' if name == 'hmindet' else 'driver') + ' filename',
                          DATA_OFFSETS[anchor], bytes(segments[pool]['data']), {}, set())}

    if name in STORAGE:
        kind, size, expected = STORAGE[name]
        if not parts or externals != [None] or fixes:
            raise ValueError(f'Unexpected {name} pointer or empty storage')
        data = parts[0][0]
        base = check_storage(name, size, expected, shapes, data, publics)
        return {'_DATA': (kind, base, bytes(segments[data]['data']), {}, set())}

    if name == 'timstate':
        if not parts:
            raise ValueError('Unexpected interrupt state layout')
        data = parts[0][0]
        expected = (
            ('_timer_state_start', 0), ('_old_vector_offset', 4), ('_old_vector_selector', 8),
            ('_dispatch_offset', 16), ('_dispatch_selector', 20), ('_irq_stack', 22),
            ('_irq_stack_selector', 26), ('_saved_stack', 30), ('_saved_stack_selector', 34),
            ('_dispatch_stack', 8230), ('_saved_chain_eax', 8234), ('_inside_timer_irq', 8238),
            ('_pit_programming_enabled', 8240), ('_use_dpmi_vector', 8244), ('_timer_state_end', 8248))
        base = check_storage(name, 8252, expected, shapes, data, publics)
        if len(fixes) != 1 or externals != [None, '_dispatch_stack']:
            raise ValueError('Timer stack layout or reference differs')
        symbols = {symbol: base + off for seg, off, symbol in publics}
        payload, targets = bind_data_fields(data, segments[data]['data'], externals, fixes, symbols)
        if targets != {symbols['_irq_stack'] - base: symbols['_dispatch_stack']}:
            raise ValueError('Initial IRQ stack pointer must address the top of the stack')
        return {'_DATA': ('timer interrupt stack and vectors', base, payload, targets, set())}

    if name != 'hmidata' or shapes != [('CONST', 'DATA', 562), ('_DATA', 'DATA', 1384)]:
        raise ValueError('Unexpected driver state layout')
    pool, data = (item[0] for item in parts)
    names = ('_driver_state_start', '_audio_system', '_audio_timers', '_audio_detector',
             '_audio_errors', '_dma_count_ports', '_audio_driver_services', '_driver_state_end')
    base = DATA_OFFSETS[names[0]]
    services = [f'service_audio_driver_{i}_' for i in range(5)]
    if (publics != [(data, DATA_OFFSETS[s] - base, s) for s in names]
            or externals != [None, *services] or len(fixes) != 29):
        raise ValueError('Unexpected driver state publics or callbacks')
    # WCC groups the error strings in CONST. WLINK resolves five CODE
    # pointers from the service functions in the driver initialization module.
    strings = bytes(segments[pool]['data'])
    code_sites = {f.offset for f in fixes if f.target[0] == 2}
    symbols = {s: LEAVES[s][0] - 0x35600 for s in services}
    symbols['messages'] = DATA_OFFSETS['_audio_error_pool']
    payload, targets = bind_data_fields(data, segments[data]['data'], externals, fixes, symbols,
                                        constants={pool: ('messages', strings)})
    labels = DATA_OFFSETS['_audio_errors'] - base
    callbacks = DATA_OFFSETS['_audio_driver_services'] - base
    if (code_sites != set(range(callbacks, callbacks + 4 * len(services), 4))
            or [targets[k] for k in sorted(code_sites)] != [symbols[s] for s in services]):
        raise ValueError('Unexpected driver callback order')
    if targets.keys() - code_sites != set(range(labels, labels + 24 * 4, 4)):
        raise ValueError('Unexpected message pointer layout')
    return {'CONST': ('HMI status messages', symbols['messages'], strings, {}, set()),
            '_DATA': ('HMI driver, timer and detector state', base, payload, targets, code_sites)}


def verify(name, exe, blob, loaded=None, pointers=None):
    rows = []
    for segment, args in sections(name, blob).items():
        kind, offset, payload, targets, code_sites = args
        row = verify_data_span(exe, blob, name + '.obj', kind, offset, payload, targets,
                               loaded=loaded, pointers=pointers, code_sites=code_sites)
        rows.append(dict(row, object_segment=segment))
    return rows
