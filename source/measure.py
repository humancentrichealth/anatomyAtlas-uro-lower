# Copyright (c) 2026 Timothy Charles Holborn
# CC BY-NC-ND 4.0 https://creativecommons.org/licenses/by-nc-nd/4.0/
"""Direct native topology, signed urine paths and exact wall/pick verification."""
import ast
from collections import Counter, defaultdict
from functools import lru_cache
from hashlib import sha256
from itertools import combinations, product
import json
import math
from math import atan2, dist, floor, hypot, sqrt
from pathlib import Path
from struct import unpack_from
import sys

from author import ASSET, PROD, REGIONS, ROOT, RUN, RIGHTS, LICENSE, URI, SIDES, STEM, rig_anchors
from geometry import DEPTHS, centre, chart, distal_rings, passage_ring, section


def fs(path):
    path=Path(path)
    if len(str(path))>=248 and not str(path).startswith("\\\\?\\"):
        return Path("\\\\?\\"+str(path.absolute()))
    return path


def claim(path):
    p=fs(Path(path).absolute())
    return dict(path=str(p),sha256=sha256(p.read_bytes()).hexdigest())


def read(path):
    return json.loads(fs(path).read_bytes())


def save(path,data):
    fs(path).write_text(json.dumps(dict(copyright=RIGHTS,license=LICENSE,licenseUrl=URI,**data),indent=2)+"\n",encoding="utf8")


def sub(a,b): return tuple(x-y for x,y in zip(a,b))
def dot(a,b): return sum(x*y for x,y in zip(a,b))
def cross(a,b): return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])


def function(path,name):
    tree=ast.parse(path.read_text(encoding="utf-8-sig"))
    node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name==name)
    exec(compile(ast.Module(body=[node],type_ignores=[]),str(path),"exec"),globals())
    return globals()[name]


FOOT=PROD/"anatomy-wave77/limb-foot-bones-bilateral-r3"
read_mesh=function(FOOT/"anatomy_check.py","native_mesh")
def native_mesh(path): return read_mesh(fs(path))
mesh=native_mesh
intersections=function(FOOT/"open_study.py","intersections")
contours=function(PROD/"anatomy-wave65/var-adipose-patella-r2/author.py","cut_contours")

SCAN=PROD/"anatomy-wave64/card-four-chamber-heart-r2/plane-study.py"
raw=SCAN.read_text(encoding="utf-8-sig")
node=next(n for n in ast.parse(raw).body if isinstance(n,ast.FunctionDef) and n.name=="surface_pair_screen")
text=ast.get_source_segment(raw,node)
exec(compile("def proper_intersections(points,faces):\n    from collections import defaultdict\n"+
    text[text.index("    size=.005"):text.index("    save(folder/")]+"    return candidate_pairs,results\n",str(SCAN),"exec"))

ref=PROD/"anatomy-wave73/limb-forearm-radius-ulna-r2/qualify.py"
raw=ref.read_text(encoding="utf-8-sig")
exec(compile(raw[raw.index("def signed_grid"):raw.index("NEIGHBORS=")],str(ref),"exec"))
read_grid=signed_grid
def signed_grid(path): return read_grid(fs(path))
ref=PROD/"anatomy-wave74/repro-female-uterus-tubes-ovaries-r2/route_verify.py"
raw=ref.read_text(encoding="utf-8-sig")
exec(compile(raw[raw.index("def screen_index"):raw.index("def routes()")],str(ref),"exec"))
ref=PROD/"anatomy-wave76/card-systemic-venous-portal-r3/route_verify.py"
raw=ref.read_text(encoding="utf-8-sig")
exec(compile(raw[raw.index("def sampled("):raw.index("def radial_walls(")],str(ref),"exec"))
ref=PROD/"anatomy-wave76/card-systemic-venous-portal-r3/cap_replay.py"
raw=ref.read_text(encoding="utf-8-sig")
exec(compile(raw[raw.index("CORNERS="):],str(ref),"exec"))


def axis(z): return (0,section(max(-41,z))[0],z)


def uvj(side): return [centre(passage_ring(side,t)) for t in DEPTHS]


def trails():
    outlet=[axis(z) for z in (39,28,20,12,7,3,0,-5,-12,-17,-22,-25,-31,-38,-40,-44)]
    tracks={}
    for side in SIDES:
        upstream=[centre(loop) for loop in reversed(distal_rings(side,True))]
        px,py,pz=upstream[0]
        opening=uvj(side)
        last=opening[-1]
        into=[(last[0]*.93,last[1]+3,last[2]+.7),(last[0]*.62,last[1]+8,last[2]+3),axis(23)]
        tracks[side]=[(px,py,pz+2.2),*upstream,*opening[1:],*into,*outlet[3:]]
    tracks['outlet']=outlet
    return tracks


def shortcuts():
    left=centre(distal_rings('left',True)[-2])
    right=centre(distal_rings('right',True)[-2])
    return {'between-ureters-outside-bladder':[left,right],
            'transdetrusor-posterior-tissue-shortcut':[(0,-46,34),(0,0,35)],
            'straight-extravesical-left-bypass':[centre(distal_rings('left',True)[-3]),axis(19)],
            'straight-extravesical-right-bypass':[centre(distal_rings('right',True)[-3]),axis(19)]}


def wall_hits(shape,route):
    return [(i,t) for i,(a,b) in enumerate(zip(route,route[1:]))
            for t in crosses(shape,tuple(v*.001 for v in a),tuple(v*.001 for v in b))]


def topology(p,f):
    edges=Counter(tuple(sorted((a,b))) for t in f for a,b in zip(t,t[1:]+t[:1]))
    oriented=Counter((a,b) for t in f for a,b in zip(t,t[1:]+t[:1]))
    volume=sum(dot(p[a],cross(p[b],p[c])) for a,b,c in f)*1e9/6
    return dict(vertices=len(p),triangles=len(f),openEdges=sum(k==1 for k in edges.values()),
                multiIncidenceEdges=sum(k>2 for k in edges.values()),windingDefects=sum(oriented[a,b]!=oriented[b,a] for a,b in edges),
                signedTissueVolumeMm3=volume)


def physical(stage):
    path=RUN/stage/'export/whole-lower-tract.10d'
    p,f=native_mesh(path)
    top=topology(p,f)
    n,collisions=proper_intersections(p,f)
    print(top,n,len(collisions),flush=True)
    bins=Counter(tuple(round(sum(v[i] for t in c['triangleVertices'] for v in t)/.06) for i in range(3)) for c in collisions)
    print(bins.most_common(14),flush=True)
    shape=screen_index((p,f))
    routes={k:dict(guideMm=r,wallHits=wall_hits(shape,r)) for k,r in {**trails(),**shortcuts()}.items()}
    print({k:v['wallHits'] for k,v in routes.items()},flush=True)
    save(RUN/(stage+'-native-readback.json'),dict(source=claim(path),topology=top,testedPairs=n,properCrossings=len(collisions),
         crossingBins10Mm=bins.most_common(),crossingExamples=collisions[:50],routes=routes))


def regional(stage,descriptor=None):
    name=stage.removesuffix('-refined')
    folder=RUN/stage/'export'
    leaf=folder/(name+'.10d')
    field=leaf.with_suffix('.sdfb')
    p=descriptor or folder/'sections'/(name+'.json')
    native=read(p)
    assert native['source_sha256']==claim(leaf)['sha256']
    v,f=native_mesh(leaf)
    loops=contours([tuple(v[i] for i in t) for t in f],native['plane_abcd'])
    groups=replay(field,leaf,native['plane_abcd'])
    output=dict(source=claim(leaf),field=claim(field),descriptor=claim(p),topology=topology(v,f),
        plane=native['plane_abcd'],nativeWall=native['cut_wall_triangles'],rawCaps=native['lumen_triangles'],
        genuine=sum(c['exactContourCentroids'] for c in groups),nativeCapGroups=groups,exactOutlines=loops)
    if 'uvj' in stage:
        output['path']=sampled(screen_index((v,f)),uvj(name.split('-')[0]),signed_grid(field))
    print(stage,output['nativeWall'],output['rawCaps'],output['genuine'],loops['openVertices'],
          [r['areaMm2'] for r in loops['cavities']], output.get('path',{}).get('minSignedMm'),flush=True)
    key=stage+('-selected' if descriptor else '')
    save(RUN/(key+'-section-readback.json'),output)
    return output


def whole(path,control):
    field=path.with_suffix('.sdfb')
    shape=screen_index(native_mesh(path))
    sign=signed_grid(field)
    witness={k:sampled(shape,r,sign) for k,r in trails().items()}
    failures={k:sampled(shape,r,sign) for k,r in shortcuts().items()}
    blocked=sampled(screen_index(native_mesh(control)),trails()['outlet'],signed_grid(control.with_suffix('.sdfb')))
    save(RUN/'whole-native-routes.json',dict(canonicalSource=claim(path),canonicalField=claim(field),
         antegrade=witness,failedExternalShortcuts=failures,obstructionSource=claim(control),blockedOutlet=blocked))
    print({k:(a['minSignedMm'],a['exactWallCrossingCount']) for k,a in {**witness,**failures,'obstruction':blocked}.items()},flush=True)


def indexed_points(points,size=.000012):
    bins=defaultdict(list)
    for p in points:
        bins[tuple(floor(x/size) for x in p)].append(p)
    def nearest(p):
        key=tuple(floor(x/size) for x in p)
        return min((dist(p,q) for delta in product((-1,0,1),repeat=3)
                    for q in bins.get(tuple(a+b for a,b in zip(key,delta)),())),default=math.inf)
    return nearest


def source_registration(primary):
    p,f=native_mesh(primary)
    nearest=indexed_points(p)
    output={}
    for stage in REGIONS:
        local=RUN/stage/'export'/(stage+'.10d')
        v,_=native_mesh(local)
        near_local=indexed_points(v)
        if 'uvj' in stage:
            side=stage.split('-')[0]
            samples=[tuple(x*.001 for x in q) for d in DEPTHS for q in passage_ring(side,d)]
            errors=[max(nearest(q),near_local(q)) for q in samples]
            scope='Every inner lumen vertex is in both native sources. The fixed exterior crop wall is a local detrusor subset.'
        else:
            errors=[nearest(q) for q in v]
            scope='All local wall vertices reproduce the physical whole native wall. Finite crop rims are outside the measured section.'
        assert errors and max(errors)<.000010,(stage,max(errors),sum(not math.isfinite(r) for r in errors))
        output[stage]=dict(source=claim(local),registeredVertexCount=len(errors),maxResidualMm=max(errors)*1000,scope=scope)
    anchors={label:dict(joints=[a,b],positionMm=q,meshResidualMm=nearest(tuple(x*.001 for x in q))*1000)
             for label,a,b,q in rig_anchors()}
    assert all(r['meshResidualMm']<.010 for r in anchors.values())
    save(RUN/'registered-regional-and-rig-anchors.json',dict(canonical=claim(primary),registeredCharts=output,rigSurfaceAnchors=anchors))
    return output


def tissue_witness(primary):
    v,f=native_mesh(primary)
    shape=screen_index((v,f))
    out={}
    names=(('detrusor-layers','detrusor-outer-longitudinal'),('detrusor-layers','detrusor-middle-circular'),
           ('detrusor-layers','detrusor-inner-longitudinal'),('tissue-landmarks','left-waldeyer-sheath'),
           ('tissue-landmarks','right-waldeyer-sheath'),('tissue-landmarks','bladder-neck-internal-sphincter'),
           ('tissue-landmarks','external-striated-sphincter'))
    for folder,name in names:
        path=RUN/folder/'export'/(name+'.10d')
        q,g=native_mesh(path)
        balance=topology(q,g)
        assert balance['openEdges']==balance['multiIncidenceEdges']==balance['windingDefects']==0,(name,balance)
        points=[tuple(sum(q[j][k] for j in face)/3 for k in range(3)) for face in g[::max(1,len(g)//64)]]
        inside=sum(len(crosses(shape,p,(.109,.061,.103)))%2==1 for p in points)
        out[name]=dict(source=claim(path),topology=balance,probeFaceCentroids=len(points),insidePrimaryTissue=inside,
            scope="Boundary centroids on an apposed primary surface may fall on either side after quantization. These exact meshes identify registered tissue regions.")
    pair={}
    labels=('detrusor-outer-longitudinal','detrusor-middle-circular','detrusor-inner-longitudinal')
    for a,b in zip(labels,labels[1:]):
        p,_=native_mesh(RUN/'detrusor-layers/export'/(a+'.10d'))
        q,_=native_mesh(RUN/'detrusor-layers/export'/(b+'.10d'))
        nearest=indexed_points(p)
        count=sum(nearest(v)<.000005 for v in q)
        assert count>=100,(a,b,count)
        pair[f'{a} | {b}']=count
    save(RUN/'registered-wall-and-sphincter-tissues.json',dict(canonical=claim(primary),components=out,sharedLayerInterfaceVertices=pair,
          limits='Detrusor strata are representative contiguous wall regions. Layer directions and physiological identities follow histology. These teaching thicknesses and closure geometry do not calibrate patient urodynamics.'))
    return out


if __name__=='__main__':
    stage=sys.argv[1]
    if stage.startswith('physical'):
        physical(stage)
    elif stage=='whole':
        whole(Path(sys.argv[2]),Path(sys.argv[3]))
    else:
        regional(stage)
