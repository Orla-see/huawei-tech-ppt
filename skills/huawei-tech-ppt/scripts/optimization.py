"""Comparable technical views. Coordinates are logical unless a scale is shown."""
from functools import partial
from math import isfinite
from palettes import THEMES

# The author tags the physical change after outlining the claim.
VARIABLES = {
    'launches': 'fusion', 'address': 'replay', 'intermediate': 'reduction',
    'acceptance': 'prefix', 'eligibility': 'dispatch', 'ownership': 'balance',
}
SIGNATURES = {
    'launches': {'streams', 'tiles'}, 'address': {'writes'},
    'intermediate': {'size', 'tile', 'samples'}, 'acceptance': {'draft', 'targets'},
    'eligibility': {'eligible', 'full', 'fast', 'ready'}, 'ownership': {'before', 'after'},
}


def variable_of(item):
    """Route by supplied evidence, never guess from the word 'optimization' alone."""
    variable = item.get('variable')
    if variable is not None and variable not in VARIABLES:
        raise ValueError('variable must be one of ' + ', '.join(VARIABLES))
    if 'data' in item:
        data = item['data']
        require(isinstance(data, dict), 'optimization data must be an object')
        matches = [key for key, fields in SIGNATURES.items() if fields <= data.keys()]
        require(len(matches) == 1 and variable in (None, matches[0]),
                'optimization input incomplete, ambiguous or inconsistent with variable')
        variable = matches[0]
    return variable


INK, SLATE, RED = '#20313e', '#526574', '#bb1420'
BLUE, JADE = '#006b9f', '#00796c'
LINE, ICE, MINT, ROSE = '#bccbd6', '#e2eef8', '#d5eee9', '#fae1df'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def rule(f, x1, y1, x2, y2, color=LINE, weight=1, dash=False):
    f.path([(x1, y1), (x2, y2)], color, weight, False, dash)


def mark(f, x, y, color, r=4):
    f.path([(x-r, y), (x, y-r), (x+r, y), (x, y+r), (x-r, y)], color, 2.3, False)


def bracket(f, x1, x2, y, depth, color=SLATE):
    f.path([(x1, y), (x1, y+depth), (x2, y+depth), (x2, y)], color, 1.3, False)


def fusion(Plot, d):
    """Show logical launch membership separately from persistent ownership."""
    labels, cols = d['streams'], d['tiles']
    n = len(labels)
    require(2 <= n <= 4 and len(set(labels)) == n and type(cols) is int and 2 <= cols <= 7,
            'fusion: 2..4 distinct streams and 2..7 tiles per stream')
    row = 44
    gap = row*n+91
    f = Plot(920, gap*2+30)
    neutral = d.get('palette') == 'neutral'
    theme = THEMES.get(d.get('palette'))
    colors = [BLUE, JADE, '#775294', '#97662d']
    fills = [ICE, MINT, '#ede8f5', '#faeedc']
    for after in range(2):
        top = 24+gap*after
        label_color = theme['end' if after else 'start'] if theme else INK
        f.t(94, top, '合并后' if after else '合并前', 23, True, label_color)
        f.t(420, top, '一次启动，按编号交错派发' if after else f'{n} 次启动，各自派发', 21, True, label_color)
        f.t(809, top, '写入位置', 19, False, SLATE)
        width = 450/cols
        for i, label in enumerate(labels):
            y = top+48+row*i
            c = '#1e77b4' if neutral else colors[i]
            fill = '#dae7f3' if neutral else fills[i]
            if theme:
                c, fill = theme['layers'][i], theme['slice']
            f.t(92, y, label, 20, True, '#1d1d1a' if neutral else c, 158)
            rule(f, 178, y, 681, y, LINE, 1, True)
            if not after:
                bg, edge = ('#f2f4f6', '#ababab') if neutral else (fill, c)
                if theme:
                    bg = edge = theme['before']
                f.box(200+i*450/n, y-15, 450/n-8, 30, bg, edge, 1)
                f.t(196+(i+.5)*450/n, y, f'调用 {i+1}', 18, True,
                    theme['before-text'] if theme else INK, 450/n-12)
            for k in range(cols):
                if after:
                    x = 200+k*width
                    bg = theme['after'][i] if theme else fill
                    f.box(x, y-15, width-5, 30, bg, bg if theme else c, 1)
                    f.t(x+width/2-2, y, k*n+i, 18, False, theme['after-text'] if theme else INK)
                f.box(711+k*194/cols, y-13, 194/cols-3, 26, fill, c, 1)
                f.t(711+(k+.5)*194/cols-1, y, k, 16, False, INK)
            f.path([(659, y), (704, y)], c, 1.7)
        if not after:
            rule(f, 18, gap-12, 903, gap-12)
    f.t(460, gap*2+8, f'编号 mod {n} 确定写入对象，编号整除 {n} 得到对象内的块号', 20, True)
    return f


def replay(Plot, d):
    """One captured pointer, alternating buffers, and in-place refresh."""
    writes = d['writes']
    n = len(writes)
    require(3 <= n <= 7 and all(isinstance(v, str) and v for v in writes)
            and len(set(writes)) > 1, 'replay: 3..7 writes, including an address switch')
    f = Plot(914, 366)
    theme = THEMES.get(d.get('palette'))
    neutral = d.get('palette') == 'neutral'
    if neutral:
        normal, read, current, error, tint = '#545453', '#545453', '#1e77b4', '#c00000', '#f8edec'
    else:
        normal, read, current, error, tint = SLATE, BLUE, JADE, RED, ROSE
    step = 702/n
    old = 0
    for row, label in enumerate(['写入地址', '固定指针读到', '原址更新后']):
        y = 89+row*99
        f.t(96, y, label, 21, True, INK, 181)
        rule(f, 200, y, 895, y)
    for i, ptr in enumerate(writes):
        x = 199+step*(i+.5)
        f.t(x, 23, f'回放 {i}' if i else '捕获', 20, True)
        if ptr == writes[0]:
            old = i
        stale = old != i
        for j, (a, version) in enumerate(((ptr, i), (writes[0], old), (writes[0], i))):
            c = (normal, error if stale else read, current)[j]
            y = 89+j*99
            bg, edge, text = tint if c == error else 'white', c, c
            if theme:
                state = ('old', 'bad' if stale else 'old', 'good')[j]
                bg = edge = theme[state]
                text = theme['old-text'] if state == 'old' else 'white'
            f.box(x-38, y-18, 76, 36, bg, edge, 1.3)
            f.t(x, y, f'{a} · {version}', 19, True, text, 70)
        if stale:
            f.t(x, 136, f'仍为 v{old}', 17, True, theme['alarm'] if theme else error, step-4)
        else:
            arrow = theme['good'] if theme else current if neutral else BLUE
            f.path([(x, 108), (x, 167)], arrow, 1.4)
    rule(f, 14, 236, 902, 236, LINE, 1, True)
    f.t(457, 345, '字母表示地址，数字表示写入版本。每次更新同一地址，回放即可读到本轮版本。', 18, False, SLATE, 902)
    return f


def reduction(Plot, d):
    """Aligned score profiles. Each block gets a local winner, including a masked tail."""
    theme = THEMES.get(d.get('palette'), {})
    local, best_mark = theme.get('good', JADE), theme.get('result', RED)
    size, tile, samples = d['size'], d['tile'], d['samples']
    require(all(type(v) is int and v > 0 for v in (size, tile)), 'reduction: positive integer size/tile')
    n = (size+tile-1)//tile
    tail = size-(n-1)*tile
    require(2 <= n <= 16 and len(samples) == n and
            all(1 <= len(a) <= min(24, tail if i == n-1 else tile)
                and all(type(v) in (float, int) and isfinite(v) for v in a)
                for i, a in enumerate(samples)), 'reduction: supply 1..24 representative values per valid block, 2..16 blocks')
    vals = [v for a in samples for v in a]
    lo, hi = min(0, min(vals)), max(vals)
    require(hi > lo and isfinite(hi-lo), 'reduction: use a nonconstant visible range')
    winner = max(range(n), key=lambda k: max(samples[k]))
    left, span = 129, 774
    w = span/n
    f = Plot(924, 487 if tail < tile else 415)
    centers = [left+(i+.5)*w for i in range(n)]
    centers[-1] = left+(n-1)*w+w*tail/(2*tile)
    for phase, base in enumerate((110, 306)):
        active = bool(phase)
        c = local if active else SLATE
        f.t(55, base-88, '融合后' if active else '融合前', 23, True, INK)
        f.t(335, base-88, '块内加偏置，随即选出局部最大值' if active else '先加偏置，再把整行分数写入显存', 21, True, INK, 432)
        f.t(761, base-88, f'{n} 块并行归约' if active else f'{size:,} 列', 20, False, c, 287)
        f.t(55, base-34, '分块计算' if active else '相加结果', 18, False, SLATE)
        for i, a in enumerate(samples):
            x = left+w*i
            extent = w if i < n-1 else w*tail/tile
            if active:
                f.box(x, base-67, extent, 67, '#f1f7fa' if i % 2 == 0 else '#f8fbfd', 'none', 0)
                if i:
                    rule(f, x, base-66, x, base+2, LINE, 1, True)
            dx = extent/len(a)
            for j, score in enumerate(a):
                px = x+(j+.5)*dx
                py = base-3-56*(score-lo)/(hi-lo)
                best = j == a.index(max(a)) and (active or i == winner)
                col = (best_mark if i == winner else local) if best else '#88a8c1'
                rule(f, px, base, px, py, col, min(4, dx*.65))
                if best:
                    mark(f, px, py, col, 4.5 if i == winner else 3)
            if active:
                x0 = centers[i]
                highlight = i == winner
                tone = best_mark if highlight else local
                rule(f, x0, base+1, x0, base+28, tone, 1.4)
                mark(f, x0, base+33, tone, 5 if highlight else 4)
                rule(f, x0, base+39, x0, base+52, tone, 1.2)
        rule(f, left, base, left+span, base, SLATE, 1.2)
        if tail < tile:
            f.box(left+span-w*(1-tail/tile), base-66, w*(1-tail/tile), 66, '#e6eaee', 'none', 0)
    f.t(55, 146, '整行写回', 18, False, SLATE)
    f.t(55, 180, '读回选词', 18, False, SLATE)
    used = span-w*(1-tail/tile)
    f.box(left, 135, used, 21, ICE, '#7e9bb3', 1)
    for j in range(8):
        x = left+used*(j+.5)/8
        f.path([(x, 112), (x, 134)], SLATE, 1.35)
        f.path([(x, 157), (x, 179)], SLATE, 1.35)
    bracket(f, left, left+used, 180, 7)
    rule(f, 9, 200, 907, 200)
    f.t(55, 339, '块内结果', 18, False, SLATE)
    rule(f, centers[0], 358, centers[-1], 358, local, 1.5)
    f.path([(centers[winner], 345), (centers[winner], 381)], best_mark, 2)
    f.t(55, 392, '跨块比较', 18, False, SLATE)
    f.t(347, 392, f'只需比较 {n} 组（分数，索引）', 20, True, INK, 430)
    f.t(729, 392, '返回全局最大值的索引', 20, True, theme.get('result-text', RED), 339)
    if tail < tile:
        # A single leader links the cut edge to the enlarged mask.
        f.path([(left+span, 305), (918, 305), (918, 434), (900, 434)], SLATE, 1.2, False, True)
        f.t(61, 436, '尾块放大', 18, True)
        a = 764*tail/tile
        f.box(132, 424, a, 22, theme.get('slice', MINT), local, 1)
        f.box(132+a, 424, 764-a, 22, '#e8edf1', SLATE, 1)
        for mid, label, tone in [(132+a/2, f'有效 {tail:,} 列', local),
                                 (514+a/2, f'屏蔽 {tile-tail:,} 列', SLATE)]:
            x = min(810, max(220, mid))
            if x != mid:
                f.path([(mid, 446), (mid, 456), (x, 456)], tone, 1, False)
            f.t(x, 470, label, 18, False, tone, 163)
    return f


def prefix(Plot, d):
    """Compare verification outcomes under a common first-mismatch rule."""
    theme = THEMES.get(d.get('palette'), {})
    kept, error = theme.get('good', JADE), theme.get('bad', RED)
    extra = theme.get('key-line', BLUE)
    draft, targets = d['draft'], d['targets']
    n = len(draft)
    require(2 <= n <= 7 and len(targets) == 2 and all(len(t) == n+1 for t in targets),
            'prefix: 2..7 draft tokens and two target sequences with an extra token')
    require(all(type(t) in (int, str) and str(t).strip() for t in draft + sum(targets, [])),
            'prefix: nonempty integer or text IDs')
    cuts = [next((i for i, value in enumerate(draft) if t[i] != value), n) for t in targets]
    require(min(cuts) < n and max(cuts) == n, 'prefix: compare one mismatch with one full match')
    f = Plot(820, 302)
    step = 638/(n+1)
    for i in range(n+1):
        x = 168+step*(i+.5)
        f.t(x, 17, f'位置 {i+1}' if i < n else '额外位', 18, False, SLATE)
        rule(f, x, 38, x, 255, LINE, 1, True)
        if i < n:
            f.t(x, 52, draft[i], 21, True, INK, step-5)
    f.t(74, 52, '候选序列', 20, True)
    for k, cut in enumerate(cuts):
        y = 127+k*104
        f.t(77, y-18, '目标序列', 17, False, SLATE)
        f.t(77, y+18, '全部接受' if cut == n else f'第 {cut+1} 位纠正', 20, True, INK, 150)
        for i, token in enumerate(targets[k]):
            x = 168+step*(i+.5)
            c = kept if i < cut else (extra if i == n else error) if i == cut else SLATE
            f.box(x-step*.41, y-34, step*.82, 32, 'white', 'none', 0)
            f.t(x, y-18, token, 20, i == cut, c if i <= cut else '#81909a', step-4)
            if i < cut:
                rule(f, x, y+18, x+step, y+18, kept, 2.5)
            if i <= cut:
                mark(f, x, y+18, c, 6)
            else:
                rule(f, x-8, y+18, x+8, y+18, SLATE, 1.5)
        rule(f, 16, y-52, 805, y-52)
    for x, s, c in [(150, '沿用候选', kept), (375, '纠正并停止', error), (584, '补一项', extra)]:
        mark(f, x-66, 283, c, 5)
        f.t(x, 283, s, 17, True, c)
    f.t(738, 283, '−  跳过', 17, False, SLATE)
    return f


def dispatch(Plot, d):
    """A host-side guard, including inactive positions and fallback."""
    theme = THEMES.get(d.get('palette'), {})
    valid, error = theme.get('good', JADE), theme.get('bad', RED)
    slots, full, fast = d['eligible'], d['full'], d['fast']
    n = len(slots)
    require(2 <= n <= 12 and all(v is None or type(v) is bool for v in slots)
            and any(v is not None for v in slots), 'dispatch: use bool or null and at least one active slot')
    require(1 <= len(fast) < len(full) <= 6, 'dispatch: 1..6 launches, fewer on fast path')
    require(type(d['ready']) is bool, 'dispatch: ready determines other conditions')
    hit = False not in slots and d['ready']
    f = Plot(924, 384)
    pitch = 732/n
    for i, flag in enumerate(slots):
        x = 172+(i+.5)*pitch
        c = SLATE if flag is None else valid if flag else error
        f.t(x, 19, i+1, 18, False, SLATE)
        f.box(x-24, 43, 48, 33, 'white' if flag is None else theme.get('slice', MINT) if flag else ROSE, c, 1.1)
        f.t(x, 59, '空' if flag is None else '是' if flag else '否', 19, True, c)
        if flag is not None:
            rule(f, x, 77, x, 98, c, 1.5)
        else:
            rule(f, x-23, 74, x+23, 44, LINE)
    f.t(74, 20, '请求槽位', 20, True)
    f.t(74, 59, '满足条件', 20, True)
    active = [i for i, t in enumerate(slots) if t is not None]
    rule(f, 172+(min(active)+.5)*pitch, 98, 172+(max(active)+.5)*pitch, 98, SLATE, 1.5)
    status = '满足' if d['ready'] else '未满足'
    f.t(462, 128, f'{slots.count(True)} / {len(active)} 个活跃请求符合要求，其他条件{status}，'
        + ('走专用路径' if hit else '回退到通用路径'), 21, True, theme.get('result-text', JADE) if hit else error, 894)
    rule(f, 15, 155, 909, 155)
    for k, labels in enumerate((full, fast if hit else full)):
        y = 200+93*k
        c = theme.get('result', JADE) if k and hit else theme.get('baseline', SLATE)
        f.t(78, y, f'{"优化后" if k else "优化前"} · {len(labels)} 次', 20, True, INK, 154)
        f.path([(165, y), (903, y)], c, 1.6)
        for j, label in enumerate(labels):
            x = 165+(j+.5)*729/len(labels)
            mark(f, x, y, c, 7)
            f.t(x, y+30, label, 19, False, INK, 729/len(labels)-6)
    f.t(462, 368, '沿箭头读取启动顺序，间距不表示执行时间', 18, False, SLATE)
    return f


def balance(Plot, d):
    """Bar lengths are counts. Both charts share the same quantitative axis."""
    theme = THEMES.get(d.get('palette'), {})
    a, b = d['before'], d['after']
    n = len(a)
    require(2 <= n <= 10 and len(b) == n and all(type(z) is int and z >= 0 for z in a+b)
            and sum(a) == sum(b) > 0, 'balance: keep 2..10 workers and total work constant')
    top = max(a+b)
    h = 155+n*35
    f = Plot(916, h)
    for k, row in enumerate([a, b]):
        x = 96+k*429
        tone = theme.get('result', JADE) if k else theme.get('baseline', BLUE)
        f.t(x+175, 21, [d['before_label'], d['after_label']][k], 22, True, INK, 374)
        for i in range(5):
            pos = x+82*i
            rule(f, pos, 65, pos, h-68, LINE, .9, True)
            f.t(pos, 48, f'{i*top/4:g}', 16, False, SLATE, 77)
        for j, val in enumerate(row):
            y = 80+j*35
            if not k:
                f.t(41, y, f'单元 {j+1}', 18, False, SLATE, 79)
            if val:
                f.box(x, y-9, 328*val/top, 18, tone if theme else MINT if k else ICE, tone, 1)
            hot = val == max(row) and min(row) != max(row)
            value_color = theme.get('result-text' if k else 'baseline', RED)
            f.t(x+328*val/top+27, y, val, 18, hot, value_color if hot else INK, 49)
        rule(f, x, 64, x, h-68, SLATE)
        f.t(x+160, h-42, f'最大负载 {max(row)} 块', 21, True, INK)
    f.t(458, h-13, f'共 {sum(a)} 个等量任务块，左右共用计数刻度。执行时间还取决于单块耗时和调度开销。', 17, False, SLATE, 904)
    return f


def builders(Plot):
    return {fn.__name__: partial(fn, Plot) for fn in (fusion, replay, reduction, prefix, dispatch, balance)}
