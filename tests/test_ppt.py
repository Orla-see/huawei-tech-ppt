"""Offline integration checks using only synthetic inputs."""
import json
import importlib.util
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
UP = ROOT / 'tools/huawei-html-ppt'
EXAMPLE = ROOT / 'examples/ppt-mixed.json'
PY = [sys.executable, '-B', '-X', 'utf8']


class Integration(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.out = Path(temp.name)
        self.cli = ROOT / 'skills/huawei-tech-ppt/scripts/ppt.py'

    def invoke(self, *args, error=False):
        r = subprocess.run([*PY, self.cli, *args], cwd=self.out, capture_output=True, encoding='utf8')
        self.assertEqual(r.returncode, int(error), r.stderr + r.stdout)
        return json.loads(r.stdout)

    def test_original_formats(self):
        for kind, expected in [('insight', 'insight-analysis'), ('project', 'technical-project')]:
            request = UP / 'examples' / f'{kind}-request.json'
            self.assertEqual(self.invoke('route', request)['style'], expected)
            result = self.invoke('render', request, self.out/kind)
            self.assertTrue(self.invoke('validate', result['deck'])['ok'])
            self.assertTrue(Path(result['html']).exists())

    def test_mixed_and_replay(self):
        plan = self.invoke('plan', EXAMPLE)
        self.assertTrue(plan['units'])
        self.assertEqual(plan['mixed_layouts'][0]['layout'], 'benchmark')
        result = self.invoke('render', EXAMPLE, self.out/'one')
        out = self.out/'one'
        self.assertEqual(len(list((out/'diagrams').glob('*.svg'))), 2)
        graph = ET.parse(out/'diagrams/01-1-1.drawio')
        self.assertTrue(graph.findall('.//mxCell[@vertex="1"]'))
        self.assertTrue(graph.findall('.//mxCell[@edge="1"]'))
        self.assertTrue(self.invoke('validate', result['deck'])['ok'])
        again = self.invoke('render', result['deck'], self.out/'two')
        self.assertEqual(Path(result['html']).read_bytes(), Path(again['html']).read_bytes())

    def test_image_provenance_and_repeated_topic(self):
        req = json.loads(EXAMPLE.read_text(encoding='utf8'))
        (self.out / 'figure.svg').write_text('<svg xmlns="http://www.w3.org/2000/svg"/>')
        slide = dict(title='BS32 sampling', conclusion='summary', panes=[
            dict(title='A', blocks=[dict(image='figure.svg', alt='measured data')]),
            dict(title='B', blocks=['observations'])])
        req['deck'].update(slides=[slide]*4, density='dense', labels=[])
        path = self.out / 'example.json'
        path.write_text(json.dumps(req), encoding='utf8')
        warnings = self.invoke('validate', path)['warnings']
        self.assertTrue(any('BS32' in w for w in warnings))
        self.assertTrue(any('4/4' in w for w in warnings))
        self.assertTrue(any('01-1-1' in w for w in warnings))
        slide['panes'][0]['blocks'][0].update(origin='report', citation='Example, figure 2')
        path.write_text(json.dumps(req), encoding='utf8')
        result = self.invoke('render', path, self.out/'audit')
        audit = json.loads((self.out/'audit/diagram-audit.json').read_text(encoding='utf8'))
        self.assertEqual(len(audit['images']), 4)
        self.assertEqual(audit['images'][0]['citation'], 'Example, figure 2')
        self.assertIn('class="dense"', Path(result['html']).read_text(encoding='utf8'))

    def test_introductory_example_and_repeated_flow(self):
        req = json.loads(EXAMPLE.read_text(encoding='utf8'))
        svg = '<svg xmlns="http://www.w3.org/2000/svg">' + '<rect/>'*5
        (self.out/'a.svg').write_text(svg + '<line marker-end="url(#a)"/>'*3 + '</svg>')
        (self.out/'b.svg').write_text(svg + '</svg>')
        pic = dict(image='a.svg', alt='教学示例', origin='redraw', citation='Example')
        slide = dict(title='Analysis', layout='mechanism', panes=[
            dict(title='A', blocks=[pic]), dict(title='B', blocks=[dict(math='x=y')])])
        req['deck'].update(slides=[slide]*4, density='dense', labels=[])
        path = self.out/'analysis.json'
        def review():
            path.write_text(json.dumps(req), encoding='utf8')
            return self.invoke('plan', path)['editorial_review']
        result = review()
        self.assertEqual(result['opening_examples'], ['01-1-1'])
        self.assertEqual(len(result['possible_flow_figures']), 4)
        warnings = self.invoke('validate', path)['warnings']
        self.assertTrue(any('重复框图' in w for w in warnings))
        self.assertTrue(any('自动选版' in w for w in warnings))
        pic.update(image='b.svg', height=125, origin='report')
        slide.pop('layout')
        result = review()
        self.assertFalse(result['opening_examples'])
        self.assertFalse(result['possible_flow_figures'])
        self.assertFalse(result['warnings'])

    def test_story_before_layout(self):
        fixture = self.cli.parents[1]/'assets/planning-example.json'
        req = json.loads(fixture.read_text(encoding='utf8'))
        for slide in req['deck']['slides']:
            for item in slide['evidence']:
                item.pop('blocks')
        draft = self.out/'outline.json'
        draft.write_text(json.dumps(req),encoding='utf8')
        plan = self.invoke('outline',draft)
        self.assertEqual([p['layout'] for p in plan['pages']],['mechanism','pair','benchmark'])
        self.assertEqual(plan,self.invoke('plan',draft)['story'])
        self.invoke('validate',draft,error=True)
        output = self.out/'build'
        result = self.invoke('render',fixture,output)
        self.assertTrue(result['validation']['ok'])
        self.assertEqual(json.loads((output/'plan.json').read_text(encoding='utf8'))['story'],plan)
        self.assertEqual(len(list((output/'diagrams').glob('*.drawio'))),6)
        again = self.invoke('render',result['deck'],self.out/'replay')
        self.assertEqual(Path(result['html']).read_bytes(),Path(again['html']).read_bytes())
        s = req['deck']['slides'][1]
        s['evidence'] += [dict(kind='measurement',title='result'),dict(kind='risk',title='constraints')]
        draft.write_text(json.dumps(req),encoding='utf8')
        self.assertEqual(self.invoke('outline',draft)['pages'][1]['layout'],'compare')

    def test_auto_mix_from_grouped_evidence(self):
        # No layout or relation hints. Deliberately use the same topic for every page.
        def page(*kinds):
            return dict(question='Q', claim='Result', source='Synthetic',
                        evidence=[dict(title=f'Item {i}', kind=k, summary=k) for i,k in enumerate(kinds)])
        pages = [page('architecture','measurement','contrast','trace'),
                 page('response','distribution','quantile','quantile'),
                 page('optimization','measurement','risk'),
                 page('optimization','contrast','measurement','boundary'),
                 page('optimization','boundary','response','mapping')]
        path = self.out/'auto.json'
        def save():
            path.write_text(json.dumps(dict(title='test',slides=pages)),encoding='utf8')
        save()
        plan = self.invoke('outline',path)
        expected = ['independent','research','independent','linked','linked']
        self.assertEqual([p['layout'] for p in plan['pages']],expected)
        colors = ['blue-crimson'] + ['indigo-amber'] * 4
        self.assertEqual([p['palette'] for p in plan['pages']],colors)
        self.assertEqual(plan,self.invoke('plan',path)['story'])
        rendered = self.invoke('render',path,self.out/'assembled')
        result = json.loads(Path(rendered['deck']).read_text(encoding='utf8'))['slides']
        self.assertEqual([s['layout'] for s in result],expected)
        self.assertEqual([s['palette'] for s in result],colors)
        self.assertEqual([len(s['panes']) for s in result],[4,4,3,4,4])
        self.assertEqual([(result[i]['split'],result[i]['top']) for i in (0,2,4)],
                         [(47,57),(55,54),(53,54)])
        self.assertTrue(all(not s.get('conclusion') and not s.get('lead') for s in result))
        pages.reverse()
        save()
        self.assertEqual([p['layout'] for p in self.invoke('outline',path)['pages']],expected[::-1])
        self.assertEqual([p['palette'] for p in self.invoke('outline',path)['pages']],colors[::-1])
        pages[0].update(split=62,top=48)
        pages[2]['relation']='linked'
        pages[3]['layout']='compare'
        pages[-1]['evidence'].append(dict(kind='boundary',title='Note',slot=2,summary='test'))
        save()
        revised = self.invoke('outline',path)['pages']
        self.assertEqual(revised[0]['geometry'],dict(split=62,top=48))
        self.assertEqual(revised[2]['layout'],'linked')
        self.assertEqual(revised[3]['layout'],'compare')
        self.assertEqual(revised[-1]['indices'],[[0],[1,4],[2],[3]])
        self.assertEqual(revised[-1]['layout'],'independent')

    def test_wide_response_preserves_explicit_aspect(self):
        sys.path.insert(0,str(self.cli.parent))
        try:
            from story import outline, materialize
            items = [dict(title=k,kind=k,summary=k) for k in ('optimization','boundary','response','mapping')]
            items[2]['blocks'] = [dict(science=dict(kind='response')),dict(science=dict(kind='response',wide=False))]
            deck = dict(slides=[dict(question='Q',claim='C',evidence=items)])
            panes = materialize(deck,outline(deck))['slides'][0]['panes']
            self.assertEqual([b['science']['wide'] for b in panes[2]['blocks']],[True,False])
            self.assertNotIn('wide',items[2]['blocks'][0]['science'])
        finally:
            sys.path.pop(0)

    def test_palette_propagation_and_replay(self):
        chart = dict(type='chart', data=dict(kind='bar',title='Comparison',x=[1,2],
            series=[dict(name='Before', values=[3,4]),dict(name='After', values=[2,3]),
                    dict(name='Reference',values=[2,2],color='#013456')]))
        items = [dict(kind='optimization',title='Layer',data=dict(streams=['x','y','z'],tiles=3)),
                 dict(kind='measurement',title='Timing',blocks=[chart]),
                 dict(kind='risk',title='Check',blocks=[dict(diagram=dict(
                     kind='replay',alt='Replay',writes=['A','B','A']))])]
        page = dict(question='Q',claim='C',source='demo',evidence=items)
        request = dict(title='test',palette='blue-crimson',
                       slides=[page,dict(page,palette='auto'),dict(page,palette='legacy')])
        path = self.out/'palette.json'
        path.write_text(json.dumps(request),encoding='utf8')
        out = self.out/'mixed'
        plan = self.invoke('plan',path)['mixed_layouts']
        self.assertEqual([s['palette'] for s in plan],['blue-crimson','indigo-amber','legacy'])
        result = self.invoke('render',path,out)
        html = Path(result['html']).read_text(encoding='utf8')
        self.assertEqual(json.loads(Path(result['plan']).read_text(encoding='utf8'))['mixed_layouts'],plan)
        figures = out/'diagrams'
        for i,(name,layer,base,accent,bad) in enumerate([
                ('blue-crimson','#AAD3F7','#2D6BA0','#BD0D2A','#B20820'),
                ('indigo-amber','#1C3A6C','#234D82','#EEA310','#C6000B')],1):
            self.assertIn(f'data-palette="{name}"',html)
            for j,fill in [(1,layer),(3,bad)]:
                svg = ET.parse(figures/f'{i:02}-{j}-1.svg')
                self.assertIn(fill,[n.get('fill') for n in svg.iter() if n.tag.endswith('rect')])
                self.assertIn(fill,(figures/f'{i:02}-{j}-1.drawio').read_text(encoding='utf8'))
            bars = ET.parse(figures/f'{i:02}-2-1.svg')
            self.assertEqual({n.get('fill') for n in bars.iter() if n.tag.endswith('rect')},
                             {base,accent,'#013456'})
        def geometry(i):
            return [(n.tag,n.text,n.get('x'),n.get('y'),n.get('width'),n.get('height'),n.get('points'))
                    for n in ET.parse(figures/f'{i:02}-1-1.svg').iter()
                    if n.tag.endswith(('rect','text','polyline'))]
        self.assertEqual(geometry(1),geometry(3))
        self.assertEqual(geometry(2),geometry(3))
        again = self.invoke('render',result['deck'],self.out/'replay')
        self.assertEqual(html,Path(again['html']).read_text(encoding='utf8'))
        request['slides'][0]['palette']='invalid'
        path.write_text(json.dumps(request),encoding='utf8')
        self.invoke('outline',path,error=True)

    def test_neutral_technical_palette_is_local(self):
        items = [dict(kind='optimization',title='Layer',data=dict(streams=['x','y','z'],tiles=3)),
                 dict(kind='optimization',title='Position',data=dict(writes=['A','B','A']))]
        page = dict(question='Q',claim='C',source='demo',evidence=items,relation='independent')
        path = self.out/'colors.json'
        path.write_text(json.dumps(dict(title='test',slides=[dict(page,palette='neutral'),page])),encoding='utf8')
        out = self.out/'view'
        result = self.invoke('render',path,out)
        figures = out/'diagrams'
        for j,color in [(1,'#1e77b4'),(2,'#f8edec')]:
            svg = ET.parse(figures/f'01-{j}-1.svg').getroot()
            self.assertIn(color,[n.get('fill') for n in svg.iter()]+[n.get('stroke') for n in svg.iter()])
            ids = {n.get('id') for n in svg.iter()}
            for node in svg.iter():
                if node.get('marker-end'):
                    self.assertIn(node.get('marker-end')[5:-1],ids)
            graph = json.loads((figures/f'01-{j}-1.json').read_text(encoding='utf8'))
            self.assertEqual(graph['palette'],'neutral')
            self.assertNotIn(color,(figures/f'02-{j}-1.svg').read_text(encoding='utf8'))
        replay = self.invoke('render',result['deck'],self.out/'replay')
        self.assertEqual(Path(result['html']).read_bytes(),Path(replay['html']).read_bytes())

    def test_panel_relationship_and_plain_titles(self):
        evidence = [dict(title=t, kind=k, blocks=[t]) for t,k in zip(
            ('原理','基线','变更','条件'), ('architecture','baseline','change','boundary'))]
        pages = [dict(question='scope', claim='test', source='fixture',
                      evidence=evidence[:n], relation=r)
                 for n in (2,3,4) for r in ('linked','independent')]
        path = self.out/'panels.json'
        path.write_text(json.dumps(dict(title='demo',slides=pages)),encoding='utf8')
        plans = self.invoke('outline',path)['pages']
        self.assertEqual([p['layout'] for p in plans],['linked','independent']*3)
        self.assertEqual(plans[-2]['indices'],[[0],[1],[2],[3]])
        result = self.invoke('render',path,self.out/'run')
        html = Path(result['html']).read_text(encoding='utf8')
        for item in evidence:
            self.assertIn('<h2><span>'+item['title']+'</span></h2>', html)
        self.assertNotIn('lower-alpha',html)
        replay = self.invoke('render',result['deck'],self.out/'replay')
        self.assertEqual(html,Path(replay['html']).read_text(encoding='utf8'))

    def test_panel_slots_and_explicit_layout(self):
        page = dict(question='Q',claim='C',relation='linked',evidence=[
            dict(title=t,slot=k,kind='measurement',summary=t)
            for t,k in [('甲',1),('乙',1),('丙',2),('丁',2)]])
        path = self.out/'slot.json'
        def save():
            path.write_text(json.dumps(dict(title='test',slides=[page])),encoding='utf8')
        save()
        self.assertEqual(self.invoke('outline',path)['pages'][0]['indices'],[[0,1],[2,3]])
        page['layout']='benchmark'
        save()
        self.assertEqual(self.invoke('outline',path)['pages'][0]['layout'],'benchmark')
        del page['layout']
        page['relation']='unknown'
        save()
        self.invoke('outline',path,error=True)
        page['relation']='independent'
        page['evidence']=page['evidence'][:2]
        save()
        self.assertEqual(self.invoke('outline',path)['pages'][0]['layout'],'wide')

    def test_optimization_planning_and_replay(self):
        ref = self.cli.parents[1]/'references/optimization.md'
        deck = json.loads(ref.read_text(encoding='utf8').split('```json')[1].split('```')[0])
        path = self.out/'case.json'
        def save():
            path.write_text(json.dumps(deck), encoding='utf8')
        save()
        page = deck['slides'][0]
        item = page['evidence'][0]
        plan = self.invoke('outline', path)['pages'][0]
        self.assertEqual(plan['visuals'][0]['candidates'], ['balance'])
        self.assertEqual(plan['layout'], 'mechanism')
        result = self.invoke('render', path, self.out/'build')
        html = Path(result['html']).read_bytes()
        self.assertIn(b'<table',html)
        obj = json.loads(Path(result['deck']).read_text(encoding='utf8'))
        self.assertEqual(obj['slides'][0]['panes'][0]['blocks'][0]['diagram']['before'], [8,4,0,0])
        again = self.invoke('render',result['deck'],self.out/'again')
        self.assertEqual(html,Path(again['html']).read_bytes())
        item['variable'] = 'launches'
        save()
        self.invoke('outline', path, error=True)
        del item['data']
        save()
        self.assertEqual(self.invoke('outline',path)['pages'][0]['visuals'][0]['candidates'], ['fusion'])
        self.invoke('validate', path, error=True)
        item['blocks'] = ['仅知调用次数']
        page['layout'] = 'pair'
        save()
        self.assertEqual(self.invoke('outline',path)['pages'][0]['layout'],'pair')
        self.assertTrue(self.invoke('validate',path)['warnings'])

    def test_optimization_inputs_and_fallback(self):
        items = json.loads((self.cli.parents[1]/'assets/figures.json').read_text(encoding='utf8'))
        cases = {i['diagram']['kind']:i['diagram'] for i in items if i['category']=='优化前后'}
        path = self.out/'opt.json'
        def save(spec):
            data = {k:v for k,v in spec.items() if k!='kind'}
            deck = dict(title='test',slides=[dict(question='test',claim='test',source='test',
                        evidence=[dict(kind='optimization',title='auto',data=data)])])
            path.write_text(json.dumps(deck),encoding='utf8')
        for kind, change in [('fusion',dict(tiles=0)),('replay',dict(writes=['A','A','A'])),
                             ('reduction',dict(tile=1)),('prefix',dict(targets=[[1],[1]])),
                             ('dispatch',dict(eligible=[None,None])),('balance',dict(after=[0]*6))]:
            spec = cases[kind]
            save(spec)
            visual = self.invoke('outline',path)['pages'][0]['visuals'][0]
            self.assertEqual(visual['candidates'],[kind])
            save(dict(spec,**change))
            self.invoke('validate',path,error=True)
        for index, (ready, slots, fast) in enumerate([(True,[True,None],True),
                         (False,[True,None],False),(True,[True,False],False)]):
            spec = dict(cases['dispatch'],ready=ready,eligible=slots)
            save(spec)
            out = self.out/f'guard{index}'
            self.invoke('render',path,out)
            text = list(ET.parse(out/'diagrams/01-1-1.svg').getroot().itertext())
            self.assertEqual(text.count(spec['full'][0]), 1 if fast else 2)
            self.assertEqual(spec['fast'][0] in text,fast)
        save(dict(cases['replay'],writes=['X','Y','Y','X']))
        self.invoke('render',path,self.out/'pointer')
        versions=list(ET.parse(self.out/'pointer/diagrams/01-1-1.svg').getroot().itertext())
        self.assertEqual(versions.count('X · 0'),5)
        self.assertIn('X · 2',versions)

    def test_figure_library(self):
        items = json.loads((self.cli.parents[1]/'assets/figures.json').read_text(encoding='utf8'))
        self.assertEqual(len({i['diagram']['kind'] for i in items}),16)
        deck = dict(title='Examples',slides=[dict(title=i['name'],panes=[
            dict(title=i['question'],blocks=[dict(diagram=i['diagram'])])]) for i in items])
        request = self.out/'figures.json'
        request.write_text(json.dumps(deck),encoding='utf8')
        self.invoke('render',request,self.out/'figures')
        for suffix in ('svg','drawio'):
            paths=list((self.out/'figures/diagrams').glob('*.'+suffix))
            self.assertEqual(len(paths),len(items))
            for path in paths:
                ET.parse(path)
        for idx,key,value in [(0,'block',0),(1,'mapping',[0,0,1,2]),(2,'duration',1),
                              (3,'routes',[[1,1],[0,2]]),(4,'points',[[0,0,0],[1,2,3]]),
                              (5,'at',999)]:
            spec = items[idx]['diagram']
            orig = spec[key]
            spec[key] = value
            request.write_text(json.dumps(deck),encoding='utf8')
            self.invoke('validate',request,error=True)
            spec[key] = orig

    @unittest.skipUnless(importlib.util.find_spec('matplotlib') and importlib.util.find_spec('numpy'), 'optional statistics packages')
    def test_statistical_charts_and_sources(self):
        lib=json.loads((self.cli.parents[1]/'assets/science.json').read_text(encoding='utf8'))
        self.assertEqual(lib['style'],'科研论文风格')
        self.assertEqual(lib['palette']['主红'],'#C00000')
        self.assertEqual(len(lib['items']),18)
        keys=sum(lib['sheets'],[])
        self.assertEqual(set(keys),set(lib['items']))
        roles=['response','distribution','replicates','quantile']
        slides=[]
        for i,ks in enumerate(lib['sheets']):
            if not i:
                items=[dict(kind=role,title=k,blocks=[dict(science=lib['items'][k]['spec'])]) for role,k in zip(roles,ks)]
                slides.append(dict(question='What changes?',claim='Summary',evidence=items))
            else:
                for k in ks:
                    slides.append(dict(title=k,panes=[dict(title=k,blocks=[dict(science=lib['items'][k]['spec'])])]))
        req=dict(title='Statistical charts',slides=slides)
        file=self.out/'demo.json'
        file.write_text(json.dumps(req),encoding='utf8')
        plan=self.invoke('outline',file)
        self.assertEqual(plan['pages'][0]['layout'],'research')
        result=self.invoke('render',file,self.out/'result')
        self.assertTrue(result['validation']['ok'])
        folder=self.out/'result/diagrams'
        self.assertEqual(len(list(folder.glob('*.svg'))),18)
        response=(folder/'01-1-1.svg').read_text(encoding='utf8').lower()
        for name in ('蓝灰','主红','天蓝','青绿'):
            self.assertIn(lib['palette'][name].lower(),response)
        for svg in folder.glob('*.svg'):
            ET.parse(svg)
            self.assertIn('kind',json.loads(svg.with_suffix('.json').read_text(encoding='utf8')))

    def test_same_group_same_marker(self):
        sys.path.insert(0,str(self.cli.parent))
        try:
            from story import bind_group_styles
            groups=lambda names: dict(science=dict(kind='density',groups=[dict(name=n) for n in names]))
            deck=dict(slides=[dict(panes=[dict(blocks=[groups('AB'),groups('BA')])])])
            blocks=bind_group_styles(deck)['slides'][0]['panes'][0]['blocks']
            self.assertEqual([g['slot'] for g in blocks[1]['science']['groups']],[2,1])
            blocks[1]['science']['groups'][0]['slot']=1
            with self.assertRaises(ValueError):
                bind_group_styles(dict(slides=[dict(panes=[dict(blocks=blocks)])]))
        finally:
            sys.path.pop(0)

    def test_invalid_mixed_chart(self):
        request = json.loads(EXAMPLE.read_text(encoding='utf8'))
        request['deck']['slides'][0]['panes'][1]['blocks'][0]['data']['series'][0]['values'].pop()
        bad = self.out/'bad.json'
        bad.write_text(json.dumps(request), encoding='utf8')
        self.assertFalse(self.invoke('validate', bad, error=True)['ok'])

    def test_original_graph_on_mixed_page(self):
        request = json.loads(EXAMPLE.read_text(encoding='utf8'))
        slide = request['deck']['slides'][0]
        slide['panes'][1]['blocks'][0] = dict(type='diagram', data=dict(
            title='Example', width=200, height=100,
            elements=[dict(type='text', x=10, y=44, text='Example')]))
        path = self.out/'graph.json'
        path.write_text(json.dumps(request), encoding='utf8')
        self.invoke('render', path, self.out/'out')
        self.assertEqual(len(list((self.out/'out/diagrams').glob('*.drawio'))), 2)
        request['deck']['diagram_contract'] = 1
        path.write_text(json.dumps(request), encoding='utf8')
        self.assertFalse(self.invoke('validate', path, error=True)['ok'])

    def test_installed_core(self):
        folder = self.out/'huawei-tech-ppt'
        subprocess.run([*PY, ROOT/'tools/install_ppt.py', '--dest', folder], check=True)
        self.assertEqual(len(list(folder.rglob('SKILL.md'))), 1)
        self.cli = folder/'scripts/ppt.py'
        self.assertTrue(self.invoke('catalog')['units'])
        self.assertTrue(self.invoke('render', EXAMPLE, self.out/'out')['validation']['ok'])
        self.assertTrue((folder/'core/references/evolution.md').is_file())
