"""Render README coverage from the CODE audit and verified WMAKE experiments."""
from code_attribution import assembly_bytes


# Additional demo CODE bytes and unique LE sites in each link trial.
# Recount with experiments/conventional/check_scope.py. The baseline link
# orders count once. Slopes and collision reuse the baseline slphgt
# object. Collision also links clipline from the shared returns trial.
# Of 70,984 renderer bytes, 4,330 (105 sites) also occur in earlier trials.
# The reciprocal now appears here first. The scope check reconstructs the
# union from the actual module ranges and independent demo LE records.
DEMO_CODE_SITES = 22549
LINKED = (
    ('Interpolation and engine primitives', 1226, 67),
    ('Map editor', 6596, 124),
    ('Palette and input', 1936, 107),
    ('Slope renderer', 4303 - 823, 254),
    ('PCM mixer', 10408, 640),
    ('Board actors, sequences and crushers', 32303 + 18114 + 3766 + 391 + 181, 4535 + 133 + 34 + 17),
    ('Movement and collision queries', 10309 + 9057 - 823, 235 + 122 - 33),
    ('Board paths and actor routing', 13259 + 1886, 839 + 176),
    ('Wall and slope geometry', 1192 + 170 + 425 + 3752, 56 + 186),
    ('Cache, networking and DPMI', 11881 + 10, 709),
    ('VESA, room and sprite renderer', 70984 - 4330, 3999 - 105),
    ('Rotated sprites and overhead map', 8116 + 639 + 5380, 293 + 30 + 289),
    ('TASM rasterizer', 5055, 367),
    ('Startup and gameplay', 4497, 274),
    ('Presentation, sound and settings', 12888, 576),
    ('Menus, configuration and game loop', 12069, 734),
    ('Board updates, hit dispatch and input', 8098 + 1078, 536 + 97),
    ('Slot transfers and board entry', 5432 + 5409 + 541, 254 + 253 + 31),
    ('HMI drivers, timers and sampled audio', 13020 + 1168, 433 + 43),
    ('Multiplayer gameplay and input', 493 + 3958 + 9760, 836),
    ('Playback, spawn, teleport, ripples and RNG', 2910 + 58, 136 + 1),
    ('Level scripts and gameplay', 2 + 815 + 462 + 737 + 935 + 308 + 941 + 433 + 334 + 582 + 1245 + 647,
     55 + 34 + 46 + 81 + 23 + 61 + 23 + 24 + 41 + 113 + 31),
    ('Stream and DOS file services', 7331, 54),
    # The stream trial already covers memset, toupper, both fill functions and _fmemmove.
    ('String and memory functions', 1554 - 24 - 14 - 163 - 98, 10),
    ('x87 emulator, startup and hooks', 12838 + 10 + 29 + 603 + 291, 400 + 36 + 7),
    ('DOS vectors and stream formatting', 52 + 43 + 150 + 18 + 34, 4),
    ('Arguments, environment and x87 detection', 422 + 212 + 132, 32),
    ('Stack checks and x87 setup', 72 + 39, 4),
    ('Near-heap growth and program break', 1439 + 385, 33 + 12),
)
ARCHIVED = ()


def scope_bytes():
    linked = sum(n for _, n, _ in LINKED)
    return linked + sum(n for _, n in ARCHIVED), linked


def linked_sites():
    return sum(n for _, _, n in LINKED)


def progress_table(audit, libraries):
    """Report the default source and library shares alongside independent WLINK coverage."""
    total = audit['code_bytes']
    compiler = audit['compiler_instructions']
    tables = audit['compiler_tables_and_alignment']
    unknown = audit['unattributed']
    vendor = sum(n for _, n in libraries)
    assembly = assembly_bytes(audit['standalone_assembly'], audit['inline_assembly'], vendor)['combined']
    keep = audit['preserved_assembly']
    compiled, linked = scope_bytes()
    if (min(compiler, tables, unknown) < 0 or any(n < 0 for _, n in libraries)
            or type(keep) is not int or not 0 <= keep <= assembly
            or compiler + tables + assembly + vendor + unknown != total or not 0 < linked <= compiled <= total):
        raise ValueError('Inconsistent restoration diagram counts')

    def bar(n):
        # A 24-cell track has 192 steps. Small shares still get a partial cell.
        full, part = divmod(round(192 * n / total), 8)
        fill = '█' * full + (' ▏▎▍▌▋▊▉'[part] if part else '')
        return fill.ljust(24, '░')

    rows = ['| Measure | Share of CODE | Progress |', '| --- | ---: | --- |']
    for name, count in (('Restored C', compiler), ('ASM to reconstruct', assembly - keep),
                        ('ASM to keep', keep), ('WMAKE / WLINK', linked),
                        ('Precompiled libraries', vendor)):
        rows.append(f'| {name} | **{100 * count / total:.3f}%** | `{bar(count)}` |')
    return '\n'.join(rows)


def trial_details(total):
    compiled, linked = scope_bytes()
    rows = ['| Source group | Verified through | Distinct bytes added | LE sites added |',
            '| --- | --- | ---: | ---: |']
    rows.extend(f'| {name} | WLINK | {n:,} | {sites:,} |' for name, n, sites in LINKED)
    rows.extend(f'| {name} | WLIB | {n:,} | — |' for name, n in ARCHIVED)
    return '\n'.join([
        '<details>',
        '<summary>How the WMAKE and WLINK trials were counted</summary>',
        '',
        f'WMAKE built {compiled:,} distinct CODE bytes ({100 * compiled / total:.3f}%).',
        f'WLINK placed {linked:,} of those bytes ({100 * linked / total:.3f}% of demo CODE)',
        'in isolated DOS/4G executables with native LE relocations.',
        'The table counts each demo byte once, even when several trials use it.',
        '',
        f'The linked ranges contain **{linked_sites():,} of {DEMO_CODE_SITES:,} unique LE relocation',
        f'sites in demo CODE ({100 * linked_sites() / DEMO_CODE_SITES:.3f}%)**. This measures the',
        'subsystems tested with WLINK. The full executable still uses Python to',
        'place the objects and emit all 23,359 LE records. Cross-page records',
        'count once per site. The 801 sites outside CODE are excluded.',
        '',
        *rows,
        '',
        'Each demo byte counts once. The three interpolation link orders use the same',
        'objects. The slope, collision and geometry trials reuse the 823-byte',
        'height query module. The renderer links the VESA services, including',
        'the DOS cleanup callback and state reset. The overhead map calls the',
        'polygon clipper and filler. Rotated sprites use a separate four-corner',
        'clipper. The palette loader calls the rasterizer to set the translucency',
        'table. Together the linked objects call 39 of the 41 TASM entries.',
        'WCC386 compiles 70,984 bytes in one renderer object. Its first 54,569',
        'bytes follow the demo continuously from DPMI through the neighboring',
        'sector height query. WLINK resolves three switch tables and 24 references',
        'to the separate 696-byte video constants. The front-end trial reuses',
        'interpolation, input, palette and the weapon update. WLINK places all',
        '15,194 bytes together, including the video console and CD control. It',
        'resolves 13 configuration pointers in DATA. The menu trial links',
        'text selection, configuration and controls to startup, shutdown and the',
        'game loop. Both paths share eight subsystem flags. The preview and',
        'game loop use the same player state across separate public ranges.',
        'WLINK resolves 376 pointers outside CODE, including 311 in the keyboard',
        'tables. The private row renderer and its preceding public remain outside',
        'the verified ranges. The menu cache uses a temporary target for the marker return.',
        'The HMI trial links 11 driver, timer and sample modules to the mixer',
        'service and both PCM dispatch tables. It emits 30 DATA pointers for',
        'the timer stack, driver services and error messages.',
        'The script trial keeps 21 empty board hooks distinct. Gameplay dispatch,',
        'projectiles, floating sprites, teleporters, board save and restore, loading',
        'and status use shared game state. Temporary callbacks for boards 3 and 4',
        'are excluded.',
        'The stream trial links 78 entries, the DOS error table, descriptor defaults',
        'and near-heap state. WLINK resolves allocation, release, the descriptor',
        'pointer and both references to the interrupt vector table. The total',
        'excludes the test harness, CLIB3R support code and linker padding.',
        'The string trial links 21 CODE modules without a runtime library. It',
        'shares 299 bytes with the stream trial, including both assembly fills.',
        'The menu trial also links the x87 emulator and its two startup callbacks',
        'from a source-built library. The exact build keeps its existing C for',
        'these ranges. This link adds no restored C credit.',
        'The front end links both near-heap members from a source-built archive.',
        'Both calls to the break handler resolve to the same entry. WLINK',
        'emits all 45 heap sites without using the exact builder.',
        'The network trial includes',
        'the two engine heap wrappers and all 15 packet exits. The multiplayer',
        'trial links that same library to input, frame processing, packet reception,',
        'the overlay and player synchronization. It adds 15 internal calls. The counts',
        'exclude test callers, temporary return stubs and precompiled library',
        'code. See the [build experiments](experiments/conventional/README.md)',
        'for commands, verification results and the [relocation count](experiments/conventional/check_scope.py).',
        '',
        '</details>',
    ])
