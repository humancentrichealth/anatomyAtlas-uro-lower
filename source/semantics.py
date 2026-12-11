# Copyright (c) 2026 Timothy Charles Holborn
# CC BY-NC-ND 4.0 https://creativecommons.org/licenses/by-nc-nd/4.0/
"""Partonomy and label-verified anatomical crosswalk for both native vaults."""
from pathlib import Path
import json

from author import ASSET, JOB, LICENSE, OUTLET, PLANES, RIGHTS, ROOT, STEM, URI, UVJ, VESICAL, WALL, base
from measure import claim, read, save

SEM=ROOT/'semantics'
ATLAS='https://schema.qualiadb.org/medical-atlas#'
SKOS='http://www.w3.org/2004/02/skos/core#'
FMA='http://purl.org/sig/ont/fma/'
OBO='http://purl.obolibrary.org/obo/'
HEADER=f'# {RIGHTS}\n# {LICENSE} {URI}\n'
PUBMED={'trigone':'https://pubmed.ncbi.nlm.nih.gov/8290918/',
        'uvj':'https://pubmed.ncbi.nlm.nih.gov/6426491/',
        'sphincter':'https://pubmed.ncbi.nlm.nih.gov/14672484/',
        'urethra':'https://pubmed.ncbi.nlm.nih.gov/8885907/'}
TERMS={
    'urinary-bladder':('exactMatch',(('fma15900','Urinary bladder@en'),('UBERON_0001255','urinary bladder'))),
    'trigone-of-urinary-bladder':('exactMatch',(('fma15910','Trigone of urinary bladder@en'),('UBERON_0001257','trigone of urinary bladder'))),
    'left-distal-pelvic-ureter':('broadMatch',(('fma9704','Ureter@en'),('UBERON_0000056','ureter'))),
    'right-distal-pelvic-ureter':('broadMatch',(('fma9704','Ureter@en'),('UBERON_0000056','ureter'))),
    'female-urethra':('exactMatch',(('fma19669','Female urethra@en'),('UBERON_0001334','female urethra'))),
    'external-striated-sphincter':('exactMatch',(('fma85274','External urethral sphincter@en'),('UBERON_0004919','external urethral sphincter'))),
}
STRATA={"L0":"Closed native tissue mesh and registered signed field",
        "L1":"Anchored schematic lower-tract and sphincter motion links",
        "L2":"Mechanical coaptation control and continuous urinary path",
        "L3":"Molecular physiology outside the geometric specimen",
        "L4":"Bladder wall, trigone, ureters and urethral sphincter tissue categories",
        "L5":"Ecological scope outside the atlas specimen",
        "L6":"L6QuantumPhysics","L6QuantumPhysics":"Quantum dynamics outside the geometric teaching specimen"}


def ontology_terms():
    result=[]
    retrieved={}
    for tag,(relation,terms) in TERMS.items():
        subject=ASSET+'#'+tag
        for term,label in terms:
            if term not in retrieved:
                name,ns=('FMA',FMA) if term.startswith('fma') else ('uberon',OBO)
                vault=Path('C:/github/ontology/biomedical')/name/(name.lower()+'.q42')
                iri=ns+term
                log=SEM/(term+'-label.log')
                query=f'SELECT ?label WHERE {{ <{iri}> <http://www.w3.org/2000/01/rdf-schema#label> ?label }}'
                response=base.native(['sparql','--vault',vault,'--query',query],log)
                assert [r['?label'] for r in json.loads(response.stdout)['bindings']]==[label],(subject,term,label,response.stdout)
                retrieved[term]=dict(object=iri,retrievedLabel=label,sourceVault=claim(vault),sourceLabelReadback=claim(log))
            result.append(dict(subject=subject,predicate=SKOS+relation,**retrieved[term],
               subjectComparison='The named human atlas part depicts the retrieved anatomical entity.' if relation=='exactMatch' else
               'The handed distal segment is a proper part of the generic ureter class. The mapping keeps its side and regional scope on the authored subject.'))
    return result


def main():
    SEM.mkdir(exist_ok=True)
    mappings=ontology_terms()
    n3=HEADER+f'''@prefix atlas: <{ATLAS}> .
@prefix dct: <http://purl.org/dc/terms/> .
@prefix skos: <{SKOS}> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
<{ASSET}> a atlas:AdultFemaleLowerUrinaryTractReference ;
  dct:creator "Timothy Charles Holborn" ; dct:rights "{RIGHTS}" ; dct:license <{URI}> ;
  atlas:clinicalRelease "held-pending-qualified-review" ;
  atlas:hasCavity <{VESICAL}>, <{UVJ}>, <{OUTLET}> .
<{VESICAL}> a atlas:UrinaryLumen ; atlas:boundedBy <{WALL}> ; atlas:containedIn <{ASSET}#urinary-bladder> .
<{UVJ}> a atlas:BilateralIntramuralUrinaryLumen ; atlas:drainsTo <{VESICAL}> ; dct:source <{PUBMED['trigone']}>, <{PUBMED['uvj']}> .
<{OUTLET}> a atlas:UrinaryLumen ; atlas:containedIn <{ASSET}#female-urethra> ; atlas:receivesFrom <{VESICAL}> .
<{ASSET}#urinary-bladder> atlas:hasPart <{ASSET}#trigone-of-urinary-bladder> .
<{ASSET}#trigone-of-urinary-bladder> dct:source <{PUBMED['trigone']}> .
<{ASSET}#female-urethra> dct:source <{PUBMED['urethra']}> .
<{ASSET}#external-striated-sphincter> dct:source <{PUBMED['sphincter']}> .
<{ASSET}#bladder-neck-internal-sphincter> a atlas:ProximalSmoothMuscleClosureRegion ;
  atlas:scope "Female bladder-neck smooth muscle closure zone" .
<{ASSET}#outlet-mechanical-coaptation-control> a atlas:TeachingObstruction ;
  atlas:scope "Same-frame synthetic coaptation control, without an empirical pressure model" .
'''
    for side in ('left','right'):
        root=ASSET+'#'+side
        n3+=f'''<{root}-distal-pelvic-ureter> atlas:hasPart <{root}-intramural-ureter> ; atlas:laterality "{side}" .
<{root}-intramural-ureter> atlas:hasLumen <{root}-intramural-lumen> ; atlas:surroundedBy <{root}-waldeyer-sheath> .
<{UVJ}> atlas:hasPart <{root}-intramural-lumen> .
<{root}-intramural-lumen> atlas:drainsTo <{VESICAL}> .
<{root}-waldeyer-sheath> a atlas:FibromuscularPeriureteralRegion ; dct:source <{PUBMED['uvj']}> .
'''
    for tag in (*TERMS,'bladder-neck-internal-sphincter'):
        n3+=f'<{ASSET}> atlas:hasPart <{ASSET}#{tag}> .\n'
    for tag,minimum,maximum in (('outer-longitudinal',0,.285),('middle-circular',.285,.68),('inner-longitudinal',.68,1)):
        n3+=f'<{WALL}> atlas:hasStratum <{ASSET}#detrusor-{tag}> .\n<{ASSET}#detrusor-{tag}> atlas:dMin {minimum} ; atlas:dMax {maximum} .\n'
    for row in mappings:
        n3+=f'<{row["subject"]}> <{row["predicate"]}> <{row["object"]}> .\n'
    for name,plane in PLANES.items():
        n3+=f'<{ASSET}> atlas:hasSection <{ASSET}#{name}> .\n<{ASSET}#{name}> atlas:planeABCD "{plane}" .\n'
    (SEM/'element.n3').write_text(n3,encoding='utf8')
    (SEM/'element.shacl.ttl').write_text(HEADER+f'''@prefix atlas: <{ATLAS}> .
@prefix sh: <http://www.w3.org/ns/shacl#> .
atlas:LowerTractShape a sh:NodeShape ; sh:targetNode <{ASSET}> ;
 sh:property [ sh:path atlas:hasCavity ; sh:minCount 3 ; sh:maxCount 3 ] ;
 sh:property [ sh:path atlas:hasSection ; sh:minCount 3 ; sh:maxCount 3 ] .
''',encoding='utf8')
    (SEM/'element.shex').write_text(HEADER+f'''PREFIX atlas: <{ATLAS}>
<LowerUrinaryTract> {{ atlas:hasCavity IRI{{3}} ; atlas:hasSection IRI{{3}} ; atlas:hasPart IRI+ }}
''',encoding='utf8')
    (SEM/'rules.n3').write_text(HEADER+f'''@prefix atlas: <{ATLAS}> .
{{ ?a atlas:drainsTo ?b . ?c atlas:receivesFrom ?b . }} => {{ ?a atlas:drainsVia ?c . }} .
''',encoding='utf8')
    manifest=HEADER+f'''schema: yaml-ld-q42/v2
assetId: "{ASSET}"
asset_id: "{ASSET}"
jobId: {JOB}
type: HumanAnatomy
qualityProfile: production16
status: engineering-candidate
asset:
  geometry: {STEM}.10d
  field: {STEM}.sdfb
  semantics: element.q42
frame:
  unit: metre
  axes: [left, anterior, superior]
strata:
'''+''.join(f'  {key}: {value}\n' for key,value in STRATA.items())
    manifest+=f'rights:\n  copyright: {RIGHTS}\n  license: {LICENSE}\n  licenseIri: {URI}\n'
    (SEM/'manifest.q42.yaml').write_text(manifest,encoding='utf8')
    save(SEM/'anatomical-ontology-readback.json',dict(mappings=mappings,studySources=PUBMED))
    for name in ('element.q42',STEM+'.q42'):
        base.native(['compile','--source',SEM/'element.n3','--out',SEM/name,'--format','n3'],SEM/(name+'-compile.log'))
        for op in ('exactMatch','broadMatch'):
            predicate=SKOS+op
            q=f'SELECT ?subject ?object WHERE {{ ?subject <{predicate}> ?object }}'
            r=base.native(['sparql','--vault',SEM/name,'--query',q],SEM/(name+'-'+op+'.log'))
            expected={(m['subject'],m['object']) for m in mappings if m['predicate']==predicate}
            assert {(c['?subject'],c['?object']) for c in json.loads(r.stdout)['bindings']}==expected


if __name__=='__main__':
    main()
