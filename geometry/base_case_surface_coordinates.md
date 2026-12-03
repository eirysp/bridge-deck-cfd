# Base-case bridge-surface coordinates

## Coordinate convention

- x: horizontal cross-sectional direction
- y: extrusion direction
- z: vertical direction
- wind direction: positive x
- deck centreline: x = 0
- computational extrusion: y = 0 to y = 1 m

## Main deck

- x_min = -15.0 m
- x_max = +15.0 m
- z_bottom = 0.0 m
- z_top = 1.4 m
- extrusion: y = 0 to y = 1 m

## Supporting I-shaped members

The two supporting members are centred at:

- left member: x = -9.5 m
- right member: x = +9.5 m

For each member:

- vertical support height: 8.0 m
- web thickness: 0.35 m
- flange width: 4.0 m
- flange thickness: 0.625 m
- extrusion: y = 0 to y = 1 m

## Base-case restrictions

- The complete base case must remain in every later concept.
- No base-case member dimensions may be changed.
- Additional members will be added only after the base-case CFD case works.

## Initial vertical-placement convention

For the first geometry model, the underside of the upper deck is taken as
z = 0 m.

- Upper deck: z = 0 to z = 1.4 m
- Upper I-beam flange: z = -0.625 to z = 0 m
- I-beam web: z = -8.625 to z = -0.625 m
- Lower I-beam flange: z = -9.25 to z = -8.625 m

The 8 m dimension is interpreted as the clear vertical web height between
the upper and lower flanges.

This is an initial geometric convention based on the coursework drawing and
will be checked visually before the surface mesh is generated.
