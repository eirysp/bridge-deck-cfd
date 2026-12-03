# Base-case meshing plan

## Mesh-generation method

The initial base-case mesh will use a hybrid external-flow workflow:

1. blockMesh creates the rectangular background domain.
2. surfaceFeatureExtract identifies sharp geometry edges.
3. snappyHexMesh cuts the bridge-deck geometry from the background mesh and
   applies local refinement.
4. checkMesh checks the final mesh quality.
5. simpleFoam solves the steady incompressible turbulent flow.

This follows the workflow used by the OpenFOAM v2606
incompressible/simpleFoam/windAroundBuildings tutorial.

## Domain

- x_min = -60 m
- x_max = 120 m
- y_min = 0 m
- y_max = 1 m
- z_min = -20 m
- z_max = 40 m

## Bridge geometry

The bridge deck will be represented by a surface geometry containing:

- the 30 m upper deck;
- the two I-shaped supporting members;
- the 8 m support height;
- the 0.35 m web thickness;
- the 4 m lower-flange width;
- the 0.625 m lower-flange thickness.

The base-case bridge geometry will be created as a two-dimensional x-z
cross-section and extruded through the 1 m y-direction depth.

## Two-dimensional treatment

- front patch: y = 0 m, type empty
- back patch: y = 1 m, type empty
- one cell in the y-direction in the background mesh
- no equations solved in the y-direction
- zero y-derivatives

## Other boundaries

- inlet: x = -60 m
- outlet: x = 120 m
- top: z = 40 m, initially slip/symmetry-type
- bottom: z = -20 m, initially slip/symmetry-type
- bridge surfaces: wall patches with no-slip velocity

## Initial workflow

1. Create the bridge surface geometry.
2. Write blockMeshDict for the rectangular background domain.
3. Write surfaceFeatureExtractDict.
4. Write snappyHexMeshDict.
5. Run blockMesh.
6. Run surfaceFeatureExtract.
7. Run snappyHexMesh -overwrite.
8. Run checkMesh.
9. Inspect the mesh in ParaView.
10. Run simpleFoam.
11. Check residuals and force histories.
12. Refine the mesh gradually.
13. Compare drag, lift, drag coefficient and lift coefficient between meshes.

## Sources

- CIVE70074 bridge-deck coursework brief, Task 6(c), p. 2. 
- CIVE70074 CFD Application notes, L04, pp. 4-8 and 21-24. 
- CIVE70074 CFD Application notes, L05, pp. 22-26. 
- OpenFOAM v2606 windAroundBuildings Allrun.pre.
