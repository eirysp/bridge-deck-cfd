# Base-case simpleFoam diagnostic

## Mesh

- Mesh generator: `mesh_bridge.py`
- Mesh method: `blockMesh` only
- Cells: 109,825
- Cell type: all hexahedral
- Polyhedral cells: 0
- Mesh status: `checkMesh` passed
- Bridge wall patch: `deck`
- 2D patch: `frontAndBack`, type `empty`

## Solver

- Solver: `simpleFoam`
- Flow model: steady incompressible RANS
- Turbulence model: standard `kEpsilon`
- Wall treatment: high-Reynolds-number wall functions
- Inlet velocity: 25 m/s
- Air density: 1.23 kg/m^3
- Kinematic viscosity: 1.46e-5 m^2/s
- Iterations: 400

## Force diagnostic

The final force history oscillated approximately around:

- drag force: 4.35 kN
- lift force: 2.78 kN
- drag coefficient: 1.204
- lift coefficient: 0.602

These values are provisional because the wall-function y+ requirement was not met.

## Wall-coordinate diagnostic

At iteration 400:

- minimum y+: 4,973.75
- maximum y+: 201,939.88
- average y+: 55,157.20

## Conclusion

The mesh passes standard topological and geometric checks, but the first
wall-adjacent cells are far too large for the selected high-Reynolds |
