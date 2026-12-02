# Base-case computational domain

## Initial domain dimensions

The initial computational domain is a two-dimensional x-z external-flow domain
extruded by 1 m in the y-direction.

- x_min = -60 m
- x_max = 120 m
- y_min = 0 m
- y_max = 1 m
- z_min = -20 m
- z_max = 40 m

## Derived dimensions

- Streamwise length: 180 m
- Vertical height: 60 m
- Extrusion depth: 1 m
- Upstream distance from the bridge reference location: 60 m
- Downstream distance from the bridge reference location: 120 m

## Boundary interpretation

- inlet: x = -60 m
- outlet: x = 120 m
- front: y = 0 m, type empty
- back: y = 1 m, type empty
- top: z = 40 m, initially considered as symmetry/slip
- bottom/far-field: z = -20 m, initially considered as symmetry/slip
- bridge surfaces: wall patches with no-slip velocity

## Purpose

These dimensions provide an initial coarse external-flow domain for the base-case
bridge-deck simulation. Domain-size sensitivity will be checked later because
external boundaries can influence drag, lift and wake development.

## Sources

- CIVE70074 bridge-deck coursework brief, Task 6(c), p. 2.
- CIVE70074 CFD Application notes, L02, pp. 25-30.
- CIVE70074 CFD Application notes, L05, pp. 27-33.
