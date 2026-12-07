#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = ["gmsh>=4.12,<5", "shapely>=2,<3", "ezdxf>=1.2,<2"]
# ///
"""Mesh a STEP bridge cross-section directly for OpenFOAM v2606.

From a shell with OpenFOAM activated:
    python3 -m pip install gmsh shapely
    python3 mesh_bridge.py MyDeck.step -o MyDeck_case

Alternatively, uv run mesh_bridge.py MyDeck.step -o MyDeck_case installs the Python
dependencies automatically. Open MyDeck_case/deck.foam in ParaView and select
Surface With Edges. Run --help for axes, section location and other input formats.

Use a stationary, constant-span solid with one exterior perimeter. X is downwind,
Y spanwise and Z up by default. STEP uses its embedded units. Width and depth
print before meshing. Give a full section, including the slab and girders.
The block topology uses a coarse base mesh with wall functions and supports rectilinear decks and compatible straight-sided
inclines. Curved edges need a purpose-designed mapped layout. Open/disconnected
profiles, inverted cells and near-deck in-plane aspect ratios above 2 fail.

New cases start from uniform flow. They include editable boundaries, a 25 m/s
inlet, k-omega SST, fixed 1.5 ms starting settings, a 1 m span, and the original
9.4 m reference length and 9.4 m² force area for cross-design comparisons.
Recheck timestep sensitivity and grid convergence for each modified design.
"""

import argparse
from array import array
from bisect import bisect_right
from collections import defaultdict
import csv
import hashlib
from itertools import islice
import json
import math
from pathlib import Path
import re
import shutil
import struct
import subprocess


INITIAL_FIELDS = {
    "U": """FoamFile
{
    version     2.0;
    format      ascii;
    class       volVectorField;
    object      U;
}
// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

dimensions      [0 1 -1 0 0 0 0];

internalField   uniform (25 0 0);

boundaryField
{

    inlet   { type fixedValue; value uniform (25 0 0); }
    outlet  { type pressureInletOutletVelocity; value uniform (25 0 0); }
    deck    { type noSlip; }
    top          { type symmetryPlane; }
    bottom       { type symmetryPlane; }
    frontAndBack { type empty; }
}
""",
    "k": """FoamFile
{
 version 2.0; format ascii; class volScalarField; object k;
}

dimensions [0 2 -2 0 0 0 0];
internalField uniform 2.34375;
boundaryField
{
  inlet { type fixedValue; value $internalField; }
  outlet { type inletOutlet; inletValue $internalField; value $internalField; }
  deck { type kqRWallFunction; value $internalField; }
  "(top|bottom)" { type symmetryPlane; }
  frontAndBack { type empty; }
}
""",
    "nut": """FoamFile
{
 version 2.0; format ascii; class volScalarField; object nut;
}

dimensions [0 2 -1 0 0 0 0];
internalField uniform 0;
boundaryField
{
  inlet { type calculated; value $internalField; }
  outlet { type calculated; value $internalField; }
  deck { type nutkWallFunction; value $internalField; }
  "(top|bottom)" { type symmetryPlane; }
  frontAndBack { type empty; }
}
""",
    "omega": """FoamFile
{
 version 2.0; format ascii; class volScalarField; object omega;
}

dimensions [0 0 -1 0 0 0 0];
internalField uniform 2.795084972;
boundaryField
{
  inlet { type fixedValue; value $internalField; }
  outlet { type inletOutlet; inletValue $internalField; value $internalField; }
  deck { type omegaWallFunction; value $internalField; }
  "(top|bottom)" { type symmetryPlane; }
  frontAndBack { type empty; }
}
""",
    "p": """FoamFile
{
    version     2.0;
    format      ascii;
    class       volScalarField;
    object      p;
}
// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

dimensions      [0 2 -2 0 0 0 0];

internalField   uniform 0;

boundaryField
{

    inlet   { type zeroGradient; }
    outlet  { type fixedValue; value uniform 0; }
    deck    { type zeroGradient; }
    top          { type symmetryPlane; }
    bottom       { type symmetryPlane; }
    frontAndBack { type empty; }
}
""",
}


CASE_FILES = {
    "system/fvSchemes": """FoamFile
{
    version     2.0;
    format      ascii;
    class       dictionary;
    object      fvSchemes;
}
// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

ddtSchemes
{
    default         backward;
}

gradSchemes
{
    default         Gauss linear;
}

divSchemes
{
    default         none;

    div(phi,U)      bounded Gauss limitedLinearV 1;

    turbulence      bounded Gauss limitedLinear 1;
    div(phi,k)      $turbulence;
    div(phi,epsilon) $turbulence;
    div(phi,omega)  $turbulence;

    div(nonlinearStress) Gauss linear;
    div((nuEff*dev2(T(grad(U))))) Gauss linear;
}

laplacianSchemes
{
    default         Gauss linear corrected;
}

interpolationSchemes
{
    default         linear;
}

snGradSchemes
{
    default         corrected;
}

wallDist
{
    method          meshWave;
}
""",
    "system/fvSolution": """FoamFile
{
    version 2.0;
    format ascii;
    class dictionary;
    object fvSolution;
}

solvers
{
    p
    {
        solver          GAMG;
        tolerance       1e-6;
        relTol          0.01;
        smoother        DICGaussSeidel;
        directSolveCoarsest false;
        nCellsInCoarsestLevel 15;
        nPreSweeps 1;
        nPostSweeps 2;
    }
    Phi { $p; tolerance 1e-8; relTol 0; }
    pFinal
    {
        $p;
        relTol          0;
    }
    U { solver PBiCGStab; preconditioner DILU; tolerance 1e-6; relTol 0; }
    UFinal { solver PBiCGStab; preconditioner DILU; tolerance 1e-6; relTol 0; }
    "(k|omega)"
    {
        solver          smoothSolver;
        smoother        symGaussSeidel;
        tolerance       1e-6;
        relTol          0;
    }
    "(k|omega)Final"
    {
        solver smoothSolver; smoother symGaussSeidel; tolerance 1e-6; relTol 0;
    }
}

PIMPLE
{
    momentumPredictor     yes;
    nOuterCorrectors      3;
    nCorrectors           2;
    nNonOrthogonalCorrectors 1;
}

potentialFlow { nNonOrthogonalCorrectors 3; }
""",
    "system/decomposeParDict": """// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //
FoamFile
{
    version         2;
    format          ascii;
    class           dictionary;
    object          decomposeParDict;
}

numberOfSubdomains 8;

method          scotch;
""",
    "system/topoSetDict": """FoamFile
{
 version 2.0; format ascii; class dictionary; object topoSetDict;
}

actions
(
);
""",
    "system/refineMeshDict": """FoamFile
{
 version 2.0; format ascii; class dictionary; object refineMeshDict;
}

set none;
coordinateSystem global;
globalCoeffs {tan1 (1 0 0); tan2 (0 0 1);}
directions (tan1 tan2);
useHexTopology false;
geometricCut false;
writeMesh false;
""",
    "constant/transportProperties": """FoamFile
{
    version     2.0;
    format      ascii;
    class       dictionary;
    object      transportProperties;
}
// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

transportModel  Newtonian;

nu              1.46e-05;
""",
    "constant/turbulenceProperties": """FoamFile
{
 version 2.0; format ascii; class dictionary; object turbulenceProperties;
}
simulationType RAS;
RAS { RASModel kOmegaSST; turbulence on; printCoeffs on; }
""",
}


CONTROL = "// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //\nFoamFile\n{\n    version         2;\n    format          ascii;\n    class           dictionary;\n    object          controlDict;\n}\n\napplication     pimpleFoam;\n\nstartFrom       startTime;\n\nstartTime       30;\n\nstopAt          endTime;\n\nendTime         112.2;\n\ndeltaT          0.0015;\n\nadjustTimeStep  no;\n\nmaxCo           6;\n\nmaxDeltaT       0.0015;\n\nwriteControl    runTime;\n\nwriteInterval   8.22;\n\npurgeWrite      3;\n\nwriteFormat     binary;\n\nwritePrecision  11;\n\nwriteCompression off;\n\ntimeFormat      general;\n\ntimePrecision   10;\n\nrunTimeModifiable true;\n\nfunctions\n{\n    forces\n    {\n        type            forces;\n        libs            ( forces );\n        patches         ( deck );\n        log             false;\n        rho             rhoInf;\n        rhoInf          1.23;\n        CofR            ( 0 0 0 );\n        executeControl  writeTime;\n        writeFields     true;\n        writeControl    writeTime;\n    }\n    forceHistory\n    {\n        type            forces;\n        libs            ( forces );\n        patches         ( deck );\n        log             false;\n        rho             rhoInf;\n        rhoInf          1.23;\n        CofR            ( 0 0 0 );\n        writeFields     false;\n        writeControl    timeStep;\n        writeInterval   1;\n    }\n    forceCoeffs\n    {\n        type            forceCoeffs;\n        libs            ( forces );\n        patches         ( deck );\n        log             false;\n        rho             rhoInf;\n        rhoInf          1.23;\n        CofR            ( 0 0 0 );\n        liftDir         ( 0 0 1 );\n        dragDir         ( 1 0 0 );\n        pitchAxis       ( 0 1 0 );\n        magUInf         25;\n        lRef            9.4;\n        Aref            9.4;\n        writeControl    timeStep;\n        writeInterval   1;\n    }\n    surfacePressure\n    {\n        type            patchProbes;\n        libs            ( sampling );\n        patch           deck;\n        fields          ( p );\n        writeControl    runTime;\n        writeInterval   0.0075;\n        probeLocations  ( );\n    }\n    wakeProfiles\n    {\n        type            probes;\n        libs            ( sampling );\n        fields          ( U );\n        writeControl    runTime;\n        writeInterval   0.1;\n        probeLocations  ( );\n    }\n    wallUnits\n    {\n        type            yPlus;\n        libs            ( fieldFunctionObjects );\n        executeControl  writeTime;\n        writeControl    writeTime;\n    }\n    deckFace_min\n    {\n        type            surfaceFieldValue;\n        libs            ( fieldFunctionObjects );\n        regionType      patch;\n        name            deck;\n        operation       min;\n        fields          ( p );\n        writeFields     false;\n        log             false;\n        writeControl    timeStep;\n        writeInterval   1;\n        writePrecision  11;\n    }\n    deckFace_max\n    {\n        type            surfaceFieldValue;\n        libs            ( fieldFunctionObjects );\n        regionType      patch;\n        name            deck;\n        operation       max;\n        fields          ( p );\n        writeFields     false;\n        log             false;\n        writeControl    timeStep;\n        writeInterval   1;\n        writePrecision  11;\n    }\n}\n"


def header(name, kind="dictionary"):
    return (
        f"FoamFile\n{{\n version 2.0; format ascii; class {kind}; object {name};\n}}\n"
    )


def labels(ids):
    return "(" + " ".join(map(str, ids)) + ")"


def mesh(x_grid, z_grid, is_fluid):
    x, x_counts, x_grading = x_grid
    z, z_counts, z_grading = z_grid
    nx = x_counts
    nz = z_counts
    cells = {
        (i, j)
        for i in range(len(nx))
        for j in range(len(nz))
        if is_fluid((x[i] + x[i + 1]) / 2, (z[j] + z[j + 1]) / 2)
    }
    patches = {
        p: [] for p in ("inlet", "outlet", "bottom", "top", "deck", "frontAndBack")
    }
    types = {
        "bottom": "symmetryPlane",
        "top": "symmetryPlane",
        "deck": "wall",
        "frontAndBack": "empty",
    }
    verts, blocks = {}, []
    for i, j in sorted(cells):
        ids = []
        for k, y, h in [
            (0, -0.5, 0),
            (1, -0.5, 0),
            (1, 0.5, 0),
            (0, 0.5, 0),
            (0, -0.5, 1),
            (1, -0.5, 1),
            (1, 0.5, 1),
            (0, 0.5, 1),
        ]:
            xx, zz = x[i + k], z[j + h]
            point = (xx, y, zz)
            ids.append(verts.setdefault(point, len(verts)))
        blocks.append(
            f"hex {labels(ids)} ({nx[i]} 1 {nz[j]}) simpleGrading ({x_grading[i]} 1 {z_grading[j]})"
        )
        for face in ((0, 1, 5, 4), (3, 7, 6, 2)):
            patches["frontAndBack"].append(labels(ids[n] for n in face))
        for di, dj, boundary, patch, face in [
            (-1, 0, i == 0, "inlet", (0, 4, 7, 3)),
            (1, 0, i == len(nx) - 1, "outlet", (1, 2, 6, 5)),
            (0, -1, j == 0, "bottom", (0, 3, 2, 1)),
            (0, 1, j == len(nz) - 1, "top", (4, 5, 6, 7)),
        ]:
            if (i + di, j + dj) not in cells:
                patches[patch if boundary else "deck"].append(
                    labels(ids[n] for n in face)
                )
    lines = [
        header("blockMeshDict"),
        "scale 1;",
        "vertices",
        "(",
        *(f"({x:.10g} {y} {z:.10g})" for x, y, z in verts),
        ");",
        "blocks",
        "(",
        *blocks,
        ");",
        "boundary",
        "(",
    ]
    for name, faces in patches.items():
        lines.extend(
            [
                name,
                "{",
                f"type {types.get(name, 'patch')};",
                "faces",
                "(",
                *faces,
                ");",
                "}",
            ]
        )
    return "\n".join([*lines, ");", ""])


def list_data(path):
    with path.open() as f:
        for line in f:
            if line.strip().isdigit():
                n = int(line.strip())
                if next(f).strip() != "(":
                    raise ValueError(path)
                yield from islice(f, n)
                return
        raise ValueError(path)


def audit(case, bounds):
    left, right, bottom, top = bounds
    poly = case / "constant/polyMesh"
    boundary = (poly / "boundary").read_text()
    patch = re.search(r"frontAndBack\s*\{(.*?)\}", boundary, re.S)[1]
    start = int(re.search(r"startFace\s+(\d+)", patch)[1])
    count = int(re.search(r"nFaces\s+(\d+)", patch)[1])
    x, y, z = array("d"), array("d"), array("d")
    for line in list_data(poly / "points"):
        a, b, c = map(float, line.strip()[1:-1].split())
        x.append(a)
        y.append(b)
        z.append(c)
    flagfile = poly / "sets/concaveCells"
    flagged = set(map(int, list_data(flagfile))) if flagfile.exists() else set()
    split = set()
    near = []
    worst = 0.0
    total = 0
    smallest = 1e9
    largest = 0
    for line, owner in zip(
        islice(list_data(poly / "faces"), start, start + count),
        islice(list_data(poly / "owner"), start, start + count),
    ):
        ids = list(map(int, line.split("(")[1].split(")")[0].split()))
        if y[ids[0]] < 0:
            continue
        total += 1
        xmin, xmax = min(x[i] for i in ids), max(x[i] for i in ids)
        zmin, zmax = min(z[i] for i in ids), max(z[i] for i in ids)
        # Each extruded cell must be a convex trapezoid, possibly with collinear
        # face subdivisions where refinement or far-field merging changes level.
        tol = 2e-7
        bxs = [x[i] for i in ids if abs(z[i] - zmin) < tol]
        txs = [x[i] for i in ids if abs(z[i] - zmax) < tol]
        bl, br, tl, tr = min(bxs), max(bxs), min(txs), max(txs)
        dz = zmax - zmin
        if min(br - bl, tr - tl, dz) <= 0:
            raise ValueError(("inverted cell", owner))
        perimeter = 0.0
        pairs = list(zip(ids, ids[1:] + ids[:1]))
        for i, j in pairs:
            perimeter += math.hypot(x[j] - x[i], z[j] - z[i])
        expected = (
            (br - bl) + (tr - tl) + math.hypot(tl - bl, dz) + math.hypot(tr - br, dz)
        )
        if abs(expected - perimeter) > 1e-6:
            raise ValueError(("non-convex or non-collinear face", owner))
        if len(ids) > 4:
            split.add(int(owner))
        if (
            xmax <= left - 1
            or xmin >= right + 1
            or zmax <= bottom - 1
            or zmin >= top + 1
        ):
            continue
        for width in (br - bl, tr - tl):
            for shift in (tl - bl, tr - br):
                # Singular-value ratio of the two in-plane edge vectors.
                q = (width**2 + dz**2 + shift**2) / (2 * width * dz)
                ar = q + math.sqrt(max(0.0, q * q - 1.0))
                worst = max(worst, ar)
                smallest = min(smallest, width, math.hypot(shift, dz))
                largest = max(largest, width, math.hypot(shift, dz))
        near.append(tuple(round(a, 7) for a in (xmin, xmax, zmin, zmax)))
    if 2 * total != count or not near:
        raise ValueError("Unexpected front/back topology or empty deck audit region.")
    if worst > 2.00001:
        raise ValueError(
            f"Near-deck in-plane aspect ratio {worst:.4f} exceeds 2. Refine or adjust the block layout for this section; see log.checkMesh."
        )
    full = (case / "log.checkMesh").read_text()
    if "Mesh OK." not in full:
        if "Failed 1 mesh checks." not in full or not flagged or flagged != split:
            raise ValueError("Unexpected extended checkMesh result")
    h = hashlib.sha256()
    for cell in sorted(near):
        h.update(str(cell).encode())
    result = dict(
        coplanar_transition_cells=len(split),
        cells=total,
        near_deck_cells=len(near),
        maximum_in_plane_aspect_ratio=worst,
        minimum_in_plane_edge_m=smallest,
        maximum_in_plane_edge_in_band_m=largest,
        near_deck_hash=h.hexdigest(),
    )
    (case / "mesh-audit.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result))


def interpolate(points, x):
    i = max(0, min(bisect_right(points, (x, float("inf"))) - 1, len(points) - 2))
    (a, v), (b, w) = points[i : i + 2]
    return v + (w - v) * (x - a) / (b - a)


def validate(path):
    def turn(a, b, c):
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])

    edges = list(zip(path, path[1:]))
    if abs(sum(a[0] * b[1] - a[1] * b[0] for a, b in edges)) < 1e-9:
        raise ValueError("Zero section area")
    for i, (a, b) in enumerate(edges):
        for j in range(i + 2, len(edges)):
            if i == 0 and j == len(edges) - 1:
                continue
            c, d = edges[j]
            if any(
                max(a[k], b[k]) < min(c[k], d[k]) or max(c[k], d[k]) < min(a[k], b[k])
                for k in (0, 1)
            ):
                continue
            if (
                turn(a, b, c) * turn(a, b, d) <= 0
                and turn(c, d, a) * turn(c, d, b) <= 0
            ):
                raise ValueError(
                    f"Outline edges {i} and {j} intersect; use the wetted exterior only."
                )


def logical_section(path):
    validate(path)
    if all(a[0] == b[0] or a[1] == b[1] for a, b in zip(path, path[1:])):
        return path, []
    vertices = path[:-1]
    n = len(vertices)
    links = [i for i in range(n) if vertices[i][1] == vertices[(i + 1) % n][1]]
    if len(links) < 2:
        raise ValueError("This block layout needs at least two horizontal ledges.")
    logical = list(vertices)
    chains = []
    for j in links:
        i = (j + 1) % n
        chain = [i]
        while i not in links:
            i = (i + 1) % n
            chain.append(i)
        if len(chain) < 2:
            raise ValueError("Remove intermediate collinear horizontal vertices.")
        zs = [vertices[k][1] for k in chain]
        if not (
            all(a < b for a, b in zip(zs, zs[1:]))
            or all(a > b for a, b in zip(zs, zs[1:]))
        ):
            raise ValueError(
                "A side doubles back in elevation; split the section into a custom block layout."
            )
        x = round(
            (min(vertices[k][0] for k in chain) + max(vertices[k][0] for k in chain))
            / 2,
            9,
        )
        for k in chain:
            logical[k] = (x, vertices[k][1])
        chains.append((x, sorted((vertices[k][1], vertices[k][0]) for k in chain)))
    logical.append(logical[0])
    validate(logical)
    xs = [p[0] for p in logical]
    zs = sorted(set(p[1] for p in logical))
    left = min(xs) - 25
    right = max(xs) + 55
    rows = []
    for z in [zs[0] - 20.6, *zs, zs[-1] + 20]:
        anchors = {left: 0.0, right: 0.0}
        for x, curve in chains:
            if curve[0][0] <= z <= curve[-1][0]:
                dx = interpolate(curve, z) - x
                if x in anchors and abs(anchors[x] - dx) > 1e-7:
                    raise ValueError(
                        "Conflicting side positions on a logical grid line."
                    )
                anchors[x] = dx
        row = sorted(anchors.items())
        if any(a + u >= b + v for (a, u), (b, v) in zip(row, row[1:])):
            raise ValueError("The inclined faces cross in the logical block layout.")
        rows.append((z, row))
    return logical, rows


def move_points(case, mapping):
    if not mapping:
        return
    poly = case / "constant/polyMesh/points"
    data = poly.read_text()
    match = re.search(r"(?m)^([0-9]+)\s*\n\(\n", data)
    count = int(match[1])
    start = match.end()
    end = data.index("\n)", start)
    levels = [r[0] for r in mapping]
    data_rows = data[start:end].splitlines()
    assert len(data_rows) == count
    shifted = []
    for line in data_rows:
        x, y, z = map(float, line.strip()[1:-1].split())
        if (
            levels[0] < z < levels[-1]
            and mapping[0][1][0][0] < x < mapping[0][1][-1][0]
        ):
            i = bisect_right(levels, z) - 1
            z0, row0 = mapping[i]
            z1, row1 = mapping[i + 1]
            a, b = (
                interpolate([tuple(q) for q in row0], x),
                interpolate([tuple(q) for q in row1], x),
            )
            x += a + (b - a) * (z - z0) / (z1 - z0)
        shifted.append(f"({x:.12g} {y:.12g} {z:.12g})")
    poly.write_text(data[:start] + "\n".join(shifted) + data[end:])


def outer_faces(case, centre_z, depth):
    poly = case / "constant/polyMesh"
    x, z = array("d"), array("d")
    for line in list_data(poly / "points"):
        a, _, b = map(float, line.strip()[1:-1].split())
        x.append(a)
        z.append(b)
    boundary = (poly / "boundary").read_text()
    internal = int(re.search(r"startFace\s+(\d+)", boundary)[1])
    rows = defaultdict(list)
    for index, line in enumerate(islice(list_data(poly / "faces"), internal)):
        ids = list(map(int, line.partition("(")[2].partition(")")[0].split()))
        if any(x[i] != x[ids[0]] for i in ids[1:]):
            continue
        lo, hi = min(z[i] for i in ids), max(z[i] for i in ids)
        if (
            lo < centre_z < hi
            or min(abs(lo - centre_z), abs(hi - centre_z)) < 4 * depth
        ):
            continue
        rows[lo, hi].append((x[ids[0]], index))
    remove = []
    from_width = None
    for (lo, hi), faces in rows.items():
        faces.sort()
        edges = [-225.0] + [a for a, _ in faces] + [450.0]
        if from_width is None:
            from_width = len(edges)
        assert len(edges) == from_width == len(set(edges))
        distance = min(abs(lo - centre_z), abs(hi - centre_z))
        grouping = 2 ** sum(
            distance >= v * depth / 9.4 for v in [37.6, 52, 75, 105, 150]
        )

        def merge(start, n):
            if n < 2:
                return
            if start + n < len(edges) and edges[start + n] - edges[start] <= 2 * (
                hi - lo
            ):
                remove.extend(faces[j - 1][1] for j in range(start + 1, start + n))
                return
            merge(start, n // 2)
            if start + n // 2 < len(edges) - 1:
                merge(start + n // 2, n // 2)

        for start in range(0, len(edges) - 1, grouping):
            merge(start, grouping)
    if not remove or len(remove) != len(set(remove)):
        raise ValueError(
            "Invalid far-field merge set. Review section extents and domain bounds."
        )
    sets = poly / "sets"
    sets.mkdir(exist_ok=True)
    with (sets / "outerMerge").open("w") as f:
        f.write(
            "FoamFile\n{version 2.0; format ascii; class faceSet; object outerMerge;}\n"
        )
        f.write(f"{len(remove)}\n(\n")
        f.writelines(f"{i}\n" for i in sorted(remove))
        f.write(")\n")


def dxf_segments(file, units, layer):
    import ezdxf

    doc = ezdxf.readfile(file)
    if units is None:
        units = {4: "mm", 6: "m"}.get(doc.header.get("$INSUNITS", 0))
    if units is None:
        raise ValueError("DXF units unknown. Supply --units m or --units mm.")
    scale = 1 if units == "m" else 0.001
    result = []
    for e in doc.modelspace():
        if layer and e.dxf.layer != layer:
            continue
        kind = e.dxftype()
        if kind == "LINE":
            pts = [e.dxf.start, e.dxf.end]
        elif kind == "LWPOLYLINE":
            if e.has_arc:
                raise ValueError(
                    "Export straight segments or an intentionally faceted perimeter."
                )
            pts = list(e.get_points("xy"))
            if e.closed:
                pts.append(pts[0])
        elif kind == "POLYLINE" and e.is_2d_polyline:
            if any(abs(v.dxf.get("bulge", 0.0)) > 1e-12 for v in e.vertices):
                raise ValueError("Faceting is required for curved edges.")
            pts = list(e.points())
            if e.is_closed:
                pts.append(pts[0])
        elif kind in ("TEXT", "MTEXT", "DIMENSION", "POINT"):
            continue
        else:
            raise ValueError(
                f"Unsupported DXF entity {kind}. Export only the section outline or choose --layer."
            )
        for a, b in zip(pts, pts[1:]):
            result.append(((a[0] * scale, a[1] * scale), (b[0] * scale, b[1] * scale)))
    return result


def step_segments(file, axes, station):
    import gmsh

    gmsh.initialize()
    try:
        gmsh.option.setNumber("General.Terminal", 0)
        gmsh.option.setString("Geometry.OCCTargetUnit", "M")
        gmsh.model.add("section")
        occ = gmsh.model.occ
        volumes = [q for q in occ.importShapes(str(file)) if q[0] == 3]
        if not volumes:
            raise ValueError("STEP must contain a solid.")
        if len(volumes) > 1:
            volumes, _ = occ.fuse(volumes[:1], volumes[1:])
        occ.synchronize()
        lohi = gmsh.model.getBoundingBox(-1, -1)
        a, b = axes
        k = 3 - a - b
        mid = (lohi[k] + lohi[3 + k]) / 2 if station is None else station
        margin = max(lohi[i + 3] - lohi[i] for i in range(3)) * 0.05
        points = []
        for va, vb in [(0, 0), (1, 0), (1, 1), (0, 1)]:
            p = [0.0, 0.0, 0.0]
            p[k] = mid
            for axis, high in ((a, va), (b, vb)):
                p[axis] = lohi[axis + 3] + margin if high else lohi[axis] - margin
            points.append(occ.addPoint(*p))
        lines = [occ.addLine(points[i], points[(i + 1) % 4]) for i in range(4)]
        face = occ.addPlaneSurface([occ.addCurveLoop(lines)])
        sections, _ = occ.intersect(volumes, [(2, face)])
        occ.synchronize()
        curves = gmsh.model.getBoundary(
            [q for q in sections if q[0] == 2], oriented=False
        )
        result = []
        for dim, tag in curves:
            if dim != 1:
                continue
            if gmsh.model.getType(dim, tag) != "Line":
                raise ValueError(
                    "Curved STEP edge. Export an intentionally faceted section or supply a dedicated curved block layout."
                )
            pts = gmsh.model.getBoundary([(dim, tag)], oriented=False)
            if len(pts) != 2:
                raise ValueError("Expected two endpoints on a straight STEP edge.")
            xyz = [gmsh.model.getValue(0, p, []) for _, p in pts]
            result.append([(v[a], v[b]) for v in xyz])
        return result
    finally:
        gmsh.finalize()


def stl_segments(file, axes, units, station):
    if not units:
        raise ValueError("STL has no unit metadata. Supply --units m or --units mm.")
    scale = 1 if units == "m" else 0.001
    raw = file.read_bytes()
    n = struct.unpack_from("<I", raw, 80)[0] if len(raw) >= 84 else 0
    if len(raw) == 84 + 50 * n:
        triangles = [
            tuple(
                struct.unpack_from("<3f", raw, 84 + 50 * i + 12 + 12 * j)
                for j in range(3)
            )
            for i in range(n)
        ]
    else:
        pts = [
            tuple(map(float, v.split()))
            for v in re.findall(rb"(?im)^\s*vertex\s+([^\r\n]+)", raw)
        ]
        if not pts or len(pts) % 3:
            raise ValueError("Invalid STL triangles.")
        triangles = [pts[i : i + 3] for i in range(0, len(pts), 3)]
    a, b = axes
    k = 3 - a - b
    coords = [v[k] for t in triangles for v in t]
    cut = (min(coords) + max(coords)) / 2 if station is None else station / scale
    result = []
    for tri in triangles:
        hits = []
        for v, w in zip(tri, (*tri[1:], tri[0])):
            if (v[k] <= cut < w[k]) or (w[k] <= cut < v[k]):
                u = (cut - v[k]) / (w[k] - v[k])
                hits.append(tuple((v[j] + u * (w[j] - v[j])) * scale for j in (a, b)))
        if len(hits) == 2 and hits[0] != hits[1]:
            result.append(hits)
    return result


def exterior(segments):
    from shapely.geometry import LineString, Point, Polygon
    from shapely.ops import polygonize_full, unary_union

    lines = []
    for a, b in segments:
        a, b = [tuple(round(float(v), 7) for v in p) for p in (a, b)]
        if a != b:
            lines.append(LineString([a, b]))
    if not lines:
        raise ValueError(
            "The section is empty. Check the axes, cut location and CAD units."
        )
    faces, cuts, dangles, invalid = polygonize_full(unary_union(lines))
    if any(not x.is_empty for x in (cuts, dangles, invalid)):
        raise ValueError(
            "Open, dangling or invalid section edges. Export a closed exterior."
        )
    area = unary_union(list(faces.geoms))
    if area.geom_type != "Polygon":
        raise ValueError(
            "Expected one connected wetted exterior; combine the entire deck before exporting."
        )
    coords = list(
        Polygon(area.exterior).simplify(2e-7, preserve_topology=True).exterior.coords
    )[:-1]
    # Remove redundant collinear vertices including the closing vertex of the ring.
    i = 0
    while i < len(coords) and len(coords) > 3:
        a, b, c = coords[i - 1], coords[i], coords[(i + 1) % len(coords)]
        if LineString([a, c]).distance(Point(b)) < 1e-7:
            del coords[i]
            i = max(0, i - 1)
        else:
            i += 1
    if Polygon(coords).exterior.is_ccw:
        coords.reverse()
    i = min(range(len(coords)), key=lambda k: (-coords[k][1], coords[k][0]))
    return coords[i:] + coords[:i] + [coords[i]]


def scaled_axis(bounds, intervals):
    counts, grading = [], []
    for a, b, (first, last) in zip(bounds, bounds[1:], intervals):
        if b <= a:
            raise ValueError(
                "Section is too large or too far from the baseline origin for this domain."
            )
        mean = first if first == last else (last - first) / math.log(last / first)
        counts.append(max(1, round((b - a) * 2**-0.5 / mean)))
        grading.append(last / first)
    if len(intervals) != len(bounds) - 1:
        raise ValueError("Missing mesh grading interval")
    return bounds, counts, grading


def bounds_of(path):
    x, z = zip(*path)
    return min(x), max(x), min(z), max(z)


def inside(x, z, path):
    return (
        sum(
            (a[1] > z) != (b[1] > z)
            and x < a[0] + (z - a[1]) * (b[0] - a[0]) / (b[1] - a[1])
            for a, b in zip(path, path[1:])
        )
        % 2
        == 1
    )


def load_outline(file):
    pts = [tuple(map(float, p)) for p in json.loads(file.read_text())["outline_xz_m"]]
    if len(pts) < 4 or any(len(p) != 2 or not all(map(math.isfinite, p)) for p in pts):
        raise ValueError("Supply a finite closed outer perimeter in metres.")
    if pts[-1] != pts[0]:
        pts.append(pts[0])
    if len(set(pts[:-1])) != len(pts) - 1:
        raise ValueError("Repeated vertex in the exterior perimeter")
    return pts


def section_grid(path):
    xx = sorted({x for x, z in path})
    zz = sorted({z for x, z in path})
    l, r, b, t = bounds_of(path)
    xb = [-225, l - 25, l - 3, *xx, r + 3, r + 55, r + 141, r + 225, 450]
    zb = [-304.7, -204.7, b - 20.6, b - 2.6, *zz, t + 3, t + 20, 195.3, 295.3]
    # Coarse near-wall spacing: wall functions replace the extra refinement band.
    near = (1.0, 1.0)
    gx = (
        [(4, 0.7), (0.7, 0.175)]
        + [near] * (len(xx) + 1)
        + [(0.175, 0.28), (0.28, 0.45), (0.45, 1.3), (1.3, 4)]
    )
    gz = (
        [(4, 4), (4, 0.55), (0.55, 0.175)]
        + [near] * (len(zz) + 1)
        + [(0.175, 0.5), (0.5, 4), (4, 4)]
    )
    return scaled_axis(xb, gx), scaled_axis(zb, gz)


def make_probes(path, case, control):
    stations = []
    length = 0
    with (case / "surface-stations.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["station", "segment", "s_m", "x_m", "z_m"])
        for j, (a, b) in enumerate(zip(path, path[1:])):
            dx, dz = b[0] - a[0], b[1] - a[1]
            size = math.hypot(dx, dz)
            n = math.ceil(size / 0.25)
            for i in range(n):
                u = (i + 0.5) / n
                x, z = a[0] + u * dx, a[1] + u * dz
                w.writerow([len(stations), j, length + u * size, x, z])
                stations.append(f"({x:.9g} 0 {z:.9g})")
            length += size
    l, r, b, t = bounds_of(path)
    depth = t - b
    wake = [
        f"({r + d * depth:.9g} 0 {(t + b) / 2 + j * depth * 0.05:.9g})"
        for d in (1, 3, 5, 10)
        for j in range(-40, 41)
    ]
    probes = iter([stations, wake])
    control, n = re.subn(
        r"(?m)^(\s*probeLocations\s*)\([^;]*\);",
        lambda m: m[1] + "( " + " ".join(next(probes)) + " );",
        control,
    )
    assert n == 2
    return control


def prepare(case, path):
    logical, mapping = logical_section(path)
    gx, gz = section_grid(logical)
    if case.exists():
        raise FileExistsError(f"Choose a new output folder: {case}")
    case.mkdir(parents=True)
    (case / "0").mkdir()
    (case / "constant").mkdir()
    (case / "system").mkdir()
    for name, contents in CASE_FILES.items():
        (case / name).write_text(contents)
    dictionary = mesh(gx, gz, is_fluid=lambda x, z: not inside(x, z, logical))
    (case / "system/blockMeshDict").write_text(dictionary)
    control = CONTROL
    control = re.sub(r"(?m)^startTime\s+30;", "startTime       0;", control)
    # The meshing tools and the independent edge audit use high-precision ASCII.
    control = re.sub(r"(?m)^writeFormat\s+binary;", "writeFormat     ascii;", control)
    (case / "system/controlDict").write_text(make_probes(path, case, control))
    (case / "geometry.json").write_text(
        json.dumps(
            dict(outline_xz_m=path, logical_xz_m=logical, mapping=mapping), indent=2
        )
        + "\n"
    )


def check_wall(case, outline):
    """Verify the generated deck encloses the specified area and follows every straight CAD edge."""
    poly = case / "constant/polyMesh"
    patch = re.search(r"\bdeck\s*\{(.*?)\}", (poly / "boundary").read_text(), re.S)[1]
    start = int(re.search(r"startFace\s+(\d+)", patch)[1])
    count = int(re.search(r"nFaces\s+(\d+)", patch)[1])
    points = [
        tuple(map(float, line.strip()[1:-1].split()))
        for line in list_data(poly / "points")
    ]
    edges = list(zip(outline, outline[1:]))
    lengths = [math.dist(a, b) for a, b in edges]
    wetted = 0.0
    most_offset = 0.0
    for line in islice(list_data(poly / "faces"), start, start + count):
        ids = list(map(int, line.partition("(")[2].partition(")")[0].split()))
        coords = [(points[i][0], points[i][2]) for i in ids if points[i][1] > 0]
        if len(coords) != 2:
            raise ValueError(
                "Expected an extruded wall face with two positive-span vertices."
            )
        p, q = coords
        wetted += math.dist(p, q)
        best = float("inf")
        for (a, b), length in zip(edges, lengths):

            def distance(v):
                u = max(
                    0.0,
                    min(
                        1.0,
                        sum((v[k] - a[k]) * (b[k] - a[k]) for k in (0, 1)) / length**2,
                    ),
                )
                return math.hypot(
                    v[0] - a[0] - u * (b[0] - a[0]), v[1] - a[1] - u * (b[1] - a[1])
                )

            best = min(best, max(distance(p), distance(q)))
        most_offset = max(most_offset, best)
    if most_offset > 1e-6 or abs(wetted - sum(lengths)) > 1e-5:
        raise ValueError(
            f"Wall does not match the input CAD: offset {most_offset:g} m, perimeter {wetted:g} m."
        )
    return {
        "deck_faces": count,
        "max_wall_to_input_offset_m": most_offset,
        "wetted_perimeter_m": wetted,
    }


def call_foam(case, executable, args, log):
    dest = case / log
    with dest.open("w") as stream:
        run = subprocess.run(
            [executable, *args], cwd=case, stdout=stream, stderr=subprocess.STDOUT
        )
    if run.returncode:
        raise RuntimeError(
            f"{executable} failed. See {dest}.\n"
            + "\n".join(dest.read_text(errors="replace").splitlines()[-14:])
        )


def main():
    parser = argparse.ArgumentParser(
        description="Generate a one-cell-span OpenFOAM mesh for a prismatic bridge deck. The original section produces 187,352 cells."
    )
    parser.add_argument(
        "geometry",
        type=Path,
        help="STEP/STP solid, closed DXF section, STL solid or JSON outline in metres",
    )
    parser.add_argument(
        "-o", "--output", type=Path, help="Fresh case folder (default: INPUT_mesh)"
    )
    parser.add_argument(
        "--axes",
        choices=["xz", "xy", "yx", "yz", "zx", "zy"],
        default="xz",
        help="CAD axes corresponding to streamwise and vertical; default xz",
    )
    parser.add_argument(
        "--station",
        type=float,
        help="Spanwise cut coordinate in metres; default midspan",
    )
    parser.add_argument(
        "--units",
        choices=["m", "mm"],
        help="Required for STL; overrides DXF units. STEP reads its own units.",
    )
    parser.add_argument("--layer", help="Mesh only this DXF layer")
    parser.add_argument(
        "--keep-origin",
        action="store_true",
        help="Preserve the input origin. Default centres the section horizontally and sets its top to z=0.",
    )
    args = parser.parse_args()
    file = args.geometry.resolve()
    if not file.is_file():
        parser.error(f"Missing geometry file: {file}")
    case = (args.output or Path(file.stem + "_mesh")).resolve()
    if case.exists():
        parser.error(f"Choose a new output directory: {case}")
    commands = ["blockMesh", "removeFaces", "checkMesh"]
    missing = [name for name in commands if not shutil.which(name)]
    if missing:
        parser.error("Activate OpenFOAM v2606 first. Missing: " + ", ".join(missing))
    ext = file.suffix.lower()
    axes = tuple("xyz".index(c) for c in args.axes)
    if ext in (".step", ".stp"):
        if args.units:
            parser.error("STEP uses its own unit metadata.")
        path = exterior(step_segments(file, axes, args.station))
    elif ext == ".stl":
        path = exterior(stl_segments(file, axes, args.units, args.station))
    elif ext == ".dxf":
        path = exterior(dxf_segments(file, args.units, args.layer))
    elif ext == ".json":
        path = load_outline(file)
    else:
        parser.error("Recognised formats are STEP, STP, STL, DXF and JSON.")
    if not args.keep_origin:
        xs, zs = zip(*path)
        centre = (min(xs) + max(xs)) / 2
        top = max(zs)
        path = [(round(x - centre, 8), round(z - top, 8)) for x, z in path]
    bounds = bounds_of(path)
    left, right, bottom, top = bounds
    print(
        f"Section {right - left:g} m wide × {top - bottom:g} m deep. Generating {case}",
        flush=True,
    )
    prepare(case, path)
    call_foam(case, "blockMesh", [], "log.blockMesh")
    # No additional halo/refinement passes are applied around the bridge.
    # High-Reynolds-number wall functions are used instead; outer-face cleanup
    # remains part of the blockMesh topology workflow.
    outer_faces(case, (bottom + top) / 2, top - bottom)
    call_foam(case, "removeFaces", ["-overwrite", "outerMerge"], "log.removeFaces")
    move_points(case, json.loads((case / "geometry.json").read_text())["mapping"])
    call_foam(case, "checkMesh", [], "log.checkMesh.standard")
    if "Mesh OK." not in (case / "log.checkMesh.standard").read_text():
        raise RuntimeError(
            f"Standard mesh check failed. See {case}/log.checkMesh.standard."
        )
    call_foam(case, "checkMesh", ["-allGeometry", "-allTopology"], "log.checkMesh")
    audit(case, bounds)
    audit_path = case / "mesh-audit.json"
    result = json.loads(audit_path.read_text())
    result.update(check_wall(case, path))
    result["input_geometry"] = file.name
    result["domain_m"] = [675, 600, 1]
    result["near_deck_aspect_ratio_limit"] = 2
    result["openfoam_standard_check"] = "Mesh OK"
    result["extended_split_transition_count"] = result["coplanar_transition_cells"]
    result["reference_area_m2"] = 9.4
    audit_path.write_text(json.dumps(result, indent=2) + "\n")
    for filename, content in INITIAL_FIELDS.items():
        (case / "0" / filename).write_text(content)
    control = case / "system/controlDict"
    control.write_text(
        control.read_text().replace("writeFormat     ascii;", "writeFormat     binary;")
    )
    (case / "deck.foam").touch()
    print(
        f"Verified {result['cells']:,} cells; maximum near-deck in-plane aspect ratio {result['maximum_in_plane_aspect_ratio']:.3f}."
    )
    print(
        f"Open {case}/deck.foam in ParaView. Mesh diagnostics are in mesh-audit.json."
    )


if __name__ == "__main__":
    try:
        main()
    except (ValueError, RuntimeError, OSError, ImportError) as exc:
        raise SystemExit(str(exc))
