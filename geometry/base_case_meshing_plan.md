# Base-case meshing plan

## Confirmed initial method

The initial base-case volume mesh will be generated using blockMesh only.

The earlier snappyHexMesh plan has been withdrawn. The bridge-deck geometry
will be represented directly by connected blockMesh blocks, with the fluid
domain divided into blocks around the solid deck and supporting members.

## Domain

- x_min = -60 m
- x_max = 120 m
- y_min = 0 m
- y_max = 1 m
- z_min = -20 m
- z_max = 40 m

## Geometry representation

The base-case bridge cross-section is defined by the ordered perimeter recorded
in:

geometry/base_case_surface_coordinates.md

The perimeter will be used to construct a connected multi-block blockMesh
arrangement. The solid bridge members will not be meshed as fluid cells. The
fluid blocks will surround the bridge surfaces.

## Two-dimensional treatment

- front patch: y = 0 m, type empty
- back patch: y = 1 m, type empty
- one cell in the y-direction
- no equations solved in the y-direction
- zero y-derivatives

## Boundary patches

- inlet: x = -60 m
- outlet: x = 120 m
- top: z = 40 m
- bottom/far-field: z = -20 m
- bridge surfaces: wall patches
- front: empty
- back: empty

## Initial workflow

1. Convert the ordered bridge perimeter into connected blockMesh vertices.
2. Define the fluid blocks around the bridge.
3. Assign bridge surfaces as wall patches.
4. Run blockMesh.
5. Run checkMesh.
6. Inspect the mesh in ParaView.
7. Run simpleFoam.
8. Check residuals and force histories.
9. Refine the blockMesh cell counts.
10. Compare drag, lift, drag coefficient and lift coefficient between meshes.

## Scope

This is the initial mesh-generation method. If a tutor later confirms that
snappyHexMesh is preferred, the workflow can be changed and documented in a
new Git commit. Until then, blockMesh only is used for the base-case mesh.

## Sources

- CIVE70074 bridge-deck coursework brief, Task 6(c), p. 2.
- CIVE70074 CFD Application notes, L04, pp. 4-8 and 21-24.
- CIVE70074 CFD Application notes, L05, pp. 22-26.

## Near-wall treatment

The initial simpleFoam base-case simulation will use high-Reynolds-number
RANS wall functions on every bridge-perimeter wall patch.

The wall-function treatment will be applied to:

- upper deck wall surfaces;
- lower deck surface;
- upper and lower flange surfaces;
- web surfaces;
- all other solid bridge-member surfaces.

The wall functions will be consistent with the selected k-epsilon turbulence
model. The first cell-centre distance from each bridge wall will be selected
to target the logarithmic wall-function region:

30 <= y+ <= 300

The achieved y+ values will be checked after the first simulation. If the
near-wall mesh does not produce suitable y+ values, the mesh and/or wall
treatment will be revised before trusting the force results.

The wall-function choice is an initial modelling assumption for the coarse
engineering calculation, not a validation result.
