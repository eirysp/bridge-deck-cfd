#!/usr/bin/env python3
"""Generate the bridge-deck OBJ from the confirmed ordered x-z perimeter."""

from pathlib import Path


EXTRUSION_Y_MIN = 0.0
EXTRUSION_Y_MAX = 1.0

# Confirmed ordered perimeter in the x-z plane.
PERIMETER_XZ = [ (0.0, 9.4), (30.0, 9.4), (30.0, 8.0), (26.5, 8.0), (26.5, 
    7.375), (24.625, 7.375), (24.675, 0.625), (26.5, 0.625), (26.5, 0.0), 
    (22.5, 0.0), (22.5, 0.625), (24.325, 0.625), (24.275, 7.375), (22.5, 
    7.375), (22.5, 8.0), (7.5, 8.0), (7.5, 7.375), (5.675, 7.375), (5.675, 
    0.625), (7.5, 0.625), (7.5, 0.0), (3.5, 0.0), (3.5, 0.625), (5.325, 
    0.625), (5.325, 7.375), (3.5, 7.375), (3.5, 8.0), (0.0, 8.0),
]

OUTPUT = (
    Path(__file__).resolve().parents[1]
    / "cases"
    / "base_case"
    / "constant"
    / "triSurface"
    / "base_case_bridge.obj"
)


def signed_area(points):
    return 0.5 * sum(
        x0 * z1 - x1 * z0
        for (x0, z0), (x1, z1) in zip(points, points[1:] + points[:1])
    )


def cross(a, b, c):
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def point_in_triangle(point, a, b, c):
    c1 = cross(a, b, point)
    c2 = cross(b, c, point)
    c3 = cross(c, a, point)
    has_negative = c1 < -1e-12 or c2 < -1e-12 or c3 < -1e-12
    has_positive = c1 > 1e-12 or c2 > 1e-12 or c3 > 1e-12
    return not (has_negative and has_positive)


def triangulate_polygon(points):
    """Ear-clip a simple polygon and return local triangular indices."""
    if signed_area(points) == 0.0:
        raise ValueError("Perimeter has zero area.")

    # Ear clipping works with a counter-clockwise working copy.
    indices = list(range(len(points)))
    if signed_area(points) < 0.0:
        indices.reverse()

    triangles = []
    guard = 0
    while len(indices) > 3:
        guard += 1
        if guard > len(points) * len(points):
            raise ValueError("Could not triangulate perimeter; check ordering.")

        ear_found = False
        for position in range(len(indices)):
            previous = indices[position - 1]
            current = indices[position]
            following = indices[(position + 1) % len(indices)]
            a, b, c = points[previous], points[current], points[following]

            if cross(a, b, c) <= 1e-12:
                continue

            if any(
                point_in_triangle(points[index], a, b, c)
                for index in indices
                if index not in (previous, current, following)
            ):
                continue

            triangles.append((previous, current, following))
            del indices[position]
            ear_found = True
            break

        if not ear_found:
            raise ValueError("No ear found; perimeter may self-intersect.")

    triangles.append(tuple(indices))
    return triangles


def build_surface():
    points = PERIMETER_XZ
    cap_triangles = triangulate_polygon(points)
    count = len(points)

    vertices = [
        (x, EXTRUSION_Y_MIN, z) for x, z in points
    ] + [
        (x, EXTRUSION_Y_MAX, z) for x, z in points
    ]

    faces = []

    # End caps.
    # The perimeter is clockwise in the x-z plane.
    # At y = yMin, the outward normal is -y.
    # At y = yMax, the outward normal is +y.
    for i, j, k in cap_triangles:
    	faces.append((i, j, k))
    	faces.append((count + k, count + j, count + i))

    # Extruded perimeter faces.
    for i in range(count):
        j = (i + 1) % count
        faces.append((i, j, count + j, count + i))

    return vertices, faces


def write_obj(path, vertices, faces):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as file:
        file.write("# Base-case bridge-deck polygon extrusion\n")
        for x, y, z in vertices:
            file.write(f"v {x:.9g} {y:.9g} {z:.9g}\n")
        for face in faces:
            file.write("f " + " ".join(str(index + 1) for index in face) + "\n")


def main():
    if len(PERIMETER_XZ) < 3:
        raise ValueError("At least three perimeter vertices are required.")
    vertices, faces = build_surface()
    write_obj(OUTPUT, vertices, faces)
    print(f"Wrote {OUTPUT}")
    print(f"Perimeter vertices: {len(PERIMETER_XZ)}")
    print(f"OBJ vertices: {len(vertices)}")
    print(f"OBJ faces: {len(faces)}")
    print(f"Signed perimeter area: {signed_area(PERIMETER_XZ):.9g} m^2")


if __name__ == "__main__":
    main()
