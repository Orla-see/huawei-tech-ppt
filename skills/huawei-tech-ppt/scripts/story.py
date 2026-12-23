"""Plan a technical argument before materializing any panes. No external dependencies."""
from collections import Counter
from optimization import VARIABLES, variable_of
from palettes import choose_palette, style_block

# Data the writer actually has, not keywords in the headline, drives the recommendation.
KINDS = {
    'optimization': ('mechanism', '同一对象的优化前后', list(VARIABLES.values())),
    'architecture': ('mechanism', '原图或层栈', ['stack']),
    'mapping': ('mechanism', '逻辑与物理布局', ['blocks','memory']),
    'matrix': ('mechanism', '矩阵或滑窗', ['tile','windows']),
    'routing': ('mechanism', '路由关系', ['experts','route']),
    'formula': ('mechanism', '差异公式', []),
    'baseline': ('compare', '基线', []), 'change': ('compare', '改动', []),
    'contrast': ('compare', '同口径差异', []),
    'trace': ('benchmark', '时间轨迹', ['lanes']),
    'sweep': ('benchmark', '参数扫描', ['sweep']),
    'tradeoff': ('benchmark', '双指标权衡', ['tradeoff']),
    'measurement': ('benchmark', '测量与分母', []),
    'boundary': ('brief', '适用边界', []), 'decision': ('brief', '判断与行动', []),
    'risk': ('brief', '反例或风险', []),
}
STATS = {
    'response':('benchmark','响应与波动',['response']),
    'distribution':('benchmark','分布与样本',['raincloud','violin','boxplot','ridge','density']),
    'replicates':('benchmark','条件间均值与重复观测',['grouped']),
    'quantile':('benchmark','累积分布与分位数',['ecdf']),
    'association':('benchmark','相关性与联合分布',['joint','heatmap']),
    'uncertainty':('benchmark','效应及区间',['interval']),
    'composition':('benchmark','分组构成',['stacked']),
    'multivariate':('benchmark','多指标轮廓',['profiles']),
    'field':('benchmark','二维场与方向变化',['heatmap','surface','polar']),
}
KINDS.update(STATS)
LABELS = {'mechanism':'机制与执行路径', 'compare':'方案差异', 'benchmark':'性能与瓶颈', 'brief':'结论与边界'}
SIZES = {'mechanism':2,'benchmark':2,'brief':2,'compare':4,'wide':1,'pair':2}

SIZES['research']=4
PANEL_LAYOUTS = ('linked', 'independent')


def panel_layout(page, count):
    """Honor a semantic override, including on legacy pane-based slides."""
    relation = page.get('relation')
    if relation is None:
        return None
    if relation not in PANEL_LAYOUTS:
        raise ValueError('relation must be linked or independent')
    if count == 1:
        return 'wide'
    if not 2 <= count <= 4:
        raise ValueError('use 2..4 distinct panels, grouping supporting blocks with their main evidence')
    return relation


def infer_sections(heads):
    """Choose sections from the main evidence in each group, never from slide numbers."""
    kinds = set(heads)
    if len(heads) == 1:
        return 'wide', '单组证据整幅展示'
    if len(heads) == 4 and heads[0] == 'response' and kinds <= STATS.keys():
        return 'research', '宽幅趋势图展示变化，下排对照分布、数值或尾部'
    # Retain dedicated two-column and matched baseline/change layouts.
    if len(heads) not in (3, 4) or {'baseline', 'change'} <= kinds:
        return None, None
    measured = kinds & {'measurement', 'trace', 'sweep', 'tradeoff'}
    if heads[0] == 'architecture' and measured:
        return 'independent', '架构定位与性能口径可分别查阅，按专题分区'
    if 'risk' in kinds and measured:
        return 'independent', '实测与风险案例分别标明适用范围，避免混用两组证据'
    if len(kinds) == 1 or heads.count('optimization') > 1:
        return 'independent', '并列专题分别保留条件和判断'
    if heads[0] in ('optimization', 'architecture', 'matrix', 'mapping', 'routing', 'formula'):
        return 'linked', '先展示技术动作，再就近解释差异、量级或生效条件'
    if kinds & {'decision', 'boundary', 'contrast', 'risk'} or kinds <= STATS.keys():
        return 'linked', '对照、判断或适用边界与主证据连续阅读'
    return 'independent', '分项展示各组观测，保留各自的度量口径'


def panel_geometry(mode, heads):
    """Only adjust the shared CSS defaults when the evidence needs different space."""
    if mode == 'independent' and len(heads) == 4 and heads[0] == 'architecture':
        return dict(split=47, top=57)
    if mode == 'independent' and len(heads) == 3 and KINDS[heads[0]][0] == 'mechanism':
        return dict(split=55, top=54)
    if mode in PANEL_LAYOUTS and len(heads) == 4 and 'response' in heads[2:]:
        return dict(split=53, top=54)
    return {}


def classify(page, roles):
    explicit = page.get('focus')
    if explicit:
        if explicit not in LABELS:
            raise ValueError('focus must be one of ' + ', '.join(LABELS))
        return explicit, '按已确认的页面问题分类'
    kinds = set(roles)
    if roles[0] == 'optimization':
        return 'mechanism', '同一输入对齐前后路径，主图标出变化，规格表、测量或反例补充证据'
    if {'baseline','change'} <= kinds or 'contrast' in kinds:
        return 'compare', '有同一对象的基线与改动，优先并排比较'
    if 'decision' in kinds and roles[0] == 'decision':
        return 'brief', '以建议和适用条件为主'
    if kinds.intersection(('trace','sweep','tradeoff')):
        return 'benchmark', '有时序、参数扫描或双指标数据，需要统一读数尺度'
    votes = Counter(KINDS[k][0] for k in roles)
    focus = max(votes, key=votes.get)
    return focus, '主证据为' + KINDS[roles[0]][1] + '，按证据组合选择' + LABELS[focus]

def plan_page(page, number):
    ev = page['evidence']
    if not page.get('question','').strip() or not page.get('claim','').strip() or not ev:
        raise ValueError(f'page {number}: provide question, claim and evidence')
    roles = [e['kind'] for e in ev]
    for e in ev:
        if e['kind'] not in KINDS or not e.get('title'):
            raise ValueError(f'page {number}: unknown evidence kind or missing title')
    category, reason = classify(page, roles)
    mode = page.get('layout','auto')
    # Explicit slots can keep several pieces of evidence in a single panel.
    slots = [e.get('slot', i) for i,e in enumerate(ev, 1)]
    if any(type(s) is not int or s < 1 for s in slots):
        raise ValueError(f'page {number}: invalid slot')
    panel_count = max(slots)
    # Only the first item of a slot drives layout. Supporting exhibits stay with it.
    heads = [roles[slots.index(i)] for i in sorted(set(slots))] if panel_count <= 4 else []
    geometry = {}
    if mode == 'auto':
        relation = panel_layout(page, panel_count)
        if relation:
            mode = relation
            reason = {'linked':'各组共同解释一个判断，按论证顺序使用浅色标题带',
                      'independent':'各专题可单独解读，采用居中小标题和独立分区',
                      'wide':'单组证据整幅展示'}[mode]
        else:
            inferred, why = infer_sections(heads)
            mode = inferred or category
            reason = why or reason
        if mode == 'compare' and (len(ev) < 4 or panel_count == 2):
            mode = 'pair'
            reason += '。采用双栏对照，避免空占下排'
        geometry = panel_geometry(mode, heads)
    else:
        reason += '。沿用明确指定的版式'
    geometry.update({k:page[k] for k in ('split','top') if k in page})
    count = panel_count if mode in PANEL_LAYOUTS else SIZES.get(mode)
    if not count or len(ev) < count or (mode in PANEL_LAYOUTS and not 2 <= count <= 4):
        raise ValueError(f'page {number}: layout {mode} cannot be filled by the available evidence')
    # Start with two main exhibits. Supporting exhibits can be attached to either column.
    groups = [[] for _ in range(count)]
    visuals = []
    order = list(range(len(ev)))
    if (mode not in PANEL_LAYOUTS and category == 'compare'
            and {'baseline','change'} <= set(roles) and not any('slot' in e for e in ev)):
        first = [roles.index('baseline'),roles.index('change')]
        order = first + [i for i in order if i not in first]
    for position, idx in enumerate(order):
        item = ev[idx]
        dest = item.get('slot', position % count + 1)
        if type(dest) is not int or not 1 <= dest <= count:
            raise ValueError(f'page {number}: invalid slot')
        groups[dest-1].append(idx)
        _, role, candidates = KINDS[item['kind']]
        if item['kind'] == 'optimization':
            variable = variable_of(item)
            if variable:
                candidates = [VARIABLES[variable]]
        visuals.append(dict(title=item['title'], role=role, candidates=candidates,
                            source=item.get('source','')))
    if not all(groups):
        raise ValueError(f'page {number}: evidence leaves an empty pane')
    return dict(page=number, question=page['question'], claim=page['claim'],
                category=LABELS[category], layout=mode, reason=reason,
                geometry=geometry,
                visuals=visuals, groups=[[ev[i]['title'] for i in group] for group in groups],
                indices=groups)

def outline(deck):
    pages, warnings, seen = [], [], {}
    for i, page in enumerate(deck['slides'],1):
        if 'evidence' not in page:
            continue
        if any(k in page for k in ('panes','panels','topics')):
            raise ValueError('use evidence before creating panes, do not mix both in a slide')
        plan = plan_page(page,i)
        plan['palette'], plan['palette_reason'] = choose_palette(page, deck.get('palette', 'auto'))
        pages.append(plan)
        for key in ('question','claim','evidence_group'):
            value = page.get(key)
            if value:
                if (key,value) in seen:
                    warnings.append(f'第 {seen[key,value]}、{i} 页存在相同的 {key}，核对是否合页。')
                seen[key,value] = i
        if not page.get('source') and not all(v['source'] for v in plan['visuals']):
            warnings.append(f'第 {i} 页尚未补齐证据出处。')
    if not pages:
        raise ValueError('outline needs slides with question, claim and evidence')
    return dict(pages=pages, warnings=warnings)

def bind_group_styles(deck):
    """Bind styles before both HTML rendering and editable figure export."""
    from copy import deepcopy
    out = deepcopy(deck)
    palettes = {}
    todo = []
    for p in out['slides']:
        p['palette'] = choose_palette(p, deck.get('palette', 'auto'))[0]
        for pane in p.get('panes',[]):
            for block in pane['blocks']:
                if not isinstance(block,dict):
                    continue
                style_block(block, p['palette'])
                if 'science' not in block:
                    continue
                s = block['science']
                palette = palettes.setdefault(s.get('family','components' if s['kind']=='stacked' else 'series'),{})
                for g in s.get('groups',[]):
                    name=g['name']
                    if 'slot' in g:
                        slot=g['slot']
                        if (name in palette and palette[name]!=slot) or (name not in palette and slot in palette.values()):
                            raise ValueError('同一 family 中的组名和色号应一一对应')
                        palette[name]=slot
                    todo.append((palette,g))
    for palette,g in todo:
        if g['name'] not in palette:
            slots = sorted(set(range(1,5))-set(palette.values()))
            if not slots:
                raise ValueError('同一组图最多四个系列，独立实验请分别设置 family')
            palette[g['name']]=slots[0]
        g['slot']=palette[g['name']]
    return out

def materialize(deck, planning):
    slides = deck['slides'][:]
    for plan in planning['pages']:
        n = plan['page']
        s = dict(slides[n-1])
        ev = s.pop('evidence')
        s['layout'] = plan['layout']
        s['palette'] = plan['palette']
        for key, value in plan.get('geometry', {}).items():
            s.setdefault(key, value)
        s['auto_planned'] = slides[n-1].get('layout','auto') == 'auto'
        if ev[0]['kind'] == 'optimization':
            s['optimization'] = True
        s.setdefault('conclusion','')
        s.setdefault('title', s['claim'])
        s.setdefault('source','　｜　'.join(dict.fromkeys(v['source'] for v in plan['visuals'] if v['source'])))
        panes = []
        for group in plan['indices']:
            blocks = []
            for pos, idx in enumerate(group):
                item = ev[idx]
                if pos:
                    blocks.append(dict(sub=item['title']))
                auto = item['kind'] == 'optimization' and 'data' in item
                if auto:
                    variable = variable_of(item)
                    if 'kind' in item['data']:
                        raise ValueError('use variable to select the figure, omit kind in data')
                    spec = dict(item['data'], kind=VARIABLES[variable])
                    spec.setdefault('alt', item['title'])
                    blocks.append(dict(diagram=spec))
                if item.get('blocks'):
                    for block in item['blocks']:
                        if isinstance(block,dict) and 'science' in block:
                            spec = block['science']
                            wide_top = s['layout'] == 'research' and not panes
                            wide_below = (s['auto_planned'] and s['layout'] in PANEL_LAYOUTS
                                          and len(plan['indices']) == 4 and len(panes) >= 2
                                          and spec.get('kind') == 'response')
                            if (wide_top or wide_below) and 'wide' not in spec:
                                block = dict(block, science=dict(spec, wide=True))
                        blocks.append(block)
                elif item.get('summary'):
                    blocks.append(item['summary'])
                elif not auto:
                    raise ValueError(f'page {n}: outline only, add verified blocks or summary to {item["title"]}')
            panes.append(dict(title=ev[group[0]]['title'], blocks=blocks, spread=s.get('spread',True)))
        s['panes'] = panes
        slides[n-1] = s
    return dict(deck, slides=slides, density=deck.get('density','dense'))
