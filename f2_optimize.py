"""Optimize component order in a Stormworks vehicle XML file."""
import argparse
from functools import lru_cache
from itertools import product, permutations
import json
from math import gcd
import os
from pathlib import Path
import random
import re
import xml.etree.ElementTree as ET
import xml.parsers.expat as expat

AX = range(3)
I = (1,0,0,0,1,0,0,0,1)


def default_definitions():
    roots = ('Program Files (x86)/Steam','SteamLibrary','Games/SteamLibrary')
    suffix = Path('steamapps/common/Stormworks/rom/data/definitions')
    if os.name=='posix':
        home = Path.home()
        steam = (Path(os.environ.get('XDG_DATA_HOME',home/'.local/share'))/'Steam',
                 home/'.steam/steam',home/'.steam/root',
                 home/'.var/app/com.valvesoftware.Steam/data/Steam')
        return next((root/suffix for root in steam if (root/suffix/'01_block.xml').is_file()),steam[0]/suffix)
    for drive in 'CDEFGHI':
        for root in roots:
            path = Path(f'{drive}:/')/root/suffix
            if (path/'01_block.xml').is_file():
                return path
    return Path(os.environ.get('ProgramFiles(x86)','Program Files (x86)'))/'Steam'/suffix


def dot(a,b):
    return a[0]*b[0]+a[1]*b[1]+a[2]*b[2]


def rotate(v,r):
    return tuple(dot(v,r[j::3]) for j in AX)


def xyz(attrs):
    return tuple(int(attrs.get(a,0)) for a in 'xyz')


def attrs(s):
    return dict(re.findall(r'(\w+)="([^"]*)"',s))


@lru_cache(None)
def voxels(folder,name):
    if not re.fullmatch(r'[\w .()-]+',name):
        raise ValueError(name)
    data = (folder/(name+'.xml')).read_text(encoding='utf-8-sig')
    section = data.split('<voxels>',1)[-1].split('</voxels>',1)[0]
    result = []
    for m in re.finditer(r'<voxel\b([^>]*?)(?:/>|>(.*?)</voxel>)',section,re.S):
        flags = attrs(m[1])
        if not int(flags.get('flags',0)) & 1:
            continue
        def child(tag):
            match = re.search('<'+tag+r'\b([^>]*)>',m[2] or '')
            return attrs(match[1]) if match else {}
        rot = child('physics_shape_rotation')
        r = tuple(int(rot.get(f'{i}{j}',int(i==j))) for i in AX for j in AX)
        result.append((xyz(child('position')),int(flags.get('physics_shape',0)),r))
    if len(re.findall(r'<voxel\b',data)) != len(list(re.finditer(r'<voxel\b([^>]*?)(?:/>|>(.*?)</voxel>)',section,re.S))):
        raise ValueError('Voxel format: '+name)
    return result


def shape_table(folder):
    # Cell centres are integers. Plane equations use doubled coordinates.
    table = {}
    for path in sorted(folder.glob('[01][0-9]_*.xml')):
        name = path.stem
        if not 2 <= int(name[:2]) <= 16:
            continue
        size = name.split('_')[2:] or ['1']
        dims = list(map(int,size[0].split('x')))
        length = dims[-1]
        width = dims[0] if len(dims)==2 else 1
        n = (0 if 'wedge' in name else -length//width,length,-1)
        for pos,code,r in voxels(folder,name):
            if code:
                offset = (2 if 'inv' in name else 0)*length + sum(n)-2*dot(n,pos)
                if r!=I or table.setdefault(code,(n,offset))!=(n,offset):
                    raise ValueError(name)
    return table


class Grid(dict):
    def __init__(self):
        super().__init__()
        self.support_points = {}
        self.codes = {}
        self.origins = {}
        self.approx = {}
        self.unresolved = {}


def affine_cut(n,k,r):
    # Transform the plane by the inverse transpose, using integer cofactors.
    a,b,c,d,e,f,g,h,i = r
    cof = (e*i-f*h,f*g-d*i,d*h-e*g,c*h-b*i,a*i-c*g,b*g-a*h,b*f-c*e,c*d-a*f,a*e-b*d)
    det = dot(r,cof)
    normal = rotate(n,cof)
    if det and abs(k*det)<sum(map(abs,normal)):
        scale = gcd(*normal,k*det)*(-1 if det<0 else 1)
        return tuple(v//scale for v in normal),k*det//scale,'affine'
    # A collapsed cut or one outside the cell needs a grid-aligned proxy.
    axes = max(permutations(AX),key=lambda p:sum(abs(r[j*3+p[j]]) for j in AX))
    proxy = [0,0,0]
    for j,u in enumerate(axes):
        proxy[u] = -n[j] if r[3*j+u]<0 else n[j]
    return tuple(proxy),k,'proxy'


def geometry(cs,folder,table,approximate=False,fallback=False):
    cells,parts,move = Grid(),[],[]
    for i,c in enumerate(cs):
        name = c.get('d','01_block')
        o = c.find('o')
        vp = o.find('vp')
        p = xyz(vp.attrib) if vp is not None else (0,0,0)
        t = int(c.get('t',0))
        mat = tuple(map(int,o.get('r','0,0,1,-1,0,0,0,-1,0').split(',')))
        r = tuple(-v if t & (1<<(j//3)) else v for j,v in enumerate(mat))
        if name=='microprocessor':
            mc = o.find('microprocessor_definition')
            vs = [(q,0,I) for q in product(range(int(mc.get('width'))),[0],range(int(mc.get('length'))))]
        else:
            try:
                vs = voxels(folder,name)
            except FileNotFoundError as err:
                if fallback:
                    # Keep the XML slot fixed. The marker has no physical cells.
                    cells.unresolved[i] = dict(index=i,name=name,pos=p,matrix=mat,t=t)
                    parts.append([])
                    continue
                raise FileNotFoundError(f'Missing definition: {name}, component {i} at {p}') from err
        points = []
        for v,code,rot in vs:
            q = tuple(a+b for a,b in zip(p,rotate(v,r)))
            if q in cells or min(q)<-256 or max(q)>255:
                raise ValueError(f'Overlapping or out of range voxel {q}, component {i} {name}')
            plane = None
            if code:
                cells.codes[q] = code
                n,k = table[code]
                normal = rotate(rotate(n,rot),r)
                # Transform a point on the plane, then round towards zero.
                x = 1 if code==2 or 10<=code<=25 else 0
                z = (2*n[0]*x-sum(n)-k)//2
                offset = rotate(rotate((2*x-1,-1,2*z-1),rot),r)
                origin = tuple(int((a+1)/2) for a in offset)
                local_k = k
                k = dot(normal,tuple(2*a-1 for a in origin))
                if abs(k)>=sum(map(abs,normal)):
                    if not approximate:
                        raise ValueError(f'Deformed slope {name} at {p}')
                    normal,k,method = affine_cut(rotate(n,rot),local_k,r)
                    length = dot(normal,normal)
                    origin = tuple((1+a*k/length)/2 for a in normal)
                    cells.approx.setdefault(i,dict(index=i,name=name,pos=p,matrix=mat,t=t,methods=[]))
                    if method not in cells.approx[i]['methods']:
                        cells.approx[i]['methods'].append(method)
                elif code==37:
                    # Inverse 2x4 corner uses a different support set in the
                    # plane test than the bounding plane used for rendering.
                    verts = set(vertices(n,k))
                    verts = verts.difference({(-1,-1,-1),(-1,-.5,1),(1,.5,1)})
                    verts.update({(0,0,0),(-1,1,-1),(-1,.5,1)})
                    cells.support_points[q] = tuple(rotate(rotate(v,rot),r) for v in verts)
                cells.origins[q] = tuple(q[j]+origin[j] for j in AX)
                plane = (*normal,k+2*dot(normal,q),sum(map(abs,normal)))
            cells[q] = plane
            points.append(q)
        parts.append(points)
        if points and (name=='sign' or re.match(r'^(0[1-9]|1[0-6])_',name)):
            move.append(i)
    return cells,parts,move



@lru_cache(None)
def vertices(n,k):
    # Unit cube vertices after clipping against the plane.
    values = set()
    for p in product((-1,1),repeat=3):
        diff = k-dot(n,p)
        if diff<0:
            continue
        values.add(p)
        for j in AX:
            if -2*p[j]*n[j] > diff:
                q = list(p)
                q[j] += diff/n[j]
                values.add(tuple(q))
    return frozenset(values)


@lru_cache(None)
def support(n,k,direction):
    return max(dot(direction,p) for p in vertices(n,k))


def fits(cell,p,cut,special=None):
    if cell==cut:
        return True
    margin = cut[3]-2*dot(cut,p)
    if margin>=cut[4]:
        return True
    if not cell or margin<=-cut[4]:
        return False
    if special and p in special:
        return all(dot(cut,v)<=margin for v in special[p])
    return support(cell[:3],cell[3]-2*dot(cell,p),cut[:3])<=margin


def layer(cells,used,points,cuts,slab):
    new = []
    extra = {}
    special = getattr(cells,'support_points',None)
    for p in product(*slab):
        if cuts and any(2*dot(c,p)-c[3]>=c[4] for c in cuts):
            continue
        if p not in cells or p in used:
            return
        cell = cells[p]
        if cell in cuts:
            new.append(p)
            continue
        for c in cuts:
            if not fits(cell,p,c,special):
                return
        if cell and cell not in cuts:
            extra.setdefault(cell,p)
        new.append(p)
    if not new:
        return False  # The cut hides this layer until another axis grows.
    if extra:
        for c in extra:
            for p in points:
                if not fits(cells[p],p,c,special):
                    return
            for p in new:
                if not cells[p] and abs(2*dot(c,p)-c[3])<c[4]:
                    return
    points.extend(new)
    cuts.update(extra)
    return True


class Group(frozenset):
    """Occupied cells plus the original growth box and clipping planes."""


def grow(cells,used,seed):
    points = [seed]
    cuts = {cells[seed]:seed} if cells[seed] else {}
    spans = [range(i,i+1) for i in seed]
    dirs = [0,1,2,3,4,5]
    while dirs:
        keep = []
        expanded = False
        for d in dirs:
            j = d%3
            a,b = spans[j].start,spans[j].stop
            spans[j] = (b if d<3 else a-1,)
            result = layer(cells,used,points,cuts,spans)
            if result is not None:
                keep.append(d)
            if result:
                expanded = True
                if d<3:
                    b+=1
                else:
                    a-=1
            spans[j] = range(a,b)
        if not expanded:
            break
        dirs = keep
    if len(cuts)>1:
        points = (p for p in points if all(2*dot(c,p)-c[3]<c[4] for c in cuts))
    group = Group(points)
    group.box = tuple(s.start for s in spans)+tuple(s.stop-1 for s in spans)
    group.cuts = tuple(cuts)
    group.origins = tuple(cells.origins[p] for p in cuts.values()) if hasattr(cells,"origins") else ()
    group.code = getattr(cells,'codes',{}).get(seed,0)
    return group


class TestedCells:
    """Track the occupancy checks that a cached group depends on."""
    def __init__(self,used):
        self.used = used
        self.open = set()
        self.blocked = set()

    def __contains__(self,p):
        if p in self.used:
            self.blocked.add(p)
            return True
        self.open.add(p)
        return False


def partition(cells,parts,order,cache=None):
    used = set()
    groups = []
    for i in order:
        for p in parts[i]:
            if p not in used:
                if cache is None:
                    group = grow(cells,used,p)
                else:
                    entry = cache.get(p)
                    if entry and entry[1].isdisjoint(used) and entry[2]<=used:
                        group = entry[0]
                    else:
                        trace = TestedCells(used)
                        group = grow(cells,trace,p)
                        cache[p] = group,trace.open,trace.blocked
                        if len(cache)>4096:
                            cache.clear()
                used.update(group)
                groups.append(group)
    if len(used)!=len(cells):
        raise ValueError('Incomplete partition')
    return groups


def mirrors(cells,axis,center2):
    result = {}
    if axis=='none':
        return result
    j = 'xyz'.index(axis)
    for p,c in cells.items():
        q = list(p)
        q[j] = center2-p[j]
        q = tuple(q)
        if c:
            reflected = list(c)
            reflected[j] *= -1
            reflected[3] -= 2*c[j]*center2
            c = tuple(reflected)
        if q in cells and cells[q]==c:
            result[p] = q
    return result


def metrics(groups,mirror):
    index = set(groups)
    matched = 0
    exact = 0
    for g in groups:
        if mirror and frozenset(map(mirror.get,g)) in index:
            matched += len(g)
            exact += 1
    return dict(groups=len(groups),largest=max(map(len,groups),default=0),
                singles=sum(len(g)==1 for g in groups),
                square_sum=sum(len(g)**2 for g in groups),
                exact_groups=exact,exact_cells=matched,pairable=len(mirror))


def refine(cells,parts,move,args,rng,mirror,initial):
    owner = {p:i for i,ps in enumerate(parts) for p in ps}
    movable = set(move)
    fixed = [owner[p] for p in args.anchor if p in owner]
    if len(set(fixed))!=len(args.anchor) or not movable.issuperset(fixed):
        raise ValueError('Missing anchor or fixed equipment at anchor')
    original = list(range(len(parts)))
    cache = {}
    reflected = {}
    def opposite(g):
        if g not in reflected:
            reflected[g] = frozenset(map(mirror.get,g))
        return reflected[g]

    def evaluate(order):
        groups = partition(cells,parts,order,cache)
        index = set(groups)
        unmatched = [g for g in groups if opposite(g) not in index] if mirror else []
        loss = len(groups)+args.unpaired*len(unmatched)+args.single_cost*sum(len(g)==1 for g in groups)
        loss += args.weight*sum(map(len,unmatched))/max(1,len(cells))
        return (loss,len(groups),-sum(len(g)**2 for g in groups)),groups,unmatched

    def promote(order,priority,at=0):
        chosen = dict.fromkeys(fixed)
        prefix = [order[i] for i in move[:at]]
        chosen.update(dict.fromkeys(prefix))
        chosen.update(dict.fromkeys(priority))
        seq = list(chosen)+[order[i] for i in move if order[i] not in chosen]
        result = original.copy()
        for i,k in zip(move,seq,strict=True):
            result[i] = k
        return result

    best_order = promote(original,[])
    best,groups,unmatched = evaluate(best_order)
    minimum = min(len(groups),len(initial))
    progress = getattr(args,'progress',None)
    for t in range(args.trials):
        if progress and progress(t,best_order,groups):
            break
        pool = unmatched if unmatched and t%3==0 else groups
        target = rng.choice(pool)
        p = rng.choice(sorted(target))
        if t%2:
            j = rng.randrange(3)
            q = list(p)
            q[j] += rng.choice((-1,1))
            if tuple(q) in owner:
                p = tuple(q)
        pairs = (p,mirror.get(p))
        if t%4==0:
            pairs = pairs[::-1]
        choose = [owner[q] for q in pairs if q in owner and owner[q] in movable]
        if not choose:
            continue
        if t%5==1:
            choose = choose[:1]
        at = 0
        if t%4:
            for k,i in enumerate(move):
                if any(q in target for q in parts[best_order[i]]):
                    at = max(0,k-rng.choice([0,1,2,4,10,50]))
                    break
        candidate = promote(best_order,choose,at)
        if candidate==best_order:
            continue
        score,new,bad = evaluate(candidate)
        minimum = min(minimum,len(new))
        if score<best or (score==best and rng.random()<0.08):
            best_order,best,groups,unmatched = candidate,score,new,bad
    if not fixed and (len(groups)>len(initial) or best>=evaluate(original)[0]):
        best_order,groups = original,initial
    return best_order,initial,groups,dict(before=metrics(initial,mirror),
        after=metrics(groups,mirror),min_count_tested=minimum)


def optimize(cells,parts,move,args,rng):
    original = list(range(len(parts)))
    mirror = mirrors(cells,args.axis,round(2*args.center))
    initial = partition(cells,parts,original)
    if args.anchor or (args.refine and len(move)>1):
        return refine(cells,parts,move,args,rng,mirror,initial)
    before = metrics(initial,mirror)
    def score(m):
        return (m['groups']+args.weight*(m['pairable']-m['exact_cells'])/max(len(cells),1),
                m['groups'],-m['exact_groups'],-m['square_sum'])
    best = score(before)
    best_order,best_groups,after = original,initial,before
    minimum = len(initial)
    if len(move)>1:
        owner = {p:i for i in move for p in parts[i]}
        mate = {}
        for i in move:
            j = owner.get(mirror.get(parts[i][0]))
            if j is not None and set(map(mirror.get,parts[i]))==set(parts[j]):
                mate[i] = j
        def coord(i):
            v = [min(z)+max(z) for z in zip(*parts[i])]
            if args.axis!='none':
                a = 'xyz'.index(args.axis)
                v[a] = abs(v[a]-round(2*args.center))
            return v
        coords = {i:coord(i) for i in move}
        cache = {}
        def test(sequence):
            nonlocal best,best_order,best_groups,after,minimum
            order = original.copy()
            for k,i in zip(move,sequence,strict=True):
                order[k] = i
            groups = partition(cells,parts,order,cache)
            m = metrics(groups,mirror)
            minimum = min(minimum,len(groups))
            if len(groups)<=len(initial) and score(m)<best:
                best = score(m)
                best_order,best_groups,after = order,groups,m
        sorts = list(product(permutations(AX),product((1,-1),repeat=3)))
        rng.shuffle(sorts)
        progress = getattr(args,'progress',None)
        for t in range(args.trials):
            if progress and progress(t,best_order,best_groups):
                break
            if t<min(len(sorts),max(1,args.trials//4)):
                axes,signs = sorts[t]
                test(sorted(move,key=lambda i:tuple(coords[i][j]*s for j,s in zip(axes,signs))))
                continue
            # Move nearby seeds and their mirror partners together.
            seq = [best_order[k] for k in move]
            g = rng.choice(best_groups)
            if t>=400 and t%3 and mirror:
                existing = set(best_groups)
                for _ in range(40):
                    if frozenset(map(mirror.get,g)) not in existing:
                        break
                    g = rng.choice(best_groups)
            pivot = coords.get(owner.get(min(g)),coords[rng.choice(move)])
            radius = rng.choice([3,5,10,16,24,40])
            if t>=400 and t%4==1:
                selected = sorted({owner[p] for p in g if p in owner})
                if not selected:
                    continue
                rng.shuffle(selected)
                selected = selected[:rng.choice([1,2,5,20])]
            elif t%5==0:
                selected = rng.sample(move,min(len(move),rng.choice([1,4,12,48])))
            else:
                selected = [i for i in seq if sum(abs(x-y) for x,y in zip(coords[i],pivot))<=radius]
                if not selected:
                    selected = [rng.choice(move)]
                if t%3:
                    rng.shuffle(selected)
                else:
                    selected.reverse()
            front = {}
            for i in selected:
                front[i] = front[mate.get(i,i)] = None
            rest = [i for i in seq if i not in front]
            test(rest+list(front) if t%7==0 else list(front)+rest)
    return best_order,initial,best_groups,dict(before=before,after=after,min_count_tested=minimum)


# Stormworks accepts numeric attribute names. Keep byte offsets intact for spans().
_NUMERIC_TAG = re.compile(rb'<(?:initial_local_transform|local_transform|value)(?=\s)[^<>]*>')
_ATTR = re.compile(rb"""'[^']*'|"[^"]*"|(?<=\s)(\d)(?=\d*\s*=)""")


def parser_xml(raw):
    def rename(match):
        if not match[1]:
            return match[0]
        return bytes([ord('A')+int(match[1])])

    return _NUMERIC_TAG.sub(lambda tag:_ATTR.sub(rename,tag[0]),raw)


def vehicle_bodies(raw):
    return ET.fromstring(parser_xml(raw)).findall('bodies/body')


def spans(raw):
    parser = expat.ParserCreate()
    path = []
    result = []
    target = ['vehicle','bodies','body','components','c']
    def start(name,attrs):
        path.append(name)
        if path==target:
            result.append([parser.CurrentByteIndex])
    def end(name):
        if path==target:
            i = parser.CurrentByteIndex
            if raw[i:i+3]!=b'</c':
                raise ValueError('Expected closing component tag')
            result[-1].append(raw.index(b'>',i)+1)
        path.pop()
    parser.StartElementHandler = start
    parser.EndElementHandler = end
    parser.Parse(parser_xml(raw),True)
    return result


def reorder(raw,orders):
    offsets = spans(raw)
    chunks = [raw[a:b] for a,b in offsets]
    indices = []
    for order in orders:
        if sorted(order)!=list(range(len(order))):
            raise ValueError('Not a permutation')
        base = len(indices)
        indices.extend(base+i for i in order)
    buf = bytearray()
    last = 0
    for (a,b),i in zip(offsets,indices,strict=True):
        buf.extend(raw[last:a])
        buf.extend(chunks[i])
        last = b
    buf.extend(raw[last:])
    if len(buf)!=len(raw) or [bytes(buf[a:b]) for a,b in spans(buf)]!=[chunks[i] for i in indices]:
        raise ValueError('Component verification failed')
    return bytes(buf)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('vehicle',type=Path)
    parser.add_argument('-o','--output',type=Path)
    parser.add_argument('--definitions',type=Path)
    parser.add_argument('--axis',choices=['x','y','z','none'],default='x')
    parser.add_argument('--center',type=float,default=0)
    parser.add_argument('--weight',type=float,default=100,help='cost for 100%% unmatched volume')
    parser.add_argument('--seed',type=int,default=42)
    parser.add_argument('--trials',type=int,default=150)
    parser.add_argument('--report',type=Path)
    parser.add_argument('--refine',action='store_true')
    parser.add_argument('--anchor',action='append',type=lambda x:tuple(map(int,x.split(','))),default=[])
    parser.add_argument('--unpaired',type=float,default=0.65)
    parser.add_argument('--single-cost',type=float,default=0.25)
    args = parser.parse_args()
    if args.definitions is None:
        args.definitions = default_definitions()
    if min(args.single_cost,args.unpaired)<0 or not (2*args.center).is_integer() or args.trials<0 or args.weight<0:
        parser.error('Use a half-integer or integer centre and non-negative weight/trials')
    out = args.output or args.vehicle.with_stem(args.vehicle.stem+' - F2 '+args.axis.upper())
    if out.exists() or (args.report and (args.report.exists() or args.report.resolve()==out.resolve())):
        parser.error('Choose unused output paths')
    raw = args.vehicle.read_bytes()
    table = shape_table(args.definitions)
    rng = random.Random(args.seed)
    orders,results = [],[]
    bodies = vehicle_bodies(raw)
    if not bodies:
        parser.error('No bodies')
    main_body = max(bodies,key=lambda b:len(b.findall('components/c')))
    anchors = args.anchor
    for b in bodies:
        args.anchor = anchors if b is main_body else []
        cs = b.findall('components/c')
        cells,parts,move = geometry(cs,args.definitions,table)
        order,initial,groups,stats = optimize(cells,parts,move,args,rng)
        orders.append(order)
        stats.update(body=b.get('unique_id'),cells=len(cells),changed_slots=sum(i!=j for i,j in enumerate(order)))
        print(stats,flush=True)
        results.append((cells,groups,stats))
    args.anchor = anchors
    data = reorder(raw,orders)
    for b,(cells,groups,stats) in zip(vehicle_bodies(data),results,strict=True):
        model,parts,_ = geometry(b.findall('components/c'),args.definitions,table)
        if model!=cells or partition(model,parts,range(len(parts)))!=groups:
            raise ValueError('Readback mismatch')
    with out.open('xb') as f:
        f.write(data)
    if args.report:
        with args.report.open('x',encoding='utf8') as f:
            json.dump(dict(estimate=True,options=vars(args),bodies=[r[2] for r in results]),f,default=str,indent=2)


if __name__=='__main__':
    main()
