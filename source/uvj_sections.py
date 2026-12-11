# Copyright (c) 2026 Timothy Charles Holborn
# CC BY-NC-ND 4.0 https://creativecommons.org/licenses/by-nc-nd/4.0/
"""Paired offset sections from the unchanged native intramural field sources."""
from author import HEAD, RUN, SIDES, base, execute, section
from measure import claim, read, regional, save

PLANE = [0, 0, 1, -.0226]
RUN_NAME = 'registered-uvj-transverse-offset'


def main():
    rows=HEAD[:]
    outputs={}
    inputs=[]
    for side in SIDES:
        name=side+'-intramural-uvj'
        leaflet=RUN/name/'export'/(name+'.10d')
        inputs.append((side,'10d',leaflet))
        variable=side+'_companion'
        section(rows,variable,'"'+side+'"',PLANE)
        outputs['sections/'+name+'.json']=variable+'.descriptor'
    execute(RUN_NAME,rows,outputs,inputs)
    chosen={}
    for side in SIDES:
        name=side+'-intramural-uvj'
        descriptor=RUN/RUN_NAME/'export/sections'/(name+'.json')
        active=regional(name,descriptor)
        assert len(active['nativeCapGroups'])==1 and active['genuine']>=350 and active['nativeWall']>=200
        prior=RUN/name/'export/sections'/(name+'.json')
        assert read(prior)['source_sha256']==read(descriptor)['source_sha256']
        chosen[side]=dict(selected=claim(descriptor),diagnostic=claim(prior))
    save(RUN/'registered-uvj-offset.json',dict(sideDescriptors=chosen,plane=PLANE,
         scope='Both companion planes cross the same frame at Z +22.6 mm. The early +23.3 mm optical probe is kept for diagnosis of disconnected lattice groups.'))


if __name__=='__main__':
    main()
