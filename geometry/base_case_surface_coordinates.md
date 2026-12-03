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

## Confirmed vertical-dimension interpretation

The underside/base of the upper rectangular deck is the datum:

- deck underside: z = 0 m
- upper deck: z = 0 to z = 1.4 m
- I-beam vertical dimension: 8.0 m
- the 8.0 m dimension is measured from the base of the entire deck to the
  base of the upper rectangular I-beam flange/top of the I-beam web region
- upper and lower flange thickness: 0.625 m
- web thickness: 0.35 m
- flange width: 4.0 m

The 8.0 m dimension is not interpreted as the clear web height.
