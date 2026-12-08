# Original refined mesh diagnostic

## Generator

- File: `mesh_bridge_final.py`
- Workflow:
  - `blockMesh`
  - `topoSet`
  - `refineMesh`
  - `removeFaces`
  - `checkMesh`

## Generated mesh

- Case: `base_case_mesh_final`
- Hexahedral cells: 183,166
- Polyhedral cells: 4,227
- Prisms: 0
- Tetrahedra: 0
- Concave cells: 4,227
- Mesh status: rejected

## Reason for rejection

`checkMesh` reported:

```text
***Concave cells ... number of cells: 4227
Failed 1 mesh checks.

