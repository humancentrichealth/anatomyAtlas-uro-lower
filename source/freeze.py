# Copyright (c) 2026 Timothy Charles Holborn
# CC BY-NC-ND 4.0 https://creativecommons.org/licenses/by-nc-nd/4.0/
"""Select the matched native lower tract with both measured UVJ companions."""
import json
from pathlib import Path
import subprocess
import sys

from package import ASSET, EX, HERE, HMC, JOB, OUTLET, PLANES, REGIONS, ROOT, RUN, PROD, PRODUCER, SEM, STEM, STRICT, UVJ, VESICAL, examine, native_leaf, selection_evidence, verify_bundle
from measure import claim, fs, read, save


def verify_boundary():
    helper=PROD/'anatomy-wave79/ax-cranium-fossae-foramina-r5/supervisor/native-cap-precision-safe.py'
    result={}
    for side in ('left','right'):
        name=side+'-intramural-uvj'
        source=EX/(name+'.10d')
        field=source.with_suffix('.sdfb')
        p=subprocess.run([sys.executable,'-B',str(helper),str(fs(source)),str(fs(field)),'0','0','1','-0.0226'],
                         cwd=PROD.parent,capture_output=True,encoding='utf8',check=True)
        a=json.loads(p.stdout)
        prior=read(RUN/(name+'-selected-section-readback.json'))
        assert claim(source)['sha256']==a['leafSha256']==prior['source']['sha256']
        assert claim(field)['sha256']==a['fieldSha256']==prior['field']['sha256']
        assert a['plane']==prior['plane'] and a['rawLumenTriangles']==prior['rawCaps']
        assert len(a['connectedPositiveCapGroups'])==len(prior['nativeCapGroups'])==1
        conservative=min(a['connectedPositiveCapGroups'][0]['exactContourCentroids'],prior['genuine'])
        result[side]=dict(rendererFloat32=a,producerCardinalReadback=prior['nativeCapGroups'],admittedCount=conservative)
    dest=HERE/'bilateral-uvj-boundary-comparison.json'
    save(dest,dict(nativeHmc=claim(HMC),extractor=claim(helper),comparison=result,
       scope='The two methods reproduce one connected native cap for each UVJ. The admitted count is the lower of the two physical centroid tallies.'))
    return dest,result


def main():
    files={k:claim(p) for k,p in dict(leaf=EX/(STEM+'.10d'),field=EX/(STEM+'.sdfb'),bundle=HMC,
        elementVault=EX/'element.q42',structureVault=EX/(STEM+'.q42')).items()}
    primary=files['leaf']['sha256']
    strict=claim(STRICT)
    assert strict['sha256']==files['bundle']['sha256']
    assert primary in (HERE/'preview/review-receipt.json').read_text(encoding='utf8')
    view={key:claim(HERE/'preview'/(name+'-view-assumed.png')) for key,name in (('front','front'),('side','side'),('threeQuarter','three-quarter'))}
    cuts={r['member']:r for r in examine(HMC)}
    plane_reviews={}
    for name,plane in PLANES.items():
        member='outputs/sections/'+name+'.json'
        row=cuts[member]
        assert row['sourceSha256']==primary and row['sourceMember']=='outputs/'+STEM+'.10d' and row['plane']==plane and row['wallTriangles']>=200
        plane_reviews[name]=dict(member=member,reason='Exact primary in the shared anatomical frame. Registered transverse companions isolate the true local apertures.')
    compare,native=verify_boundary()
    evidence=[claim(p) for p in [*selection_evidence(),compare]]
    qualified={}
    core=[claim(RUN/'registered-regional-and-rig-anchors.json'),claim(RUN/'whole-native-routes.json')]
    for key,(iri,_) in REGIONS.items():
        is_uvj='uvj' in key
        name=key+'-selected' if is_uvj else key
        report=RUN/(name+'-section-readback.json')
        r=read(report)
        member='outputs/sections/'+key+'.json'
        observed=cuts[member]
        assert observed['sourceMember']=='outputs/'+key+'.10d' and observed['sourceSha256']==r['source']['sha256']
        assert observed['wallTriangles']==r['nativeWall']>=200 and observed['lumenTriangles']==r['rawCaps']
        side=key.split('-')[0]
        count=native[side]['admittedCount'] if is_uvj else r['genuine']
        groups=native[side]['rendererFloat32']['connectedPositiveCapGroups'] if is_uvj else r['nativeCapGroups']
        assert len(groups)==1 and 350<=count<=observed['lumenTriangles']
        item=dict(mode='enclosed',member=member,sourceSha256=observed['sourceSha256'],genuineLumenTriangles=count,
            excludedBoundaryTriangles=observed['lumenTriangles']-count,offTargetComponents=0,boundaryComparison=groups,
            artifacts=core+[claim(report)]+([claim(compare)] if is_uvj else []))
        if side=='right' and is_uvj:
            qualified[iri]['counterparts']=[dict(side='right',**item)]
        else:
            qualified[iri]=item
    assets=native_leaf(EX/(STEM+'.10d'))
    assert assets['triangles']>=6000 and assets['innerSdfbSha256']==files['field']['sha256']
    selected=ROOT/'selection.json'
    scope='Adult female lower urinary tract with bilateral anatomical distal and intramural ureters entering a continuous trigonal bladder, representative contiguous detrusor layers, Waldeyer sheath regions, smooth bladder-neck closure zone, a striated urethral sphincter, and actual open passage to the meatus.'
    limits='Synthetic teaching geometry with separately scoped fine fields for both UVJs and the urethral outlet. Whole-field margins are sampling clearances. One external shortcut stays sign-positive on the coarse lattice and is rejected by four actual tissue intersections. The registered coaptation changes only the selected outlet segment. Valve competence, pressure flow, dynamic continence, and clinical morphometry remain outside the verified scope. Clinical release remains held.'
    save(selected,dict(job=JOB,assetId=ASSET,producer=PRODUCER,mode='repaired',scope=scope,openScope=limits,packageRoot=str(ROOT),
        files=files,threeViews=view,strictHmc=strict,reviewEvidence=evidence,targetReviews=qualified,planeReviews=plane_reviews))
    extras=[*EX.rglob('*'),*SEM.glob('*.log'),HERE/'source.vibe',HERE/'produce.log',HERE/'reopen.log',HERE/'verify.log',
        HERE/'elementVault-exactMatch.log',HERE/'elementVault-broadMatch.log',HERE/'structureVault-exactMatch.log',HERE/'structureVault-broadMatch.log',
        RUN/'registered-uvj-transverse-offset/native.hmc',RUN/'registered-uvj-transverse-offset/source.vibe']
    items=[claim(selected),strict,*files.values(),*view.values(),*evidence,*[claim(p) for p in extras if fs(p).is_file()]]
    flat={x['path']:x for x in items}
    final=ROOT/'producer-handoff.json'
    save(final,dict(job=JOB,assetId=ASSET,producer=PRODUCER,scope=scope,openScope=limits,candidateRun=HERE.name,
         memberKey='outputs/'+STEM+'.10d',primarySha256=primary,selection=claim(selected),canonicalFiles=files,threeViews=view,
         strictHmc=strict,reopenMatch=True,nativeLeaf=assets,nativeBundle=verify_bundle(HMC,STEM,files),sections=cuts,
         targetReviews=qualified,planeReviews=plane_reviews,artifacts=list(flat.values())))
    print(claim(final),flush=True)


if __name__=='__main__':
    main()
