# Copyright (c) 2026 Timothy Charles Holborn
# CC BY-NC-ND 4.0 https://creativecommons.org/licenses/by-nc-nd/4.0/
"""Bundle the actual native lower urinary tract and all same-frame proofs."""
import ast
from io import BytesIO
import json
import os
from pathlib import Path
import subprocess
from struct import unpack_from
import sys

from author import ASSET, HEAD, JOB, OUTLET, PLANES, PROD, PRODUCER, REGIONS, ROOT, RUN, SIDES, STEM, UVJ, VESICAL, base, section
from measure import claim, fs, native_mesh, read, save, source_registration, tissue_witness, whole
from semantics import SEM, SKOS, STRATA
from uvj_sections import RUN_NAME as UVJ_CUTS

DISPATCH=Path('C:/github/anatomy/working/medical-atlas/production-wave-80-dispatch')
sys.path.insert(0,str(DISPATCH))
from release_native import native_leaf,verify_bundle
from release_sections import examine
from stage_wave80 import read_cbor

HERE=ROOT/os.environ.get('LOWER_PACKET','canonical')
EX=HERE/'export'
HMC=HERE/(STEM+'.hmc')
STRICT=HERE/'strict'/HMC.name
NATIVE=RUN/'whole-final'
OBSTRUCTED=RUN/'whole-final-obstructed'
WHOLE_CHECK=RUN/'physical-transport-native-readback.json'
BLOCKED_CHECK=RUN/'physical-obstructed-native-readback.json'
TISSUE_WITNESSES={'detrusor-layers':('detrusor-outer-longitudinal','detrusor-middle-circular','detrusor-inner-longitudinal'),
                   'tissue-landmarks':('left-waldeyer-sheath','right-waldeyer-sheath','bladder-neck-internal-sphincter','external-striated-sphincter')}

guide=PROD/'anatomy-wave79/ax-cranium-fossae-foramina-r5/package.py'
node=ast.parse(guide.read_text(encoding='utf8'))
exec(compile(ast.Module(body=[n for n in node.body if isinstance(n,ast.FunctionDef) and n.name in ('retained','exact_controls')],type_ignores=[]),str(guide),"exec"))


def selection_evidence():
    return [RUN/p for p in ('whole-native-routes.json','registered-regional-and-rig-anchors.json','registered-wall-and-sphincter-tissues.json',
        'registered-uvj-offset.json','transverse-vesical-body-section-readback.json','transverse-external-sphincter-section-readback.json',
        'left-intramural-uvj-selected-section-readback.json','right-intramural-uvj-selected-section-readback.json')]+[
        WHOLE_CHECK,BLOCKED_CHECK,HERE/'coaptation-registration.json',HERE/'whole-controls-receipt.json',
        HERE/'native-model-validation.json',HERE/'model-parameter-ledger.json',HERE/'preview/review-receipt.json',
        HERE/'dual-vault-ontology-readback.json',SEM/'anatomical-ontology-readback.json']


def coaptation(open_source,closed_source):
    def facets(path):
        p,f=native_mesh(path)
        return {tuple(sorted(tuple(round(v,9) for v in p[i]) for i in t)) for t in f}
    a,b=facets(open_source),facets(closed_source)
    changed=a^b
    lo=min(p[2] for t in changed for p in t)*1000
    hi=max(p[2] for t in changed for p in t)*1000
    assert -24.005<lo<-23.995 and -22.005<hi<-21.995 and len(changed)>0
    save(HERE/'coaptation-registration.json',dict(openSource=claim(open_source),coaptedSource=claim(closed_source),
      sharedPhysicalTriangles=len(a&b),changedPhysicalTriangles=len(changed),changedAxialBoundsMm=[lo,hi],
      scope='Both ureter tunnels and the complete bladder wall keep exact corresponding geometry. The urethral coaptation inserts opposing tissue caps at the selected short striated sphincter segment.'))


def vault_readback():
    with fs(HMC).open('rb') as f:
        stamp,length=unpack_from('<QQ',f.read(64),12)
        f.seek(stamp)
        item=next(v for v in read_cbor(BytesIO(f.read(length))) if v['key']=='outputs/element.n3')
        f.seek(item['offset'])
        data=f.read(item['length'])
    exported=EX/'element.n3'
    assert data==exported.read_bytes()
    ontology=read(SEM/'anatomical-ontology-readback.json')
    for row in ontology['mappings']:
        assert f'<{row["subject"]}> <{row["predicate"]}> <{row["object"]}>'.encode() in data
    results={}
    for role,name in (('elementVault','element.q42'),('structureVault',STEM+'.q42')):
        result={}
        for relation in ('exactMatch','broadMatch'):
            predicate=SKOS+relation
            query=f'SELECT ?subject ?object WHERE {{ ?subject <{predicate}> ?object }}'
            log=HERE/(role+'-'+relation+'.log')
            p=base.native(['sparql','--vault',EX/name,'--query',query],log)
            bindings=json.loads(p.stdout)['bindings']
            found={(v['?subject'],v['?object']) for v in bindings}
            assert found=={(v['subject'],v['object']) for v in ontology['mappings'] if v['predicate']==predicate}
            result[relation]=dict(predicate=predicate,exactPairs=bindings,queryReceipt=claim(log))
        results[role]=dict(vault=claim(EX/name),results=result)
    save(HERE/'dual-vault-ontology-readback.json',dict(hmc=claim(HMC),nativeN3Member=item['key'],exportedN3=claim(exported),
         authoredMappings=claim(SEM/'anatomical-ontology-readback.json'),vaults=results))


def validate():
    leaf=EX/(STEM+'.10d')
    result=native_leaf(leaf)
    points,_=native_mesh(leaf)
    refs=[dict(source_id=ASSET,kind='q42_assertion')]
    def param(name,value,basis='Derived',unit=None):
        v=dict(name=name,value=value,claim_basis=basis)
        if basis!='Unknown': v['references']=refs
        if unit: v['qudt_unit']='http://qudt.org/vocab/unit/'+unit
        return v
    fields=[param('height_or_length_m',max(p[2] for p in points)-min(p[2] for p in points),unit='M'),
            param('body_mass_kg',dict(status='unknown',reason='The model is an organ-region teaching reference'),'Unknown','KiloGM'),
            param('cortical_bmd_g_cm3',dict(status='unknown',reason='The lower urinary tract fixture contains no cortical bone'),'Unknown','GM-PER-CentiM3'),
            param('kinematic_solver_regime',dict(encoded=0,joints=result['joints'],anchoredLoops=4)),
            param('joint_swing_twist_limits',dict(ureteric=.012,bladderNeck=.015,externalSphincter=.012),'ModelAssumption','RAD'),
            param('musculotendon_actuation_pathways',dict(status='described',reason='Open and coapted outlet teaching endpoints in the same native frame'),'Described'),
            param('multiscale_strata_l0_l6',{k:STRATA[k] for k in [f'L{i}' for i in range(7)]})]
    ledger=HERE/'model-parameter-ledger.json'
    save(ledger,dict(subjectClass='HumanAnatomy',source=claim(leaf),fields=fields))
    params=dict(subject_class='HumanAnatomy',asset_10d_path=str(fs(leaf)),fields=fields,
         data_ttl=(SEM/'element.n3').read_text(encoding='utf8'),shapes_ttl=(SEM/'element.shacl.ttl').read_text(encoding='utf8'))
    calls=[dict(jsonrpc='2.0',id=1,method='initialize',params=dict(protocolVersion='2025-03-26',capabilities={},clientInfo=dict(name='w80-p6',version='1'))),
           dict(jsonrpc='2.0',method='notifications/initialized'),
           dict(jsonrpc='2.0',id=2,method='tools/call',params=dict(name='synth_validate_model',arguments=params))]
    assert base.sha(base.SYNTH)==base.SYNTH_SHA
    proc=subprocess.run([str(base.SYNTH),'mcp'],cwd=ROOT,env=dict(os.environ,SYNTH_INPUT_ROOT=r'C:\github',SYNTH_OUTPUT_ROOT=str(ROOT)),
        input='\n'.join(map(json.dumps,calls))+'\n',capture_output=True,encoding='utf8',check=True)
    rec=next(x['result'] for ln in proc.stdout.splitlines() if ln.startswith('{') if (x:=json.loads(ln)).get('id')==2)
    reply=rec.get('structuredContent') or json.loads(rec['content'][0]['text'])
    assert reply['status']=='pass',reply
    save(HERE/'native-model-validation.json',dict(validation=reply,ledger=claim(ledger)))


def package():
    authored=NATIVE/'export'/(STEM+'.10d')
    blocked=OBSTRUCTED/'export/outlet-coaptation-control.10d'
    assert native_mesh(authored)==native_mesh(RUN/'physical-transport/export/whole-lower-tract.10d')
    assert native_mesh(blocked)==native_mesh(RUN/'physical-obstructed/export/whole-lower-tract.10d')
    for witness in (WHOLE_CHECK,BLOCKED_CHECK):
        data=read(witness)
        assert data['properCrossings']==0 and all(data['topology'][k]==0 for k in ('openEdges','multiIncidenceEdges','windingDefects'))
    pre=HERE/'registration-base'
    retained(pre,'registration.hmc',[(authored.name,'10d',authored),(authored.with_suffix('.sdfb').name,'sdfb',authored.with_suffix('.sdfb'))])
    selected=pre/'export'/authored.name
    exact_controls(selected,HERE/'exact-controls')
    source_registration(selected)
    tissue_witness(selected)
    whole(selected,blocked)
    route=read(RUN/'whole-native-routes.json')
    assert all(r['minSignedMm']>0 and r['exactWallCrossingCount']==0 for r in route['antegrade'].values())
    assert all(r['exactWallCrossingCount']>=2 for r in route['failedExternalShortcuts'].values())
    assert route['blockedOutlet']['minSignedMm']<0 and route['blockedOutlet']['exactWallCrossingCount']>=2
    coaptation(selected,blocked)
    controls={name:claim(HERE/'exact-controls/export/sections'/(name+'.json')) for name in PLANES}
    save(HERE/'whole-controls-receipt.json',dict(selectedSource=claim(selected),controls=controls))
    items=[]
    def add(key,p,kind=None):
        assert fs(p).is_file(),p
        items.append((key,kind or p.suffix[1:],p))
    for ext in ('.10d','.sdfb'):
        add(STEM+ext,authored.with_suffix(ext))
        add(blocked.with_suffix(ext).name,blocked.with_suffix(ext))
    for tag in PLANES:
        add('sections/'+tag+'.json',HERE/'exact-controls/export/sections'/(tag+'.json'))
    for tag in REGIONS:
        fold=RUN/tag
        for ext in ('.10d','.sdfb'):
            add(tag+ext,fold/'export'/(tag+ext))
        cut_root=RUN/UVJ_CUTS if 'uvj' in tag else fold
        add('sections/'+tag+'.json',cut_root/'export/sections'/(tag+'.json'))
        add('authoring/'+tag+'.vibe',fold/'source.vibe','vibe')
    for folder,names in TISSUE_WITNESSES.items():
        add('authoring/'+folder+'.vibe',RUN/folder/'source.vibe','vibe')
        for tag in names:
            add('tissue/'+tag+'.10d',RUN/folder/'export'/(tag+'.10d'))
    for name in ('element.q42',STEM+'.q42','element.n3','element.shacl.ttl','element.shex','manifest.q42.yaml','rules.n3'):
        add(name,SEM/name,'q42' if name.endswith('.q42') else 'text')
    for p in selection_evidence():
        if p not in (HERE/'native-model-validation.json',HERE/'model-parameter-ledger.json',HERE/'preview/review-receipt.json',HERE/'dual-vault-ontology-readback.json'):
            add('evidence/'+p.name,p)
    for name in ('geometry.py','author.py','measure.py','uvj_sections.py','semantics.py'):
        add('authoring/'+name,ROOT/name,'text')
    for name,source in (('intact-whole',NATIVE),('obstructed-outlet',OBSTRUCTED),('registered-uvj-cuts',RUN/UVJ_CUTS),('registered-controls',HERE/'exact-controls')):
        add('authoring/'+name+'.vibe',source/'source.vibe','vibe')
    retained(HERE,HMC.name,items)
    final=EX/(STEM+'.10d')
    assert claim(final)['sha256']==claim(selected)['sha256']
    assert native_leaf(final)['innerSdfbSha256']==claim(EX/(STEM+'.sdfb'))['sha256']
    STRICT.parent.mkdir(exist_ok=True)
    if not fs(STRICT).exists():
        base.native(['produce','--reopen',HMC,'--out',STRICT,'--export-dir',STRICT.parent/'export'],HERE/'reopen.log')
    assert claim(HMC)['sha256']==claim(STRICT)['sha256']
    if not (HERE/'preview/review-receipt.json').exists():
        base.native(['preview','--asset',final,'--out',HERE/'preview','--hmc',HMC,'--asset-key','outputs/'+STEM+'.10d'],HERE/'preview.log')
    check=base.native(['verify-outputs',EX],HERE/'verify.log')
    assert json.loads(check.stdout)['overall_technical_status']=='pass'
    vault_readback()
    validate()


if __name__=='__main__':
    package()
