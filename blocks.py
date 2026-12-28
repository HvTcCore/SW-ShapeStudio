"""Normalize block rotations and mirror flags in Stormworks XML."""
import re
from functools import lru_cache

from f2_optimize import I, rotate, spans, xyz, attrs

CUBES = {'01_block','01_block_weight'}
# Local reflections that preserve the pipe ports. The corner swaps -X and +Z.
PIPE_SYMMETRY = {
    'straight':4, 'angle':4, 'corner':0, 't':4,
    't_corner':2, 'cross':4, 'cross_corner':1, 'omni':1
}
PIPES = {prefix+kind:axis for prefix in ('trans_','trans_block_')
         for kind,axis in PIPE_SYMMETRY.items()}
ASYMMETRIC = {'12_pyramid_2x4','15_invpyramid_2x4'}
SLOPES = {
    '02_wedge','05_wedge_2','08_wedge_4',
    '03_pyramid','04_invpyramid','06_pyramid_2','07_invpyramid_2',
    '09_pyramid_4','10_invpyramid_4','11_pyramid_2x2','14_invpyramid_2x2',
    '13_pyramid_4x4','16_invpyramid_4x4'
}
DEFAULT = '0,0,1,-1,0,0,0,-1,0'
NORMALS = ((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1))


def rotation(m):
    if len(m)!=9 or any(m[i:i+3] not in NORMALS for i in (0,3,6)):
        return False
    a,b,c,d,e,f,g,h,i = m
    return a*(e*i-f*h)-b*(d*i-f*g)+c*(d*h-e*g)==1


def flip(m,bits):
    return tuple(-v if bits & (1<<(k//3)) else v for k,v in enumerate(m))


def symmetry(name,bits):
    if bits.bit_count()%2==0:
        return I
    if name in PIPES:
        axis = PIPES[name]
        return flip(I,axis) if axis else (0,0,-1,0,1,0,-1,0,0)
    if name in CUBES:
        return flip(I,bits)
    if name=='sign':
        return flip(I,1 if bits==1 else 4)
    if 'wedge' in name:
        return flip(I,1)
    if name.endswith(('2x2','4x4')):
        return (0,0,1,0,1,0,1,0,0)
    return (0,-1,0,-1,0,0,0,0,1)


@lru_cache(maxsize=32)
def surfaces(folder,name):
    text = (folder/(name+'.xml')).read_text(encoding='utf-8-sig').split('</surfaces>',1)[0]
    faces = []
    for tag,pos in re.findall(r'<surface\b([^>]*)>\s*<position\b([^>]*)/>',text):
        face = attrs(tag)
        kind = int(face['shape'])
        # Each cut cell has a single oblique face.
        port = None
        if name in PIPES:
            port = int(face.get('trans_type',0))
            if (kind,port) not in ((3,1),(1,0)):
                raise ValueError(name)
            normal = NORMALS[int(face.get('orientation',0))]
        else:
            normal = NORMALS[int(face['orientation'])] if kind<=5 or 9<=kind<=20 else None
        faces.append((xyz(attrs(pos)),normal,port))
    if not faces or len(faces)!=len(re.findall(r'<surface\b',text)):
        raise ValueError(name)
    if name in PIPES and sum(port for _,_,port in faces)<2:
        raise ValueError(name)
    return tuple(faces)


@lru_cache(maxsize=512)
def face_order(faces,old,new):
    def keys(m):
        return [(rotate(p,m),rotate(n,m) if n else None,port) for p,n,port in faces]
    index = {k:i for i,k in enumerate(keys(old))}
    order = tuple(index[k] for k in keys(new))
    if sorted(order)!=list(range(len(faces))):
        raise ValueError('Ambiguous faces')
    return order


def plan(c,folder,options):
    name = c.get('d','01_block')
    cube = name in CUBES
    if name in PIPES:
        if not options.get('pipes') or not options['unmirror']:
            return 'other',{}
    elif name not in SLOPES and name not in ASYMMETRIC and not cube and name!='sign':
        return 'other',{}
    if (name=='sign' and not options['signs']) or (name=='01_block_weight' and not options['weightBlocks']):
        return 'other',{}
    o = c.find('o')
    bits = int(c.get('t',0))
    m = tuple(map(int,o.get('r',DEFAULT).split(',')))
    if bits not in range(8) or not rotation(m):
        return 'custom',{}
    old = flip(m,bits)
    remaining = bits
    new = old
    if bits and options['unmirror']:
        if name in ASYMMETRIC:
            # Cancel pairs of reflections. An odd count still needs one flag.
            remaining = bits&-bits if bits.bit_count()%2 else 0
        else:
            remaining = 0
            s = symmetry(name,bits)
            new = tuple(v for j in (0,3,6) for v in rotate(s[j:j+3],old))
    if cube and not remaining and options['cubes']:
        new = I
    result = flip(new,remaining)
    if not rotation(result):
        raise ValueError('Invalid rotation')
    edits = {}
    if bits!=remaining:
        edits['t'] = str(remaining) if remaining else None
    if m!=result:
        edits['r'] = ','.join(map(str,result))
    if not edits:
        if name in ASYMMETRIC and bits.bit_count()==1:
            return 'mirror',{}
        return ('mirrored' if bits else 'same'),{}
    if old!=new:
        order = face_order(surfaces(folder,name),old,new)
        sc = o.get('sc','').split(',')
        if len(sc)>1:
            if len(sc)!=len(order)+1 or int(sc[0])!=len(order):
                raise ValueError('Invalid face colors')
            colors = ','.join([sc[0]]+[sc[j+1] for j in order])
            if colors!=o.get('sc'):
                edits['sc'] = colors
        if name=='sign':
            for key in ('gc','gca'):
                if not o.get(key):
                    continue
                pixels = o.get(key).split(',')
                if len(pixels)!=81:
                    raise ValueError('Invalid indicator')
                image = ','.join(pixels[(4+y*s[8])*9+4+x*s[0]] for y in range(-4,5) for x in range(-4,5))
                if image!=o.get(key):
                    edits[key] = image
    return ('partial' if remaining else 'change'),edits


# Edit only the outer c and o tags to preserve nested component data.
_TAGS = re.compile(rb"""(<c\b(?:[^>"']|"[^"]*"|'[^']*')*>)(\s*)(<o\b(?:[^>"']|"[^"]*"|'[^']*')*>)""")
_ATTR = re.compile(rb"""(\s+)([\w:.-]+)\s*=\s*(?:"[^"]*"|'[^']*')""")


def patch(chunk,edits):
    match = _TAGS.match(chunk)
    if not match:
        raise ValueError('Unexpected component layout')
    c,space,o = match.groups()
    for key,value in edits.items():
        tag = c if key=='t' else o
        attr = next((m for m in _ATTR.finditer(tag) if m[2]==key.encode()),None)
        if attr:
            replacement = b'' if value is None else attr[1]+key.encode()+b'="'+value.encode()+b'"'
            tag = tag[:attr.start()]+replacement+tag[attr.end():]
        elif key=='r':
            tag = tag[:2]+b' r="'+value.encode()+b'"'+tag[2:]
        else:
            raise ValueError(key)
        if key=='t':
            c = tag
        else:
            o = tag
    return c+space+o+chunk[match.end():]


def transform(c):
    return c.find('o').get('r'),int(c.get('t',0))


def inspect_blocks(vehicle,targets,changes):
    # The owner index follows Assembly's component order, including non-physical parts.
    current,initial,planned = [],{},{}
    for j in targets:
        for i,c in enumerate(vehicle.bodies[j].findall('components/c')):
            owner = len(current)
            r,t = transform(c)
            current.append((r,t))
            if (j,i) in vehicle.initial:
                initial[owner] = vehicle.initial[j,i]
            edits = changes.get((j,i))
            if edits:
                planned[owner] = edits.get('r',r),int(edits.get('t',t) or 0)
    return dict(transforms=current,initial=initial,planned=planned,defaultMatrix=DEFAULT)


def analyze(vehicle,targets,options):
    states,changes = [],{}
    for j in targets:
        for i,c in enumerate(vehicle.bodies[j].findall('components/c')):
            try:
                state,edits = plan(c,vehicle.defs,options)
            except (ValueError,KeyError,IndexError,OSError):
                state,edits = 'unsupported',{}
            if edits:
                changes[j,i] = edits
            elif (j,i) in vehicle.initial:
                state = 'reduced' if state=='mirror' else 'applied'
            states.append(state)
    return states,changes


def rewrite(vehicle,changes,undo):
    raw = vehicle.raw
    source = vehicle.source
    original = spans(source) if undo else None
    indices = [(j,i) for j,order in enumerate(vehicle.orders) for i in range(len(order))]
    result = bytearray()
    last = 0
    for k,(key,(a,b)) in enumerate(zip(indices,spans(raw),strict=True)):
        if key not in changes:
            continue
        result.extend(raw[last:a])
        if undo:
            x,y = original[k]
            result.extend(source[x:y])
        else:
            result.extend(patch(raw[a:b],changes[key]))
        last = b
    result.extend(raw[last:])
    return bytes(result)
