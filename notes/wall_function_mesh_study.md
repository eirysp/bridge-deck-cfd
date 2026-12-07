# Wall-function mesh study

## Baseline

- Mesh generator: mesh_bridge.py
- Mesh method: blockMesh only
- Cells: 109,825 hexahedral cells
- checkMesh: passed
- Near spacing: approximately 1.0 m
- Average y+: 55,157.20
- Conclusion: wall-function range not achieved

## Trial 1: very small global grading

- Trial spacing: near = (0.002, 0.002)
- Result: blockMesh stopped during polyMesh creation
- checkMesh result: unavailable
- Conclusion: spacing was too aggressive for the current topology

## Trial 2: graded near spacing

- Trial grading: near = (0.002, 0.2)
- Result: mesh generated
- Cells: 469,615 hexahedra
- Maximum aspect ratio: approximately 2,658.7
- Failed check: high aspect-ratio cells
- Conclusion: rejected

## Trial 3: directional grading

- x grading: near_x = (0.10, 0.20)
- z grading: near_z = (0.01, 0.10)
- Result: mesh generated
- Cells: 303,877 hexahedra
- Maximum aspect ratio: approximately 407.2
- Custom near-deck aspect ratio: approximately 20.39
- Standard checkMesh: Mesh OK
- Engineering decision: rejected because of excessive aspect ratio

## Current decision

The baseline mesh remains the accepted mesh-generation reference.
The rejected trials show that changing the global grading pair is not enough
to create a valid wall-function mesh.

A dedicated gradual near-wall block topology is required. Any future trial
must:

- remain blockMesh-only;
- contain only hexahedral cells;
- pass checkMesh;
- avoid excessive aspect ratios;
- target approximately 30 <= y+ <= 300;
- be run in a separate output directory.

