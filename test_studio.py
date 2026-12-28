import unittest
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


class TestVehicleXML(unittest.TestCase):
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
