# Base-case blockMesh topology plan

## Objective

Construct the initial fluid volume mesh entirely with blockMesh around the
confirmed bridge-deck perimeter.

## Domain limits

- x_min = -60 m
- x_max = 120 m
- y_min = 0 m
- y_max = 1 m
- z_min = -20 m
- z_max = 40 m

## Bridge perimeter

The bridge cross-section is defined by the ordered perimeter in:

geometry/base_case_surface_coordinates.md

The perimeter is extruded from y = 0 m to y = 1 m.

## Required patches

- inlet: x = -60 m
- outlet: x = 120 m
- top: z = 40 m
- bottom: z = -20 m
- front: y = 0 m, type empty
- back: y = 1 m, type empty
- bridgeWalls: all faces coincident with the bridge perimeter

## Topology requirements

- use connected hexahedral blocks;
- use one cell in the y-direction;
- do not overlap fluid blocks;
- do not place fluid cells inside the bridge solid;
- ensure every internal block face is shared correctly;
- assign every bridge-perimeter face to bridgeWalls;
- use smaller cells near the deck edges, flanges, webs and wake;
- use a gradual cell-size transition where possible.

## Initial mesh-development approach

1. Partition the x-z fluid region around the bridge perimeter into quadrilateral
   regions.
2. Extrude each quadrilateral from y = 0 m to y = 1 m.
3. Convert each quadrilateral region into one hexahedral block.
4. Assign outer-domain and bridge-wall faces.
5. Run blockMesh.
6. Run checkMesh.
7. Inspect the mesh in ParaView.
8. Refine cell counts after the first valid mesh.

## Near-wall treatment

Use high-Reynolds-number wall functions on all bridgeWalls patches.
The first cell-centre distance from the bridge surface should target:

30 <= y+ <= 300

The achieved y+ values will be checked after the first simpleFoam run.

## Important limitation

The ordered perimeter is not itself a blockMesh dictionary. It must first be
partitioned into connected quadrilateral fluid regions. The topology must be
checked carefully before blockMeshDict is written.
