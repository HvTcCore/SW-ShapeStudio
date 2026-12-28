import unittest
import json
import updates
import project
from tempfile import TemporaryDirectory
from unittest.mock import patch
import studio
import blocks
from pathlib import Path
import f2_optimize as f2
import threading
from collections import Counter
import xml.etree.ElementTree as ET

from studio import Vehicle, find_defs
from f2_optimize import spans


def components(raw):
    return Counter(raw[a:b] for a,b in spans(raw))


class TestReleases(unittest.TestCase):
    def test_metadata(self):
        self.assertEqual(project.build_version(''),project.VERSION)
        for tag in ('ShSt-v3.12.8','v3.12.8'):
            number = project.build_version(tag)
            self.assertEqual(number,'3.12.8')
            info = project.windows_info(number)
            self.assertIn('filevers=(3, 12, 8, 0), prodvers=(3, 12, 8, 0)',info)
            self.assertIn("StringStruct('ProductVersion', '3.12.8')",info)
            self.assertIn("StringStruct('FileVersion', '3.12.8.0')",info)
            self.assertIn(project.AUTHOR,info)

    def test_build_tag(self):
        self.assertEqual(project.build_tag('refs/tags/ShSt-v1.7.1'),'ShSt-v1.7.1')
        self.assertEqual(project.build_tag('refs/tags/v1.7.1'),'v1.7.1')
        for ref in ('','refs/heads/ShSt-v1.7.1','refs/heads/v1.7.1','refs/tags/1.7.1',
                    'refs/tags/v1.7.1-rc1','refs/tags/ShSt-v1.7.1-beta'):
            self.assertEqual(project.build_tag(ref),'')

    @patch('updates.urlopen')
    def test_latest_release(self,fetch):
        def check(tag,current='ShSt-v1.7.1',**extra):
            data = dict(tag_name=tag,**extra)
            fetch.return_value.__enter__.return_value.read.return_value = json.dumps(data).encode()
            return updates.latest(current)
        self.assertIsNone(updates.latest(''))
        fetch.assert_not_called()
        result = check('ShSt-v1.7.7')
        self.assertEqual(result['url'],project.GITHUB_URL+'/releases/tag/ShSt-v1.7.7')
        self.assertEqual(fetch.call_args.args[0].full_url,project.LATEST_URL)
        self.assertTrue(check('v1.7.7')['url'].endswith('/releases/tag/v1.7.7'))
        self.assertEqual(check('ShSt-v1.7.7',current='v1.7.1'),result)
        self.assertEqual(check('v1.7.10',current='v1.7.9')['tag'],'v1.7.10')
        self.assertIsNone(check('v1.7.1'))
        self.assertIsNone(check('ShSt-v1.7.1',current='v1.7.1'))
        self.assertGreater(project.version('ShSt-v1.7.10'),project.version('ShSt-v1.7.9'))
        for tag in ('ShSt-v1.7.1','ShSt-v1.6.10','Other-v9.0.0','ShSt-v2.0.0-rc',None):
            self.assertIsNone(check(tag))
        self.assertIsNone(check('ShSt-v1.7.7',draft=True))
        self.assertIsNone(check('ShSt-v1.7.7',prerelease=True))
        fetch.side_effect = TimeoutError()
        self.assertIsNone(updates.latest('ShSt-v1.7.1'))


class TestVehicleXML(unittest.TestCase):
    def test_static_mesh(self):
        import struct
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder = root/'data'/'definitions'
            folder.mkdir(parents=True)
            (root/'meshes').mkdir()
            header = struct.pack('<4sHHHI',b'mesh',7,1,3,19)
            points = b''.join(struct.pack('<3f16x',*p) for p in
                              [(0,0,0),(.125,0,0),(0,-.25,0)])
            for name,end in [('part',2),('invalid',3),('missing',None)]:
                (folder/(name+'.xml')).write_text(f'<definition mesh_data_name="meshes/{name}.mesh"/>')
                if end is not None:
                    data = header+points+struct.pack('<I3H',3,0,1,end)
                    (root/'meshes'/(name+'.mesh')).write_bytes(data)
            mesh = blocks.component_mesh(folder,'part')
            self.assertEqual(mesh['vertices'],[[0,0,0],[1,0,0],[0,-2,0]])
            self.assertEqual(mesh['indices'],(0,1,2))
            self.assertIsNone(blocks.component_mesh(folder,'invalid'))
            self.assertIsNone(blocks.component_mesh(folder,'missing'))

    def test_numeric_attributes(self):
        prefix = (b'<vehicle><bodies><body><initial_local_transform 00="1" 01="0"/>'
                  b'<local_transform 22 = "1" 33="1"/><components>')
        first = '<c><o custom_name="Тест"><value 00="abc" 31="42" text="x 04=1"/></o></c>'.encode()
        second = b'<c><o><vp x="1"/></o></c>'
        tail = b'</components></body></bodies></vehicle>'
        raw = prefix+first+second+tail
        v = Vehicle(raw)
        self.assertEqual(v.bodies[0].find('.//value').get('text'),'x 04=1')
        self.assertEqual(v.export(),raw)
        v.orders[0].reverse()
        out = v.export()
        self.assertEqual(out,prefix+second+first+tail)
        self.assertEqual(Vehicle(out).export(),out)

    def test_malformed_xml(self):
        with self.assertRaises(ET.ParseError):
            Vehicle(b'<vehicle><value 00="1"></vehicle>')


class TestLanguage(unittest.TestCase):
    def test_preference(self):
        with TemporaryDirectory() as tmp, patch.object(studio,'LANG_FILE',Path(tmp)/'language.txt'), patch.object(studio,'language','ru'):
            self.assertEqual(studio.load_language(),'ru')
            studio.set_language('en')
            self.assertEqual(studio.load_language(),'en')
            with self.assertRaises(ValueError):
                studio.set_language('de')
            self.assertEqual(studio.load_language(),'en')
            studio.set_language('ru')
            self.assertEqual(studio.load_language(),'ru')


@unittest.skipUnless((find_defs()/'01_block.xml').exists(),'Select the Stormworks folder first')
class TestStudio(unittest.TestCase):
    def setUp(self):
        self.raw = (b'<vehicle><bodies><body unique_id="1"><components>'
                    b'<c><o><vp x="1" y="1"/></o></c>'
                    b'<c><o/></c><c><o><vp x="1"/></o></c><c><o><vp x="2"/></o></c>'
                    b'</components></body><body unique_id="2"><components>'
                    b'<c><o><vp y="2"/></o></c></components></body></bodies></vehicle>')
        self.v = Vehicle(self.raw)
        self.opts = dict(body=0,axis='x',center=0,autoCenter=True,anchor=[],action='run',
                         mode='both',trials=60,weight=10,unpaired=.5,single_cost=.25,seed=42)

    def test_stretched_hud(self):
        raw = (b'<vehicle><bodies><body unique_id="94"><components>'
               b'<c d="monitor_hud_1" t="6"><o r="1,0,-5,-1,1,0,1,0,0">'
               b'<vp x="1" y="20" z="70"/></o></c></components></body></bodies></vehicle>')
        v = Vehicle(raw)
        out = []
        flags = dict(unmirror=True,cubes=True,signs=True,weightBlocks=True)
        v.run(dict(self.opts,action='clean',blocks=flags),out.append,threading.Event())
        model = out[0]['model']
        shape, = model['visuals']
        self.assertEqual(shape['center'],(1,20,70))
        self.assertEqual(shape['axes'],[.5,0,-2.5,.5,-.5,0,-.5,0,0])
        self.assertEqual(shape['mesh'],'monitor_hud_1')
        self.assertTrue(model['meshes'][shape['mesh']]['indices'])
        self.assertEqual(v.export(),raw)

    def test_visual_wedge(self):
        raw = (b'<vehicle><bodies><body unique_id="999666"><components>'
               b'<c d="02_wedge" t="4"><o r="0,-1,0,0,0,-17,19,0,0">'
               b'<vp x="15" y="20" z="17"/></o></c></components></body></bodies></vehicle>')
        v = Vehicle(raw)
        scene = studio.Assembly(v,0,True)
        shape, = scene.info['visuals']
        self.assertEqual(shape['center'],[15,20,17])
        self.assertEqual(shape['axes'],[0,-.5,0,0,0,-8.5,-9.5,0,0])
        self.assertEqual(shape['cut'],[0,1,-1,0])
        self.assertEqual(len(scene.info['points']),1)
        self.assertEqual(v.export(),raw)

    def test_visual_shapes(self):
        folder = find_defs()
        table = f2.shape_table(folder)
        for name in blocks.CUBES|blocks.SLOPES|blocks.ASYMMETRIC:
            c = ET.fromstring(f'<c d="{name}"><o r="2,1,0,0,1,0,0,0,3"/></c>')
            shape, = blocks.visual_blocks([c],folder,table,[[(0,0,0)]])
            if name in blocks.CUBES:
                self.assertEqual(shape['cut'],[])
                continue
            n = shape['cut'][:3]
            k = shape['cut'][3]
            self.assertLess(abs(k),sum(map(abs,n)))
            if name=='05_wedge_2':
                self.assertEqual(shape['center'],[0,0,-1.5])
                self.assertEqual(shape['axes'],[1,.5,0,0,.5,0,0,0,3])
                self.assertEqual(shape['cut'],[0,2,-2,0])

    def test_stretched_wedges(self):
        raw = (b'<vehicle><bodies><body unique_id="1916"><components>'
               b'<c d="02_wedge"><o r="-1,0,0,0,-1,0,0,0,5"><vp x="-8" y="6" z="-17"/></o></c>'
               b'<c d="02_wedge" t="1"><o r="-1,0,0,0,-1,0,0,0,5"><vp x="8" y="6" z="-17"/></o></c>'
               b'</components></body></bodies></vehicle>')
        v = Vehicle(raw)
        out = []
        v.run(dict(self.opts,action='view',whole=True),out.append,threading.Event())
        model = out[0]['model']
        self.assertFalse(model['skipped'])
        self.assertEqual(len(model['approx']),2)
        for i,item in enumerate(model['approx']):
            self.assertEqual(item['methods'],['affine'])
            self.assertEqual(item['owner'],i)
            self.assertEqual(item['uid'],'1916')
        self.assertEqual(model['points'][0][3:],[0,-5,-1,0])
        self.assertEqual(v.export(),raw)

    def test_grid_proxy(self):
        for matrix in [(0,)*9,(1,0,0,0,20,0,0,0,20)]:
            normal,k,method = f2.affine_cut((0,2,-1),1,matrix)
            self.assertEqual(method,'proxy')
            self.assertLess(abs(k),sum(map(abs,normal)))

    def test_missing_definition(self):
        unknown = (b'<c d="01_mod_unknown" t="1"><o sc="6" custom_name="Keep this">'
                   b'<vp x="1"/><logic_slots><slot/></logic_slots></o></c>')
        raw = self.raw.replace(b'<c><o/></c>',unknown+b'<c><o/></c>')
        v = Vehicle(raw)
        def run(action,fallback=True,**kw):
            out = []
            v.run(dict(self.opts,action=action,whole=True,fallback=fallback,**kw),out.append,threading.Event())
            return out[0]
        self.assertEqual(len(run('view',False)['model']['skipped']),1)
        result = run('view')
        model = result['model']
        self.assertFalse(model['skipped'])
        marker, = model['unresolved']
        self.assertEqual(marker['pos'],(1,0,0))
        self.assertNotIn(marker['owner'],model['move'])
        self.assertEqual(result['base']['labels'][marker['point']],0)
        self.assertEqual(len(v.model(0)[0]),4)
        self.assertEqual(v.export(),raw)
        run('run')
        self.assertEqual(v.orders[0][1],1)
        flags = dict(unmirror=True,cubes=True,signs=True,weightBlocks=True,pipes=True)
        cleaned = run('clean',blocks=flags)['model']
        self.assertEqual(cleaned['states'][marker['owner']],'unsupported')
        self.assertIn(unknown,v.export())
        run('restore',blocks=flags)
        run('reset')
        self.assertEqual(v.export(),raw)
        self.assertEqual(len(run('view',False)['model']['skipped']),1)

    def test_unknown_only(self):
        raw = (b'<vehicle><bodies><body><components><c d="mod_part"><o/></c>'
               b'</components></body></bodies></vehicle>')
        v = Vehicle(raw)
        out = []
        v.run(dict(self.opts,fallback=True),out.append,threading.Event())
        self.assertEqual(out[0]['jobs'],0)
        self.assertEqual(out[0]['base']['labels'],[0])
        self.assertEqual(out[0]['model']['unresolved'][0]['pos'],(0,0,0))
        self.assertEqual(v.export(),raw)

    def test_block_cleanup(self):
        opts = dict(self.opts,blocks=dict(unmirror=True,cubes=True,signs=True,weightBlocks=True))
        def run(action,whole=False):
            log = []
            self.v.run(dict(opts,action=action,whole=whole),log.append,threading.Event())
            return log[0]['model']
        self.assertEqual(run('view',True)['pending'],5)
        self.assertEqual(self.v.export(),self.raw)
        self.assertEqual(run('clean')['applied'],4)
        self.assertEqual(run('clean',True)['applied'],5)
        self.assertEqual(run('view',True)['pending'],0)
        self.assertEqual(run('restore')['cleaned'],1)
        run('restore',True)
        self.assertEqual(self.v.export(),self.raw)
        self.v.run(self.opts,lambda d:None,threading.Event())
        order = self.v.export()
        run('clean',True)
        run('restore',True)
        self.assertEqual(self.v.export(),order)

    def test_pipe_ports_and_colors(self):
        from itertools import permutations
        folder = find_defs()
        flags = dict(unmirror=True,pipes=True)
        for name in blocks.PIPES:
            text = (find_defs()/(name+'.xml')).read_text(encoding='utf-8-sig')
            faces = ET.fromstring(text[text.index('<surfaces>'):text.index('</surfaces>')+11]).findall('surface')
            def paint(m,colors):
                return {(f2.rotate(f2.xyz(f.find('position').attrib),m),
                         f2.rotate(blocks.NORMALS[int(f.get('orientation',0))],m),
                         f.get('trans_type','0'),f.get('shape')):color
                        for f,color in zip(faces,colors,strict=True)}
            sc = ','.join(map(str,[len(faces),*range(len(faces))]))
            c = ET.fromstring(f'<c d="{name}" t="1"><o sc="{sc}"/></c>')
            self.assertEqual(blocks.plan(c,folder,dict(flags,pipes=False))[0],'other')
            c.find('o').set('r','2,0,0,0,1,0,0,0,1')
            self.assertEqual(blocks.plan(c,folder,flags)[0],'custom')
            for axes in permutations(blocks.NORMALS,3):
                m = sum(axes,())
                if not blocks.rotation(m):
                    continue
                c.find('o').set('r',','.join(map(str,m)))
                for t in range(1,8):
                    c.set('t',str(t))
                    state,edits = blocks.plan(c,folder,flags)
                    self.assertEqual(state,'change')
                    self.assertIsNone(edits['t'])
                    new = tuple(map(int,edits.get('r',c.find('o').get('r')).split(',')))
                    self.assertTrue(blocks.rotation(new))
                    self.assertEqual(paint(blocks.flip(m,t),sc.split(',')[1:]),
                                     paint(new,edits.get('sc',sc).split(',')[1:]))

    def test_pivot_rotation(self):
        from itertools import permutations
        for axes in permutations(blocks.NORMALS,3):
            old = sum(axes,())
            if not (blocks.rotation(old) or blocks.rotation(blocks.flip(old,1))):
                continue
            choices = {blocks.pivot_rotation(old,i) for i in range(4)}
            self.assertEqual(len(choices),4)
            self.assertEqual(blocks.pivot_rotation(old,None),old)
            for new in choices:
                self.assertEqual(blocks.rotation(new),blocks.rotation(old))
                self.assertEqual(new[3:6],old[3:6])

    def test_pivot_mirror_parity(self):
        flags = dict(unmirror=True,pivots=list(blocks.PARENTS))
        r = '0,0,-1,1,0,0,0,-1,0'
        for bits in range(8):
            m = tuple(map(int,r.split(',')))
            old = blocks.flip(m,bits)
            for name in blocks.PIVOTS:
                c = ET.fromstring(f'<c d="{name}" t="{bits}"><o r="{r}"/></c>')
                for turn in (None,1,-1,2):
                    basis = blocks.pivot_rotation(old,turn)
                    _,edits = blocks.plan(c,self.v.defs,flags,basis)
                    t = int(edits.get('t',bits) or 0)
                    new = tuple(map(int,edits.get('r',r).split(',')))
                    self.assertTrue(blocks.rotation(new))
                    self.assertEqual(blocks.flip(new,t),basis)
                    self.assertEqual(t.bit_count(),bits.bit_count()%2)
                    if turn is None and bits.bit_count()<=1:
                        self.assertFalse(edits)

    def test_pivot_safety(self):
        for parent,child in blocks.PARENTS.items():
            raw = (f'<vehicle><bodies><body unique_id="1"><components>'
                   f'<c d="{parent}" t="2"><o r="1,0,0,0,1,0,0,0,1" sc="5,1,2,3,4,5"/></c>'
                   f'</components></body><body unique_id="2"><components>'
                   f'<c d="{child}" t="2"><o r="1,0,0,0,1,0,0,0,1" sc="6,1,2,3,4,5,6">'
                   '<vp y="-1"/></o></c></components></body></bodies></vehicle>').encode()
            v = Vehicle(raw)
            flags = dict(unmirror=True,pivots=[parent],only=1,turn=1)
            def run(action,whole=True):
                out = []
                v.run(dict(self.opts,action=action,whole=whole,blocks=flags),out.append,threading.Event())
                return out[0]['model']
            self.assertEqual(run('clean')['applied'],0)
            v.allow_pivots = True
            self.assertEqual(run('clean',False)['applied'],0)
            flags['turn'] = None
            self.assertEqual(run('clean')['applied'],0)
            self.assertEqual(v.export(),raw)
            flags['turn'] = 1
            self.assertEqual(run('view')['pending'],2)
            self.assertEqual(run('clean')['applied'],2)
            self.assertEqual(len(list(blocks.pivot_pairs(v))),1)
            with self.assertRaises(ValueError):
                run('restore',False)
            v.allow_pivots = False
            run('restore')
            self.assertEqual(v.export(),raw)
            for invalid in (raw.replace(b'y="-1"',b'y="1"'),raw.replace(b'r="1,',b'r="2,',1),
                            raw.replace(b'sc="6,1',b'sc="6')):
                v = Vehicle(invalid)
                v.allow_pivots = True
                self.assertEqual(run('clean')['applied'],0)
                self.assertEqual(v.export(),invalid)


    def test_reflection_pairs(self):
        flags = dict(unmirror=True,cubes=True,signs=True,weightBlocks=True)
        for name in blocks.ASYMMETRIC:
            for bits in range(8):
                c = ET.fromstring(f'<c d="{name}" t="{bits}"><o r="1,0,0,0,1,0,0,0,1"/></c>')
                _,edits = blocks.plan(c,self.v.defs,flags)
                result = ET.fromstring(blocks.patch(ET.tostring(c),edits))
                m = tuple(map(int,result.find('o').get('r').split(',')))
                t = int(result.get('t',0))
                self.assertEqual(t.bit_count(),bits.bit_count()%2)
                self.assertTrue(blocks.rotation(m))
                self.assertEqual(blocks.flip(m,t),blocks.flip(f2.I,bits))
                if bits in (0,1,2,4):
                    self.assertFalse(edits)

    def test_inspector(self):
        flags = dict(unmirror=True,cubes=True,signs=True,weightBlocks=True)
        for bits,remaining in [(1,1),(3,0),(7,1)]:
            c = f'<c d="12_pyramid_2x4" t="{bits}"><o r="1,0,0,0,1,0,0,0,1"/></c>'.encode()
            v = Vehicle(self.raw.replace(b'<c><o><vp y="2"/></o></c>',c))
            def inspect(action,whole=True):
                log = []
                v.run(dict(self.opts,body=1,whole=whole,action=action,blocks=flags),log.append,threading.Event())
                return log[0]['model']
            preview = inspect('view')
            self.assertEqual(preview['transforms'][4][1],bits)
            self.assertIsNone(preview['transforms'][0][0])
            self.assertEqual(preview['defaultMatrix'],blocks.DEFAULT)
            if bits!=1:
                self.assertEqual(preview['planned'][4][1],remaining)
            result = inspect('clean',False)
            self.assertEqual(result['transforms'][0][1],remaining)
            self.assertEqual(result['states'][0],{1:'mirror',3:'applied',7:'reduced'}[bits])
            if bits!=1:
                self.assertEqual(result['initial'][0],preview['transforms'][4])
                self.assertEqual(result['transforms'][0],preview['planned'][4])
            self.assertEqual(inspect('restore')['initial'],{})
            self.assertEqual(v.export(),v.source)

    def test_block_paint(self):
        opts = dict(unmirror=True,cubes=True,signs=True,weightBlocks=True)
        pixels = ','.join(map(str,range(81)))
        c = ET.fromstring(f'<c d="sign" t="1"><o sc="6,a,b,c,d,e,f" gc="{pixels}" gca="{pixels}"/></c>')
        state,edits = blocks.plan(c,self.v.defs,opts)
        self.assertEqual(state,'change')
        self.assertEqual(edits['sc'],'6,a,b,c,d,f,e')
        for key in ('gc','gca'):
            self.assertEqual(list(map(int,edits[key].split(','))),[9*y+8-x for y in range(9) for x in range(9)])
        for k in (0,2,-1):
            c = ET.fromstring(f'<c t="1"><o r="{k},0,0,0,1,0,0,0,1"/></c>')
            self.assertEqual(blocks.plan(c,self.v.defs,opts),('custom',{}))

    def test_roundtrip(self):
        log = []
        self.v.run(self.opts,log.append,threading.Event())
        self.assertEqual(log[0]['center'],1)
        self.assertEqual(len(log[0]['base']['pairs'])-1,3)
        self.assertEqual(len(log[-1]['current']['pairs'])-1,2)
        out = self.v.export()
        self.assertEqual(components(self.raw),components(out))
        self.assertEqual(self.v.orders[1],[0])
        self.assertEqual(len(ET.fromstring(out).findall('bodies/body')),2)
        self.v.run(dict(self.opts,action='reset'),log.append,threading.Event())
        self.assertEqual(self.v.export(),self.raw)

    def test_stop(self):
        stop = threading.Event()
        self.v.run(self.opts,lambda d:stop.set(),stop)
        self.assertEqual(self.v.export(),self.raw)

    def test_assembly(self):
        log = []
        self.v.run(dict(self.opts,whole=True),log.append,threading.Event())
        first = log[0]
        self.assertEqual(first['model']['body'],[0,0,0,0,1])
        self.assertEqual(len(first['base']['pairs'])-1,4)
        self.assertEqual(len(log[-1]['current']['pairs'])-1,3)
        self.assertEqual(self.v.orders[1],[0])
        self.assertEqual(components(self.v.export()),components(self.raw))

    def two_bodies(self):
        blocks = self.raw.split(b'<components>')[1].split(b'</components>')[0]
        return Vehicle(self.raw.replace(b'<c><o><vp y="2"/></o></c>',blocks))

    def test_batch(self):
        v = self.two_bodies()
        opts = dict(self.opts,whole=True)
        log = []
        v.run(opts,log.append,threading.Event())
        self.assertEqual(log[0]['jobs'],2)
        self.assertEqual(log[-1]['step'],120)
        self.assertEqual(len(log[-1]['current']['pairs'])-1,4)
        self.assertEqual(components(v.export()),components(v.raw))
        self.assertEqual({d['uid'] for d in log if 'uid' in d},{'1','2'})
        saved = v.orders[1].copy()
        v.run(dict(self.opts,action='reset'),log.append,threading.Event())
        self.assertEqual(v.orders[0],list(range(4)))
        self.assertEqual(v.orders[1],saved)
        self.assertNotEqual(v.export(),v.raw)
        v.run(dict(opts,action='reset'),log.append,threading.Event())
        self.assertEqual(v.export(),v.raw)

    def test_batch_stop(self):
        v = self.two_bodies()
        stop = threading.Event()
        def receive(update):
            if update.get('step')==60:
                stop.set()
        v.run(dict(self.opts,whole=True),receive,stop)
        self.assertNotEqual(v.orders[0],list(range(4)))
        self.assertEqual(v.orders[1],list(range(4)))
        self.assertEqual(components(v.export()),components(v.raw))

    def test_mirrored_bodies(self):
        v = Vehicle(self.raw.replace(b'<vp y="2"/>',b'<vp x="3"/>'))
        log = []
        v.run(dict(self.opts,whole=True,action='view',center=1.5),log.append,threading.Event())
        self.assertEqual(len(log[0]['model']['points']),5)
        self.assertNotIn(4,log[0]['unmatched'])

    def test_overlap(self):
        v = Vehicle(self.raw.replace(b'x="2"',b'x="1"'))
        with self.assertRaises(ValueError):
            v.model(0)

    def test_anchor(self):
        self.v.run(dict(self.opts,mode='refine',anchor=[[2,0,0]]),lambda x:None,threading.Event())
        self.assertEqual(self.v.orders[0][0],3)


class TestPhysics(unittest.TestCase):
    def test_retry_after_clipped_layer(self):
        # The x=1 layer becomes visible once the box reaches z=1.
        plane = (1,0,-1,0,2)
        grid = {(0,0,0):plane,(0,0,1):None,(1,0,1):plane}
        self.assertEqual(f2.grow(grid,set(),(0,0,0)),frozenset(grid))


if __name__=='__main__':
    unittest.main()
