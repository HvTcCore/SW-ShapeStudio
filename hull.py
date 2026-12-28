"""Build convex collision hulls in metres and return grid coordinates."""
from itertools import combinations
from functools import lru_cache
from math import acos, sqrt
from struct import Struct

_float = Struct('<f')


def f(x):
    return _float.unpack(_float.pack(x))[0]


def dotf(a,b):
    return f(f(f(a[0]*b[0])+f(a[1]*b[1]))+f(a[2]*b[2]))


def unit(a):
    size = f(sqrt(dotf(a,a)))
    return tuple(f(x/size) for x in a) if size else (1,0,0)


@lru_cache(maxsize=2048)
def directions(a,b):
    def perp(x,y):
        return unit(tuple(f(f(x[i]*y[j])-f(x[j]*y[i])) for i,j in ((1,2),(2,0),(0,1))))
    line = perp(a,b)
    tangent = perp(line,a)
    return line,tangent,dotf(b,tangent)

STEP = .25
INSET = .042
LONG = frozenset((*range(6,10),*range(12,16),*range(18,26),*range(28,32)))
AXES = ((1,0,0),(0,1,0),(0,0,1))


def dot(a,b):
    return a[0]*b[0]+a[1]*b[1]+a[2]*b[2]


def cross(a,b):
    return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])


def planes(box,cuts,code,origins=()):
    center = tuple((box[j]+box[j+3])*.5 for j in range(3))
    out = []
    for j,axis in enumerate(AXES):
        d = f((box[j+3]-box[j]+1)*STEP*.5-f(INSET))
        out.extend(((tuple(-x for x in axis),d),(axis,d)))
    for j,(a,b,c,k,_) in enumerate(cuts):
        n = unit((a,b,c))
        inset = 0 if code in LONG else f(INSET)
        if origins:
            q = tuple(f((origins[j][i]-.5-center[i])*STEP-f(n[i]*inset)) for i in range(3))
            d = dot(n,q)
        else:
            d = (k*.5-dot((a,b,c),center))*STEP/sqrt(a*a+b*b+c*c)-inset
        out.append((n,d))
    return center,out


def vertices(planes):
    points = []
    for (a,x),(b,y),(c,z) in combinations(planes,3):
        if max(abs(dot(a,b)),abs(dot(b,c)),abs(dot(c,a)))>=.99:
            continue
        line,tangent,den = directions(a,b)
        denom = dotf(line,c)
        if min(abs(den),abs(denom))<=1.1920929e-7:
            continue
        origin = tuple(s*x for s in a)
        u = (y-f(dot(origin,b)))/den
        mid = tuple(origin[i]+u*tangent[i] for i in range(3))
        v = (z-f(dot(mid,c)))/denom
        p = tuple(mid[i]+v*line[i] for i in range(3))
        points.append(p)
    # Removal swaps in the last element, affecting which near-duplicate survives.
    i = 0
    while i<len(points):
        if any(dot(n,points[i])>d+.00001 for n,d in planes):
            points[i] = points[-1]
            points.pop()
        else:
            i += 1
    for i,p in enumerate(points):
        j = i+1
        while j<len(points):
            q = points[j]
            if (p[0]-q[0])**2+(p[1]-q[1])**2+(p[2]-q[2])**2<.00001:
                points[j] = points[-1]
                points.pop()
            else:
                j += 1
    return points


@lru_cache(maxsize=4096)
def surface(box,cuts,code,origins=()):
    center,bounds = planes(box,cuts,code,origins)
    points = vertices(bounds)
    if len(points)<4:
        return None
    faces = []
    for normal,d in bounds:
        indices = [i for i,p in enumerate(points) if abs(dot(normal,p)-d)<.01]
        if len(indices)<3:
            continue
        u = unit(cross(normal,AXES[0] if abs(normal[1])>.9 else AXES[1]))
        v = cross(normal,u)
        first = min(range(len(indices)),key=lambda j:dotf(u,tuple(map(f,points[indices[j]]))))
        indices[0],indices[first] = indices[first],indices[0]
        origin = points[indices[0]]
        def angle(i):
            p = points[i]
            direction = unit(tuple(f(a-b) for a,b in zip(p,origin)))
            # The angle uses the full edge length, even for near-planar faces.
            cosine = f(dotf(u,u)*dotf(u,direction))
            alpha = f(acos(max(-1,min(1,cosine))))
            return alpha if dotf(v,direction)>0 else -alpha
        indices[1:] = sorted(indices[1:],key=angle)
        faces.append((normal,indices))
    coords = [[round(center[j]+p[j]/STEP,6) for j in range(3)] for p in points]
    return coords,faces
