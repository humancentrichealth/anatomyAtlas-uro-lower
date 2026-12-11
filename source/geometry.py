# Copyright (c) 2026 Timothy Charles Holborn
# CC BY-NC-ND 4.0 https://creativecommons.org/licenses/by-nc-nd/4.0/
"""Metric native lower urinary tract profiles and paired transmural channels."""
from math import atan2, cos, exp, pi, sin, sqrt

N = 72
Z = [-41, -39, *range(-38, 84, 2), 83, 84]
SIDES = ('left', 'right')

# Z superior in mm; X patient left; Y anterior. Shapes represent a moderately
# distended adult female teaching anatomy with a gently anterior distal urethra.
# Grid stations give center Y and outer and inner transverse/AP semi-axes.
PROFILE = [(-41,15,4.2,4.3,2.5,2.7),(-35,14,4.4,4.5,2.6,2.7),
           (-28,12,6.0,5.5,2.7,2.7),(-23,10.5,7.0,6.2,2.6,2.6),
           (-17,8.5,7.8,6.8,2.8,2.7),(-11,6.4,6.8,6.8,3.15,2.9),
           (-5,4.5,7.7,7.5,3.0,3.0),(0,3.2,10,9,3.7,3.5),
           (5,1.6,15,13,5.8,5.9),(10,.3,22,19,12.5,11.0),(16,-.4,31.5,25,22.5,17.5),
           (24,-.7,39,30,30.0,22.8),(32,-.1,44,35,37.4,27.0),(42,1.3,46,37,41.0,31),
           (51,3,44,36,39.3,31),(60,5,39,32,34,28),(69,7,30,25,25,21),(75,8.5,20,17,16,13),
           (80,9.5,10,8.8,6.0,5.0),(82,10,5.4,4.3,2.7,2.1),(84,10.6,0,0,0,0)]


def mix(a,b,t):
    return a+(b-a)*t


def blend(a,b,t):
    return tuple(mix(x,y,t) for x,y in zip(a,b))


def section(z):
    for a,b in zip(PROFILE,PROFILE[1:]):
        if a[0]<=z<=b[0]:
            return blend(a[1:],b[1:],(z-a[0])/(b[0]-a[0]))
    raise ValueError(z)


def chart(z,angle,d):
    """Native radial chart, adventitial d=0 toward intravesical d=1."""
    oy,ox,od,ix,ind=section(z)
    rx=mix(ox,ix,d)
    ry=mix(od,ind,d)
    s,c=sin(angle),cos(angle)
    x=rx*c
    y=oy+ry*s
    if z>12 and s<0:
        # Gently flattened smooth trigonal mucosa and a low interureteric ridge.
        ridge=1.05*exp(-((z-16.5)/2.4)**2-(x/21)**4)
        smooth=1.6*exp(-((z-17)/12)**2-(x/27)**4)
        y+=d*(ridge+smooth)*(-s)**3
    if z>30:
        # Low rounded posterolateral body shoulders, fading into the apex.
        y+=.85*exp(-((z-55)/17)**2)*cos(3*angle)*min(ox,16)/16
    qz=z-3.6*d*max(0,(z-68)/16)**2
    return x,y,qz


def socket(side,layer):
    """Window centers are measured from the trigone, one side at a time."""
    if layer=="outer":
        return (30,63 if side=='left' else 45)
    return (16,59 if side=='left' else 49)


def box(side,layer):
    z,j=socket(side,layer)
    k=Z.index(z)
    lo,hi,aa,bb=k-3,k+3,j-4,j+4
    boundary=[(lo,j) for j in range(aa,bb)]+[(i,bb) for i in range(lo,hi)]
    boundary += [(hi,j) for j in range(bb,aa,-1)]+[(i,aa) for i in range(hi,lo,-1)]
    return (lo,hi,aa,bb),boundary


def aperture_phi(side,layer):
    _,loop=box(side,layer)
    z,j=socket(side,layer)
    return [atan2((Z[i]-z)/6,(k-j)/4) for i,k in loop]


def passage_ring(side,depth,outer_scale=1.0):
    z0,j0=socket(side,'outer')
    z1,j1=socket(side,'inner')
    theta=mix(j0,j1,depth)*2*pi/N
    z=mix(z0,z1,depth)
    # Anterior-medial inward course, tapering into the mucosal ostium.
    az=(.084-.009*depth)*outer_scale
    h=(3.8-.7*depth)*outer_scale
    return [chart(z+h*sin(a),theta+az*cos(a),depth) for a in aperture_phi(side,'outer')]


def outside_ring(side):
    z,j=socket(side,'outer')
    theta=j*2*pi/N
    return [chart(z+5.1*sin(a),theta+.13*cos(a),0) for a in aperture_phi(side,'outer')]


def centre(ring):
    return tuple(sum(p[i] for p in ring)/len(ring) for i in range(3))


def distal_rings(side,inside):
    sign=1 if side=='left' else -1
    base=passage_ring(side,0) if inside else outside_ring(side)
    # A shared smooth extension moves away from the outer vesical wall before
    # turning cranially along the distal pelvic ureter.
    rows=[base]
    route=[(0,0,0),(3.5,-3.2,2),(7.4,-6.0,5),(10.2,-8.1,10),(11.2,-9.3,17),
           (11.0,-8.9,24),(10.4,-7.7,31),(9.6,-6.5,37),(8.9,-6.2,43),(8.8,-6.1,47)]
    if side=='right':
        route=[(-x,y,z) for x,y,z in route]
    scale_values=(.97,.89,.81,.78,.76,.73,.74,.75,.76)
    _,j=socket(side,'outer')
    a0=2*pi*j/N
    seed=(-sin(a0),cos(a0),0)
    p=centre(base)
    for i,(xyz,scale) in enumerate(zip(route[1:],scale_values),1):
        q=tuple(a+b for a,b in zip(p,xyz))
        tang=tuple(b-a for a,b in zip(route[i-1],route[min(i+1,len(route)-1)]))
        norm=sqrt(sum(v*v for v in tang))
        normal=tuple(v/norm for v in tang)
        dot=sum(a*b for a,b in zip(seed,normal))
        projected=tuple(a-dot*b for a,b in zip(seed,normal))
        norm=sqrt(sum(v*v for v in projected))
        u=tuple(v/norm for v in projected)
        v=(normal[1]*u[2]-normal[2]*u[1],normal[2]*u[0]-normal[0]*u[2],normal[0]*u[1]-normal[1]*u[0])
        r=[]
        for j,a in enumerate(aperture_phi(side,'outer')):
            old=base[j]
            # A common transported ring frame preserves the right/left winding
            # from each posterior port into both ascending cylindrical ends.
            tr=min(1,i/5)
            wx=(3.4 if inside else 4.7)*scale
            wy=(3.6 if inside else 4.9)*scale
            rel=tuple(b*cos(a)*wx+c*sin(a)*wy for b,c in zip(u,v))
            offset=blend(tuple((u-v)*scale for u,v in zip(old,p)),rel,tr)
            r.append(tuple(u+v for u,v in zip(q,offset)))
        rows.append(r)
    return rows


def quads(first,last):
    return [(first[i],first[(i+1)%len(first)],last[(i+1)%len(last)],last[i]) for i in range(len(first))]


def tube(rings):
    return [p for a,b in zip(rings,rings[1:]) for p in quads(a,b)]


def surface(d):
    layer='outer' if d==0 else 'inner'
    cuts={side:box(side,layer) for side in SIDES}
    skip={(i,j) for (lo,hi,aa,bb),_ in cuts.values() for i in range(lo,hi) for j in range(aa,bb)}
    grid=[[chart(z,2*pi*j/N,d) for j in range(N)] for z in Z]
    out=[]
    for i in range(len(Z)-1):
        for j in range(N):
            if (i,j) not in skip:
                k=(j+1)%N
                out.append((grid[i][j],grid[i][k],grid[i+1][k],grid[i+1][j]))
    for side,(_,boundary) in cuts.items():
        ring=outside_ring(side) if d==0 else passage_ring(side,1)
        out.extend(quads([grid[i][j] for i,j in boundary],ring))
    return out,grid[0]


DEPTHS=[i/16 for i in range(17)]


def physical(obstruction=False):
    outer,external=surface(0)
    inner,internal=surface(1)
    if obstruction:
        # Matched urethral variant with an actual coaptive solid interruption.
        # The distal and proximal lumen end at opposing native inner caps.
        inner=[q for q in inner if not all(-25.001<=p[2]<=-21.999 for p in q)]
        for z,winding in ((-24,1),(-22,-1)):
            rim=[chart(z,2*pi*j/N,1) for j in range(N)][::winding]
            p=centre(rim)
            inner.extend((p,rim[j],rim[(j+1)%N],p) for j in range(N))
    out=outer+[q[::-1] for q in inner]+quads(internal,external)
    for side in SIDES:
        external_ureter=distal_rings(side,False)
        internal_ureter=distal_rings(side,True)
        channel=[passage_ring(side,t) for t in DEPTHS]
        out.extend(tube(external_ureter))
        out.extend(q[::-1] for q in tube(internal_ureter))
        out.extend(tube(channel))
        out.extend(quads(external_ureter[-1],internal_ureter[-1]))
    return out


def annulus(start,end,lower=0,upper=1):
    """Straight native excision of the existing chart, retaining both layer paths."""
    grid=[z for z in Z if start<=z<=end]
    lower_rings=[[chart(z,2*pi*j/N,lower) for j in range(N)] for z in grid]
    upper_rings=[[chart(z,2*pi*j/N,upper) for j in range(N)] for z in grid]
    return tube(lower_rings)+[q[::-1] for q in tube(upper_rings)]+quads(upper_rings[0],lower_rings[0])+quads(lower_rings[-1],upper_rings[-1])


def uvj_excision(side):
    """Crop surrounding detrusor only. The actual intramural lumen wall is identical."""
    inner=[passage_ring(side,t) for t in DEPTHS]
    support=[passage_ring(side,t,1.72) for t in DEPTHS]
    return tube(inner)+[q[::-1] for q in tube(support)]+quads(support[0],inner[0])+quads(inner[-1],support[-1])


def waldeyer_sheath(side):
    """Registered fibromuscular annulus within the juxtavesical/intramural wall."""
    fractions=DEPTHS[1:13]
    a=[passage_ring(side,t,1.20) for t in fractions]
    b=[passage_ring(side,t,1.58) for t in fractions]
    return tube(a)+[q[::-1] for q in tube(b)]+quads(b[0],a[0])+quads(a[-1],b[-1])


def detrusor_patch(start,end,lower,upper):
    """Registered anterior wall sector between native physical detrusor strata."""
    zz=[z for z in Z if start<=z<=end]
    jj=range(12,23)
    a=[[chart(z,2*pi*j/N,lower) for j in jj] for z in zz]
    b=[[chart(z,2*pi*j/N,upper) for j in jj] for z in zz]
    out=[]
    for i in range(len(a)-1):
        for j in range(len(a[i])-1):
            out.extend([(a[i][j],a[i][j+1],a[i+1][j+1],a[i+1][j]),
                        (b[i+1][j],b[i+1][j+1],b[i][j+1],b[i][j])])
        for j in (0,-1):
            q=(a[i][j],a[i+1][j],b[i+1][j],b[i][j])
            out.append(q if j==0 else q[::-1])
    for i in (0,-1):
        for j in range(len(a[i])-1):
            q=(a[i][j+1],a[i][j],b[i][j],b[i][j+1])
            out.append(q if i==0 else q[::-1])
    return out
