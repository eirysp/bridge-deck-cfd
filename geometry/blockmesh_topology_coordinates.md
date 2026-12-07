# Base-case blockMesh topology coordinates

## Domain limits

- x_min = -60.0 m
- x_max = 120.0 m
- y_min = 0.0 m
- y_max = 1.0 m
- z_min = -20.0 m
- z_max = 40.0 m

## Important x-coordinates

- x = 0.0 m
- x = 3.5 m
- x = 5.325 m
- x = 5.675 m
- x = 7.5 m
- x = 22.5 m
- x = 24.275 m
- x = 24.325 m
- x = 24.625 m
- x = 24.675 m
- x = 26.5 m
- x = 30.0 m

## Important z-coordinates

- z = 0.0 m
- z = 0.625 m
- z = 7.375 m
- z = 8.0 m
- z = 9.4 m

## Outer-domain refinement levels

Additional far-field levels:

- x = -60.0 m
- x = 120.0 m
- z = -20.0 m
- z = 40.0 m

## 2D extrusion

- y = 0.0 m: front, type empty
- y = 1.0 m: back, type empty
- one cell in the y-direction

## Perimeter source

The bridge perimeter is defined in:
geometry/base_case_surface_coordinates.md

The exact ordered perimeter is also used by: scripts/create_base_case_surface_polygon.py
