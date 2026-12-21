"""Render README coverage from the CODE audit and verified WMAKE experiments."""
from html import escape


# Distinct demo CODE bytes added by each trial. The three baseline link
# orders count once. Slopes and collision reuse the baseline slphgt
# object. Collision also links clipline from the shared returns trial.
# See experiments/conventional/README.md for the verification commands.
LINKED = (
    ('Interpolation and engine primitives', 1226),
    ('Map editor', 6593),
    ('Palette and input', 1936),
    ('Slope renderer', 4303 - 823),
    ('PCM mixer', 10408),
    ('Board actors and object sequences', 32303 + 18114),
    ('Movement and collision queries', 16182 - 823),
    ('Board path initializers', 13259),
)
ARCHIVED = (
    ('Shared engine returns', 15718 - 225),
    ('Walls and EGA text', 6909),
    ('Startup and gameplay', 4497),
)


def scope_bytes():
    linked = sum(n for _, n in LINKED)
    return linked + sum(n for _, n in ARCHIVED), linked


def progress_svg(audit, libraries):
    """All percentages use the same denominator. Vendor bytes are a subset."""
    total = audit['code_bytes']
    compiler = audit['compiler_instructions']
    tables = audit['compiler_tables_and_alignment']
    inline = audit['inline_assembly']
    standalone = audit['standalone_assembly']
    unknown = audit['unattributed']
    vendor = sum(n for _, n in libraries)
    assembly = inline + standalone
    compiled, linked = scope_bytes()
    if (min(compiler, tables, inline, standalone - vendor, vendor, unknown) < 0
            or compiler + tables + assembly + unknown != total or not 0 < linked <= compiled <= total):
        raise ValueError('Inconsistent restoration diagram counts')

    def pct(n):
        return f'{100 * n / total:.3f}%'

    white, muted, line = '#f4f8fc', '#b1c1d3', '#304056'
    mint, gold, lilac, blue = '#67e5c2', '#ffc37c', '#b5b1ff', '#75bdff'
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 512" width="960" height="512"',
        '     role="img" aria-labelledby="title desc">',
        '  <title id="title">Fate-RE source restoration and conventional build coverage</title>',
        f'  <desc id="desc">Of {total:,} CODE bytes, C generated {compiler:,} instruction bytes. '
        f'Assembly accounts for {assembly:,} bytes, including {inline:,} inline and {vendor:,} precompiled. '
        f'Compiler tables and alignment use {tables:,} bytes. {unknown:,} bytes remain unclassified. '
        f'WMAKE trials cover {compiled:,} bytes, including {linked:,} linked by WLINK.</desc>',
        '  <rect width="960" height="512" rx="16" fill="#101b2b"/>',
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
    parts = [('C instructions', compiler, mint), ('Assembly', assembly, gold),
             ('Compiler tables & alignment', tables, lilac)]
    if unknown:
        parts.append(('Unclassified', unknown, muted))
    x = 36
    for i, (name, count, color) in enumerate(parts):
        col = 36 + i * (888 // len(parts))
        label(col, 103, pct(count), 36, color, 700)
        label(col, 131, name, 18 if len(parts) == 3 else 14, weight=600)
        label(col, 155, f'{count:,} bytes', 16, muted)
        w = 888 * count / total
        bar(x, 178, w, 14, color)
        x += w

    label(36, 234, 'Assembly breakdown', 20, weight=700)
    label(924, 233, f'{assembly:,} bytes in total', 16, muted, end=True)
    for x, name, n in ((36, 'Inline assembly', inline),
                       (332, 'Standalone ASM & tables', standalone - vendor),
                       (628, 'Vendor libraries', vendor)):
        label(x, 266, name, 17, muted)
        label(x, 295, f'{n:,} B', 21, gold, 600)
        label(x + 121, 295, pct(n), 18)

    bar(36, 322, 888, 1, line)
    label(36, 365, 'Conventional build trials', 24, weight=700)
    label(924, 364, 'Share of demo CODE', 17, muted, end=True)
    for y, name, trials, n, color in (
        (407, 'WMAKE', len(LINKED + ARCHIVED), compiled, blue),
        (447, 'WLINK', len(LINKED), linked, mint),
    ):
        label(36, y, name, 18, color, 700)
        label(152, y, f'{trials} trials', 17, muted)
        bar(243, y - 12, 426, 10, line)
        bar(243, y - 12, 426 * n / total, 10, color)
        label(804, y, f'{n:,} B', 18, end=True)
        label(924, y, pct(n), 18, color, 700, end=True)
    label(36, 489, 'WMAKE coverage includes the WLINK trials. The full demo still uses the custom packer.', 16, muted)
    return '\n'.join([*svg, '  </g>', '</svg>', ''])


def trial_details(total):
    compiled, linked = scope_bytes()
    rows = ['| Source group | Verified through | Distinct bytes added |', '| --- | --- | ---: |']
    for stage, trials in (('WLINK', LINKED), ('WLIB', ARCHIVED)):
        rows.extend(f'| {name} | {stage} | {n:,} |' for name, n in trials)
    return '\n'.join([
        '<details>',
        '<summary>How the WMAKE and WLINK trials were counted</summary>',
        '',
        f'WMAKE built {compiled:,} distinct CODE bytes ({100 * compiled / total:.3f}%).',
        f'WLINK placed {linked:,} of those bytes ({100 * linked / total:.3f}% of demo CODE)',
        'in isolated DOS/4G executables with native LE relocations. The other',
        'trials stop at source-built WLIB archives.',
        '',
        *rows,
        '',
        'Each demo byte counts once. The three interpolation link orders use the same',
        'objects. The slope renderer and collision trial reuse the 823-byte',
        'height query module from the first trial. The 225 bytes of',
        '`clipinsideboxline` count under collision once linked. The counts',
        'exclude test callers, temporary return stubs and runtime',
        'libraries. See the [build experiments](experiments/conventional/README.md)',
        'for the commands and verification results.',
        '',
        '</details>',
    ])
