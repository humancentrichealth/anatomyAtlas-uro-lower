# Copyright (c) 2026 Timothy Charles Holborn
# CC BY-NC-ND 4.0 https://creativecommons.org/licenses/by-nc-nd/4.0/
"""Direct native lower tract authoring. Geometry and fields follow the Wave 59 A/B pattern."""
import ast
import importlib.util
import os
from pathlib import Path
import sys

from geometry import DEPTHS, N, SIDES, Z, annulus, centre, chart, detrusor_patch, distal_rings, passage_ring, physical, quads, tube, uvj_excision, waldeyer_sheath

ROOT=Path(__file__).resolve().parent
PROD=ROOT.parent.parent
RUN=ROOT/"native-trigone"
ASSET="urn:qualia:anatomy:medical-atlas:urinary:adult-reference:adult-urinary-bladder-detrusor-trigone-bilateral-intramural-ureterovesical-junctions-internal-external-sphincters-and-urethral-tract-skl2:r3"
STEM=ASSET.split(":")[-2]
JOB="URO-LOWER"
PRODUCER="w80-p6-uro-lower-vesicourethral"
VESICAL=ASSET+"#vesical-detrusor-trigonal-urinary-lumen"
UVJ=ASSET+"#bilateral-intramural-ureterovesical-valvular-lumen"
OUTLET=ASSET+"#urethral-internal-external-sphincteric-lumen"
WALL=ASSET+"#detrusor-and-urethral-wall"
NEUTRAL=ASSET+"#open-exterior"
RIGHTS="Copyright (c) 2026 Timothy Charles Holborn"
LICENSE="CC BY-NC-ND 4.0"
URI="https://creativecommons.org/licenses/by-nc-nd/4.0/"
HEAD=[f"// {RIGHTS}",f"// {LICENSE} {URI}",'requires [capability("capability.invoke")];']
PLANES={"coronal-vesical-trigone-ureterovesical-junctions":[0,1,0,.017],
        "midsagittal-bladder-neck-urethral-sphincters":[1,0,0,0],
        "axial-trigone-ureteric-orifices":[0,0,1,-.016]}
REGIONS={"transverse-vesical-body":(VESICAL,[0,0,1,-.044]),"transverse-external-sphincter":(OUTLET,[0,0,1,.0192]),
         "left-intramural-uvj":(UVJ,[0,0,1,-.0233]),"right-intramural-uvj":(UVJ,[0,0,1,-.0233])}
spec=importlib.util.spec_from_file_location("sealed_recipe",PROD/"anatomy-wave68/rt-actions-vibescript-r2/author.py")
base=importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
base.HERE=ROOT
op=base.invoke
ref=PROD/"anatomy-wave79/ax-cranium-fossae-foramina-r5/author.py"
tree=ast.parse(ref.read_text(encoding="utf8"))
fn_names={"vec","loft","weld","merge","panels","encode","section"}
exec(compile(ast.Module(body=[x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name in fn_names],type_ignores=[]),str(ref),"exec"))


def seal(rows,name,wall,iri,resolution,encoded=None):
    entity=f",base_10d:{encoded}" if encoded else f',entity_iri:"{ASSET}#{name}"'
    rows.append(op("sealed","manifold.seal_sdf_brick_10d",f'{{mesh:{wall}{entity},wall_iri:"{WALL}",lumen_iri:"{iri}",resolution:{resolution},padding:0.003,narrow_band_voxels:4.0}}'))


def rig(rows,asset):
    data=[(ASSET,None,0,.125), (VESICAL,0,0,.078),(UVJ,1,0,.025),(OUTLET,1,0,.043),
          (ASSET+'#left-intramural-ureter',2,.012,.024),(ASSET+'#right-intramural-ureter',2,.012,.024),
          (ASSET+'#bladder-neck-internal-sphincter',3,.015,.014),(ASSET+'#external-striated-sphincter',3,.012,.021)]
    joints=[]
    for iri,parent,swing,length in data:
        parent_arg='' if parent is None else f'parent:{parent},'
        joints.append(f'{{iri:"{iri}",{parent_arg}swing_twist_rad:[{swing},{swing},{-swing},{swing}],bone_length_m:{length},epistemic_tier:6,confidence_q8:145}}')
    links=[]
    for label,a,b,position in rig_anchors():
        local=vec(tuple(v*.001 for v in position))
        links.append(f'{{iri:"{ASSET}#{label}",joint_a:{a},joint_b:{b},closure_type:0,anchor_a_m:{local},anchor_b_m:{local},stiffness_n_m:140.0,damping_n_s_m:8.0,rest_angle_rad:0.0,tolerance_m:0.0004,provenance_word:0}}')
    rows.append(op("rigged","kinetics.compile_skl2_rig",f'{{source:{asset},joints:['+",".join(joints)+"],loop_closures:["+",".join(links)+"]}"))


def rig_anchors():
    from math import pi
    return [('left-uvj-mucosal-seat',2,4,passage_ring('left',1)[4]),
            ('right-uvj-mucosal-seat',2,5,passage_ring('right',1)[4]),
            ('bladder-neck-smooth-muscle-seat',3,6,chart(-2,pi/2,0)),
            ('urethral-striated-muscle-seat',3,7,chart(-18,pi/2,0))]


def execute(stage,rows,outputs,inputs=()):
    base.execute_vibe(RUN/stage,base.source(rows,outputs),"native.hmc",inputs)


def main_mesh(stage):
    rows=HEAD[:]
    obstructed='obstructed' in stage
    handle=panels(rows,"continuous_lower_tract",physical(obstructed))
    encode(rows,"inline_physical",handle,ASSET+"#mechanical-closure-control" if obstructed else ASSET)
    if stage.startswith('physical'):
        execute(stage,rows,{"whole-lower-tract.10d":"inline_physical"})
    else:
        seal(rows,"whole",handle,NEUTRAL,56,"inline_physical")
        rig(rows,"sealed.asset")
        name="outlet-coaptation-control" if obstructed else STEM
        execute(stage,rows,{name+".10d":"rigged.container_10d",name+".sdfb":"sealed.field"})


def regional(stage):
    rows=HEAD[:]
    region=stage.removesuffix('-refined')
    iri,plane=REGIONS[region]
    if region=='transverse-vesical-body':
        profile=annulus(38,56)
    elif region=='transverse-external-sphincter':
        profile=annulus(-32,-8)
    else:
        profile=uvj_excision(region.split('-')[0])
    handle=panels(rows,"registered_local_wall",profile)
    seal(rows,region,handle,iri,48)
    section(rows,"native_cut","sealed.asset",plane)
    execute(stage,rows,{region+".10d":"sealed.asset",region+".sdfb":"sealed.field",f"sections/{region}.json":"native_cut.descriptor"})


def wall_layers(stage):
    rows=HEAD[:]
    outputs={}
    for i,(tag,lo,hi) in enumerate((('outer-longitudinal',0,.285),('middle-circular',.285,.68),('inner-longitudinal',.68,1))):
        name=f"detrusor_{i}"
        handle=panels(rows,name,detrusor_patch(30,52,lo,hi))
        encode(rows,name+"_native",handle,ASSET+'#detrusor-'+tag)
        outputs['detrusor-'+tag+'.10d']=name+"_native"
    execute(stage,rows,outputs)


def tissue_landmarks(stage):
    rows=HEAD[:]
    outputs={}
    fixtures={'left-waldeyer-sheath':waldeyer_sheath('left'),'right-waldeyer-sheath':waldeyer_sheath('right'),
              'bladder-neck-internal-sphincter':annulus(-6,2,.10,.78),
              'external-striated-sphincter':annulus(-24,-10,0,.39)}
    for tag,shape in fixtures.items():
        key=tag.replace('-','_')
        a=panels(rows,key+'_wall',shape)
        encode(rows,key+'_native',a,ASSET+'#'+tag)
        outputs[tag+'.10d']=key+'_native'
    execute(stage,rows,outputs)


if __name__=="__main__":
    stage=sys.argv[1]
    if stage.removesuffix('-refined') in REGIONS:
        regional(stage)
    elif stage=="detrusor-layers":
        wall_layers(stage)
    elif stage=="tissue-landmarks":
        tissue_landmarks(stage)
    else:
        main_mesh(stage)
