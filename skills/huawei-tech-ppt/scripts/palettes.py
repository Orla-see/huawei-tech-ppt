"""Choose one page palette from its primary evidence. Keep artwork and science families intact."""
import json
from pathlib import Path

ASSETS = Path(__file__).resolve().parents[1] / 'assets'
THEMES = json.loads((ASSETS / 'palettes.json').read_text(encoding='utf8'))
PERFORMANCE = {'optimization', 'measurement', 'trace', 'sweep', 'tradeoff',
               'response', 'distribution', 'replicates', 'quantile', 'uncertainty'}


def performance_diagram(kind):
    from optimization import VARIABLES
    return kind in VARIABLES.values() or kind in ('lanes', 'sweep', 'tradeoff')


def choose_palette(page, default='auto'):
    choice = page.get('palette', default)
    if choice != 'auto':
        if choice not in (*THEMES, 'neutral', 'legacy'):
            raise ValueError('palette must be auto, indigo-amber, blue-crimson, neutral or legacy')
        return choice, '沿用指定配色'
    if page.get('evidence'):
        primary = page['evidence'][0]['kind']
        performance = primary in PERFORMANCE
    else:
        # Old pane inputs can still describe a performance page without a story.
        first = next((b for p in page.get('panes', []) for b in p['blocks']
                      if isinstance(b, dict) and ('diagram' in b or b.get('type') == 'chart')), {})
        performance = (page.get('optimization') or page.get('purpose') == 'benchmark'
                       or page.get('layout') == 'benchmark' or first.get('type') == 'chart'
                       or performance_diagram(first.get('diagram', {}).get('kind')))
    if performance:
        return 'indigo-amber', '靛蓝琥珀突出优化动作、实测变化或性能差异'
    return 'blue-crimson', '浅蓝绛红突出架构层次、规格差异或综合判断'


def style_block(block, choice):
    """Called on a private copy before HTML, SVG and editable source export."""
    theme = THEMES.get(choice)
    diagram = block.get('diagram')
    if isinstance(diagram, dict):
        if theme or (choice == 'neutral' and diagram.get('kind') in ('fusion', 'replay')):
            diagram.setdefault('palette', choice)
    if theme and block.get('type') == 'chart':
        data = block['data']
        accent = theme['result'] if data.get('kind') == 'bar' else theme['result-text']
        series = data.get('series', [])
        colors = [theme['baseline'], accent, theme['hint']]
        for curve, color in zip(series, colors):
            curve.setdefault('color', color)


def palette_css(slides):
    css = []
    for name, theme in THEMES.items():
        if any(p.get('palette') == name for p in slides):
            props = ';'.join(f'--{k}:{v}' for k, v in theme.items()
                             if isinstance(v, str) and v.startswith('#'))
            css.append(f'body article[data-palette="{name}"]{{{props}}}')
    if css:
        css.append((ASSETS / 'palettes.css').read_text(encoding='utf8'))
    return '\n'.join(css)
