#!/usr/bin/env python3
"""
Generate the base-case bridge-deck surface geometry.

Coordinate system:
    x: horizontal bridge cross-section
    y: extrusion direction, 0 <= y <= 1 m
    z: vertical direction

The geometry follows the confirmed coursework interpretation recorded in:
    geometry/base_case_surface_coordinates.md
"""

from pathlib import Path


# Confirmed base-case dimensions
DECK_WIDTH = 30.0
DECK_HEIGHT = 1.4
EXTRUSION_DEPTH = 1.0

WEB_THICKNESS = 0.35
FLANGE_WIDTH = 4.0
FLANGE_THICKNESS = 0.625

LEFT_BEAM_CENTRE = -9.5
RIGHT_BEAM_CENTRE = 9.5

# Confirmed vertical datum
Z_DECK_BOTTOM = 0.0
Z_DECK_TOP = Z_DECK_BOTTOM + DECK_HEIGHT

# Confirmed I-beam locations
BEAM_CENTRES = (
    LEFT_BEAM_CENTRE,
    RIGHT_BEAM_CENTRE,
)

# The confirmed 8 m support dimension is retained as a named parameter.
# Its geometric use will follow the agreed base-case interpretation.
IBEAM_VERTICAL_DIMENSION = 8.0

# Surface output
CASE_DIR = Path(__file__).resolve().parents[1] / "cases" / "base_case"
SURFACE_DIR = CASE_DIR / "constant" / "triSurface"
SURFACE_FILE = SURFACE_DIR / "base_case_bridge.obj"

def cuboid_vertices(x_min, x_max, y_min, y_max, z_min, z_max):
    """Return the eight vertices of a rectangular cuboid."""
    return [
        (x_min, y_min, z_min),
        (x_max, y_min, z_min),
        (x_max, y_max, z_min),
        (x_min, y_max, z_min),
        (x_min, y_min, z_max),
        (x_max, y_min, z_max),
        (x_max, y_max, z_max),
        (x_min, y_max, z_max),
    ]


def cuboid_faces(vertex_offset):
    """Return triangular faces for a cuboid surface."""
    v = [vertex_offset + i for i in range(8)]

    return [
        (v[0], v[1], v[2]),
        (v[0], v[2], v[3]),

        (v[4], v[6], v[5]),
        (v[4], v[7], v[6]),

        (v[0], v[4], v[5]),
        (v[0], v[5], v[1]),

        (v[1], v[5], v[6]),
        (v[1], v[6], v[2]),

        (v[2], v[6], v[7]),
        (v[2], v[7], v[3]),

        (v[3], v[7], v[4]),
        (v[3], v[4], v[0]),
    ]


def add_cuboid(vertices, faces, x_min, x_max, y_min, y_max, z_min, z_max):
    """Append one cuboid to the surface vertex and face lists."""
    vertex_offset = len(vertices)

    vertices.extend(
        cuboid_vertices(
            x_min=x_min,
            x_max=x_max,
            y_min=y_min,
            y_max=y_max,
            z_min=z_min,
            z_max=z_max,
        )
    )

    faces.extend(cuboid_faces(vertex_offset))

def build_deck(vertices, faces):
    """Add the upper rectangular bridge deck."""
    add_cuboid(
        vertices=vertices,
        faces=faces,
        x_min=-DECK_WIDTH / 2.0,
        x_max=DECK_WIDTH / 2.0,
        y_min=0.0,
        y_max=EXTRUSION_DEPTH,
        z_min=Z_DECK_BOTTOM,
        z_max=Z_DECK_TOP,
    )

def write_obj(path, vertices, faces):
    """Write vertices and triangular faces in Wavefront OBJ format."""
    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("w", encoding="utf-8") as file:
        file.write("# Base-case bridge-deck surface\n")

        for x, y, z in vertices:
            file.write(f"v {x:.9g} {y:.9g} {z:.9g}\n")

        for i, j, k in faces:
            file.write(f"f {i + 1} {j + 1} {k + 1}\n")


def main():
    vertices = []
    faces = []

    build_deck(vertices, faces)
    write_obj(SURFACE_FILE, vertices, faces)

    print(f"Wrote {SURFACE_FILE}")
    print(f"Vertices: {len(vertices)}")
    print(f"Triangles: {len(faces)}")


if __name__ == "__main__":
    main()

def build_ibeam(
    vertices,
    faces,
    centre_x,
    z_upper_flange_min,
    z_upper_flange_max,
    z_web_min,
    z_web_max,
    z_lower_flange_min,
    z_lower_flange_max,
):
    """Add one solid I-shaped supporting member."""

    # Upper flange
    add_cuboid(
        vertices=vertices,
        faces=faces,
        x_min=centre_x - FLANGE_WIDTH / 2.0,
        x_max=centre_x + FLANGE_WIDTH / 2.0,
        y_min=0.0,
        y_max=EXTRUSION_DEPTH,
        z_min=z_upper_flange_min,
        z_max=z_upper_flange_max,
    )

    # Web
    add_cuboid(
        vertices=vertices,
        faces=faces,
        x_min=centre_x - WEB_THICKNESS / 2.0,
        x_max=centre_x + WEB_THICKNESS / 2.0,
        y_min=0.0,
        y_max=EXTRUSION_DEPTH,
        z_min=z_web_min,
        z_max=z_web_max,
    )

    # Lower flange
    add_cuboid(
        vertices=vertices,
        faces=faces,
        x_min=centre_x - FLANGE_WIDTH / 2.0,
        x_max=centre_x + FLANGE_WIDTH / 2.0,
        y_min=0.0,
        y_max=EXTRUSION_DEPTH,
        z_min=z_lower_flange_min,
        z_max=z_lower_flange_max,
    )

# Confirmed support geometry.
#
# These six elevations must be filled from the confirmed base-case
# interpretation before the final OBJ is generated.
Z_UPPER_FLANGE_MIN = None
Z_UPPER_FLANGE_MAX = None
Z_WEB_MIN = None
Z_WEB_MAX = None
Z_LOWER_FLANGE_MIN = None
Z_LOWER_FLANGE_MAX = None

def build_base_case(vertices, faces):
    """Build the complete base-case bridge surface."""

    build_deck(vertices, faces)

    for centre_x in BEAM_CENTRES:
        build_ibeam(
            vertices=vertices,
            faces=faces,
            centre_x=centre_x,
            z_upper_flange_min=Z_UPPER_FLANGE_MIN,
            z_upper_flange_max=Z_UPPER_FLANGE_MAX,
            z_web_min=Z_WEB_MIN,
            z_web_max=Z_WEB_MAX,
            z_lower_flange_min=Z_LOWER_FLANGE_MIN,
            z_lower_flange_max=Z_LOWER_FLANGE_MAX,
        )


def validate_parameters():
    """Check that the geometry parameters are physically usable."""

    positive_parameters = {
        "DECK_WIDTH": DECK_WIDTH,
        "DECK_HEIGHT": DECK_HEIGHT,
        "EXTRUSION_DEPTH": EXTRUSION_DEPTH,
        "WEB_THICKNESS": WEB_THICKNESS,
        "FLANGE_WIDTH": FLANGE_WIDTH,
        "FLANGE_THICKNESS": FLANGE_THICKNESS,
        "IBEAM_VERTICAL_DIMENSION": IBEAM_VERTICAL_DIMENSION,
    }

    for name, value in positive_parameters.items():
        if value <= 0.0:
            raise ValueError(f"{name} must be positive, got {value}")

    if not 0.0 < Z_DECK_TOP:
        raise ValueError("The deck top must be above the deck bottom.")

    if len(BEAM_CENTRES) != 2:
        raise ValueError("The base case must contain two I-beam supports.")

    elevations = {
        "Z_UPPER_FLANGE_MIN": Z_UPPER_FLANGE_MIN,
        "Z_UPPER_FLANGE_MAX": Z_UPPER_FLANGE_MAX,
        "Z_WEB_MIN": Z_WEB_MIN,
        "Z_WEB_MAX": Z_WEB_MAX,
        "Z_LOWER_FLANGE_MIN": Z_LOWER_FLANGE_MIN,
        "Z_LOWER_FLANGE_MAX": Z_LOWER_FLANGE_MAX,
    }

    if any(value is None for value in elevations.values()):
        raise ValueError(
            "Fill the six confirmed I-beam elevations before generating "
            "the complete base-case OBJ."
        )

    if not Z_UPPER_FLANGE_MIN < Z_UPPER_FLANGE_MAX:
        raise ValueError("Upper-flange elevations are invalid.")

    if not Z_WEB_MIN < Z_WEB_MAX:
        raise ValueError("Web elevations are invalid.")

    if not Z_LOWER_FLANGE_MIN < Z_LOWER_FLANGE_MAX:
        raise ValueError("Lower-flange elevations are invalid.")

    if Z_WEB_MAX > Z_UPPER_FLANGE_MIN:
        raise ValueError("The web must not extend above the upper flange.")

    if Z_LOWER_FLANGE_MAX > Z_WEB_MIN:
        raise ValueError("The lower flange must not extend into the web.")


def main():
    """Generate and write the complete base-case surface."""

    validate_parameters()

    vertices = []
    faces = []

    build_base_case(vertices, faces)
    write_obj(SURFACE_FILE, vertices, faces)

    print(f"Wrote {SURFACE_FILE}")
    print(f"Vertices: {len(vertices)}")
    print(f"Triangles: {len(faces)}")


if __name__ == "__main__":
    main()
