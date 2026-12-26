"""Render README coverage from the CODE audit and verified WMAKE experiments."""
from html import escape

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
    ('Stream and DOS file services', 3690, 34),
)
ARCHIVED = ()


def scope_bytes():
    linked = sum(n for _, n, _ in LINKED)
    return linked + sum(n for _, n in ARCHIVED), linked


def linked_sites():
    return sum(n for _, _, n in LINKED)


def progress_svg(audit, libraries):
    """Use CODE bytes for source and build coverage, and distinct sites for relocations."""
    total = audit['code_bytes']
    compiler = audit['compiler_instructions']
    tables = audit['compiler_tables_and_alignment']
    inline = audit['inline_assembly']
    unknown = audit['unattributed']
    vendor = sum(n for _, n in libraries)
    counts = assembly_bytes(audit['standalone_assembly'], inline, vendor)
    standalone, assembly = counts['standalone'], counts['combined']
    compiled, linked = scope_bytes()
    if (min(compiler, tables, unknown) < 0 or any(n < 0 for _, n in libraries)
            or compiler + tables + assembly + vendor + unknown != total or not 0 < linked <= compiled <= total):
        raise ValueError('Inconsistent restoration diagram counts')

    def pct(n):
        return f'{100 * n / total:.3f}%'

    white, muted, line = '#f4f8fc', '#b1c1d3', '#304056'
    mint, gold, lilac, blue = '#67e5c2', '#ffc37c', '#b5b1ff', '#75bdff'
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 552" width="960" height="552"',
        '     role="img" aria-labelledby="title desc">',
        '  <title id="title">Fate-RE source restoration and conventional build coverage</title>',
        f'  <desc id="desc">Of {total:,} CODE bytes, C generated {compiler:,} instruction bytes. '
        f'Source assembly accounts for {assembly:,} bytes ({pct(assembly)}), including {inline:,} inline '
        f'and {standalone:,} standalone. Precompiled libraries supply {vendor:,} bytes ({pct(vendor)}). '
        f'Compiler tables and alignment use {tables:,} bytes. {unknown:,} bytes remain unclassified. '
        f'WMAKE trials cover {compiled:,} bytes, including {linked:,} linked by WLINK. '
        f'The linked ranges contain {linked_sites():,} of {DEMO_CODE_SITES:,} LE sites in CODE.</desc>',
        '  <rect width="960" height="552" rx="16" fill="#101b2b"/>',
        '  <g font-family="Segoe UI, Arial, sans-serif">',
    ]

    def label(x, y, value, size=17, color=white, weight=400, end=False):
        anchor = ' text-anchor="end"' if end else ''
        svg.append(f'    <text x="{x}" y="{y}" fill="{color}" font-size="{size}" '
                   f'font-weight="{weight}"{anchor}>{escape(value)}</text>')

    def bar(x, y, w, h, color):
        svg.append(f'    <rect x="{x:.2f}" y="{y}" width="{w:.2f}" height="{h}" fill="{color}"/>')

    label(36, 45, 'Source restoration', 26, weight=700)
    label(924, 44, f'{total:,} CODE bytes', 18, muted, end=True)
    parts = [('C instructions', compiler, mint), ('Remaining assembly', assembly, gold),
             ('Precompiled libraries', vendor, blue), ('C tables & alignment', tables, lilac)]
    if unknown:
        parts.append(('Unclassified', unknown, muted))
    x = 36
    for i, (name, count, color) in enumerate(parts):
        col = 36 + i * (888 // len(parts))
        label(col, 103, pct(count), 36 if len(parts) == 4 else 30, color, 700)
        label(col, 131, name, 18 if len(parts) == 4 else 15, weight=600)
        label(col, 155, f'{count:,} bytes', 16, muted)
        w = 888 * count / total
        bar(x, 178, w, 14, color)
        x += w

    label(36, 234, 'Assembly from source', 20, weight=700)
    label(924, 233, f'{assembly:,} bytes in total', 16, muted, end=True)
    for x, name, n in ((36, 'Inline assembly', inline),
                       (480, 'Standalone assembly, tables & alignment', standalone)):
        label(x, 266, name, 17, muted)
        label(x, 295, f'{n:,} B', 21, gold, 600)
        label(x + 121, 295, pct(n), 18)

    bar(36, 322, 888, 1, line)
    label(36, 365, 'Conventional build trials', 24, weight=700)
    label(924, 364, 'Share of demo CODE', 17, muted, end=True)
    for y, name, detail, n, base, units, color in (
        (407, 'WMAKE', f'{len(LINKED + ARCHIVED)} groups', compiled, total, f'{compiled:,} B', blue),
        (447, 'WLINK', f'{len(LINKED)} groups', linked, total, f'{linked:,} B', mint),
        (487, 'LE sites', 'covered', linked_sites(), DEMO_CODE_SITES,
         f'{linked_sites():,} / {DEMO_CODE_SITES:,}', lilac),
    ):
        label(36, y, name, 18, color, 700)
        label(152, y, detail, 17, muted)
        bar(243, y - 12, 426, 10, line)
        bar(243, y - 12, 426 * n / base, 10, color)
        label(804, y, units, 17, end=True)
        label(924, y, f'{100 * n / base:.3f}%', 18, color, 700, end=True)
    label(36, 529, 'WMAKE includes the WLINK trials. The full build still uses Python to place code and emit LE fixups.', 16, muted)
    return '\n'.join([*svg, '  </g>', '</svg>', ''])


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
        'The stream trial links 55 entries, the DOS error table and the descriptor',
        'defaults. WLINK resolves the pointer into the descriptor table. Support',
        'code from CLIB3R and the test harness are excluded from this total.',
        'The network trial includes',
        'the two engine heap wrappers and all 15 packet exits. The multiplayer',
        'trial links that same library to input, frame processing, packet reception,',
        'the overlay and player synchronization. It adds 15 internal calls. The counts',
        'exclude test callers, temporary return stubs and runtime',
        'libraries. See the [build experiments](experiments/conventional/README.md)',
        'for commands, verification results and the [relocation count](experiments/conventional/check_scope.py).',
        '',
        '</details>',
    ])
