"""Normalize block rotations and mirror flags in Stormworks XML."""
import re
import struct
from math import isfinite
from functools import lru_cache

from f2_optimize import I, rotate, spans, xyz, attrs, voxels, dot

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
PARENTS = {
    'multibody_compact_pivot_robotic_a':'multibody_compact_pivot_b',
    'multibody_compact_pivot_velocity_a':'multibody_compact_pivot_b',
    'multibody_compact_pivot_torque_a':'multibody_compact_pivot_torque_b'
}
PIVOTS = set(PARENTS)|set(PARENTS.values())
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
        kind = int(face.get('shape',0)) if name in PIVOTS else int(face['shape'])
        # Each cut cell has a single oblique face.
        port = None
        if name in PIVOTS:
            port = (kind,int(face.get('trans_type',0)))
            normal = NORMALS[int(face.get('orientation',0))]
        elif name in PIPES:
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


def plan(c,folder,options,pivot=None):
    name = c.get('d','01_block')
    cube = name in CUBES
    if name in PIVOTS:
        if pivot is None or not options['unmirror']:
            return 'locked',{}
    elif name in PIPES:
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
    if pivot is not None:
        if pivot[3:6]!=old[3:6]:
            raise ValueError('Pivot axis changed')
        # Shaft direction alone does not preserve the sign of a pivot command.
        remaining = bits&-bits if bits.bit_count()%2 else 0
        new = pivot
    elif bits and options['unmirror']:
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
        if (name in ASYMMETRIC or name in PIVOTS) and bits.bit_count()==1:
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
    return ('partial' if remaining and remaining!=bits else 'change'),edits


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


@lru_cache(maxsize=64)
def component_mesh(folder,name):
    """Read the static mesh from the selected Stormworks installation."""
    if not re.fullmatch(r'[\w .()-]+',name):
        return None
    try:
        with (folder/(name+'.xml')).open(encoding='utf-8-sig') as source:
            match = re.search(r'\bmesh_data_name="meshes/([\w .()-]+\.mesh)"',source.read(16384))
        if not match:
            return None
        with (folder.parent.parent/'meshes'/match[1]).open('rb') as source:
            magic,version,streams,count,layout = struct.unpack('<4sHHHI',source.read(14))
            if (magic,version,streams,layout)!=(b'mesh',7,1,19) or not count:
                return None
            # Positions are metres. The viewer uses half-cell units.
            vertices = [[round(x*8,6) for x in p] for p in
                        struct.iter_unpack('<3f16x',source.read(count*28))]
            if len(vertices)!=count or not all(isfinite(x) for p in vertices for x in p):
                return None
            size, = struct.unpack('<I',source.read(4))
            if not 0<size<=393216 or size%3:
                return None
            indices = struct.unpack(f'<{size}H',source.read(size*2))
            if max(indices)>=count:
                return None
            return dict(vertices=vertices,indices=indices)
    except (OSError,UnicodeError,struct.error):
        return None



def visual_blocks(cs,folder,table,parts):
    shapes = []
    for i,c in enumerate(cs):
        name = c.get('d','01_block')
        if not parts[i]:
            continue
        r,t = transform(c)
        m = flip(tuple(map(int,(r or DEFAULT).split(','))),t)
        if len(m)!=9 or rotation(m) or rotation(flip(m,1)):
            continue
        vp = c.find('o/vp')
        p = xyz(vp.attrib) if vp is not None else (0,0,0)
        if name not in CUBES and name not in SLOPES and name not in ASYMMETRIC:
            shapes.append(dict(index=i,center=p,axes=[v/2 for v in m],mesh=name))
            continue
        # Clip the entire local box once, before applying the XML transform.
        vs = voxels(folder,name)
        bounds = list(zip(*(p for p,_,_ in vs)))
        size = [max(a)-min(a)+1 for a in bounds]
        mid = [max(a)+min(a) for a in bounds]
        cut = []
        for pos,code,_ in vs:
            if code:
                n,k = table[code]
                cut = [a*b for a,b in zip(n,size)]+[k+2*dot(n,pos)-dot(n,mid)]
                break
        center = [a+b/2 for a,b in zip(p,rotate(mid,m))]
        axes = [v*size[j//3]/2 for j,v in enumerate(m)]
        shapes.append(dict(index=i,center=center,axes=axes,cut=cut))
    return shapes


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


def pivot_pairs(vehicle):
    # The child sits one cell along the parent's local Y axis.
    children,parents = {},{}
    for j,body in enumerate(vehicle.bodies):
        for i,c in enumerate(body.findall('components/c')):
            name = c.get('d')
            if name not in PIVOTS:
                continue
            try:
                o = c.find('o')
                vp = o.find('vp')
                p = xyz(vp.attrib) if vp is not None else (0,0,0)
                m = tuple(map(int,o.get('r',DEFAULT).split(',')))
                t = int(c.get('t',0))
            except (ValueError,AttributeError):
                continue
            if not rotation(m) or t not in range(8):
                continue
            old = flip(m,t)
            if name in PARENTS:
                q = tuple(a+b for a,b in zip(p,old[3:6]))
                parents.setdefault((PARENTS[name],q),[]).append(((j,i),old))
            else:
                children.setdefault((name,p),[]).append(((j,i),old))
    for key,items in parents.items():
        matches = children.get(key,[])
        if len(items)==len(matches)==1:
            (a,m),(b,n) = items[0],matches[0]
            if a[0]!=b[0] and m==n:
                yield a,b,m


def pivot_rotation(old,turn):
    # Automatic cleanup keeps the full basis. Manual steps rotate both radial axes.
    x,y,z = old[:3],old[3:6],old[6:]
    for _ in range((turn or 0)%4):
        x,z = tuple(-v for v in z),x
    return x+y+z


def analyze(vehicle,targets,options,report=None):
    rows = [((j,i),c) for j in targets for i,c in enumerate(vehicle.bodies[j].findall('components/c'))]
    states,changes = [],{}
    excluded = set(options.get('exclude',()))
    selected = options.get('only')
    enabled = set(options.get('pivots',())) if vehicle.allow_pivots and options['unmirror'] else set()
    links,indices = {},{}
    for owner,(key,c) in enumerate(rows):
        name = c.get('d','01_block')
        if key[0] in vehicle.models and key[1] in vehicle.models[key[0]][0].unresolved:
            state,edits = 'unsupported',{}
        elif name in PIVOTS:
            indices[key] = owner
            state,edits = 'locked',{}
        elif name in excluded or selected not in (None,owner,name):
            state,edits = 'other',{}
        else:
            try:
                state,edits = plan(c,vehicle.defs,options)
            except (ValueError,KeyError,IndexError,OSError):
                state,edits = 'unsupported',{}
        if edits:
            changes[key] = edits
        elif key in vehicle.initial:
            state = 'reduced' if state=='mirror' else 'applied'
        states.append(state)
    if indices:
        for a,b,old in pivot_pairs(vehicle):
            if a not in indices or b not in indices:
                continue
            i,k = indices[a],indices[b]
            links[i],links[k] = k,i
            name = rows[i][1].get('d')
            if vehicle.allow_pivots:
                for n in (i,k):
                    if states[n]=='locked':
                        states[n] = 'other'
            if name not in enabled or selected not in (None,i,k,name):
                continue
            turn = options.get('turn') if selected in (i,k) else None
            if turn is None and not any(int(rows[n][1].get('t',0)) for n in (i,k)):
                for n in (i,k):
                    if states[n]!='applied':
                        states[n] = 'same'
                continue
            try:
                new = pivot_rotation(old,turn)
                pair = [plan(rows[n][1],vehicle.defs,options,new) for n in (i,k)]
            except (ValueError,KeyError,IndexError,OSError):
                states[i] = states[k] = 'unsupported'
                continue
            for n,(state,edits) in zip((i,k),pair):
                key = rows[n][0]
                if not edits and key in vehicle.initial:
                    state = 'reduced' if state=='mirror' and vehicle.initial[key][1]==7 else 'applied'
                states[n] = state
                if edits:
                    changes[rows[n][0]] = edits
    if report is not None:
        report.update(links=links,pivotTypes=PARENTS,allowed=vehicle.allow_pivots,
                      supported=sorted(CUBES|SLOPES|ASYMMETRIC|set(PIPES)|{'sign'}))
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
