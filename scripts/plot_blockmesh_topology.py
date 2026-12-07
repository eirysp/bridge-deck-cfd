from pathlib import Path

import matplotlib.pyplot as plt


PERIMETER = [
    (0.0, 9.4),
    (30.0, 9.4),
    (30.0, 8.0),
    (26.5, 8.0),
    (26.5, 7.375),
    (24.625, 7.375),
    (24.675, 0.625),
    (26.5, 0.625),
    (26.5, 0.0),
    (22.5, 0.0),
    (22.5, 0.625),
    (24.325, 0.625),
    (24.275, 7.375),
    (22.5, 7.375),
    (22.5, 8.0),
    (7.5, 8.0),
    (7.5, 7.375),
    (5.675, 7.375),
    (5.675, 0.625),
    (7.5, 0.625),
    (7.5, 0.0),
    (3.5, 0.0),
    (3.5, 0.625),
    (5.325, 0.625),
    (5.325, 7.375),
    (3.5, 7.375),
    (3.5, 8.0),
    (0.0, 8.0),
]

X_LEVELS = [-60.0, 0.0, 3.5, 5.325, 5.675, 7.5,
            22.5, 24.275, 24.325, 24.625, 24.675, 26.5, 30.0, 120.0]

Z_LEVELS = [-20.0, 0.0, 0.625, 7.375, 8.0, 9.4, 40.0]

output = Path("geometry/blockmesh_topology.png")
output.parent.mkdir(parents=True, exist_ok=True)

closed = PERIMETER + [PERIMETER[0]]
x_values, z_values = zip(*closed)

fig, ax = plt.subplots(figsize=(16, 8))

ax.plot(x_values, z_values, "k-", linewidth=2.0)
ax.fill(x_values, z_values, color="lightgrey", alpha=0.8)

for x in X_LEVELS:
    ax.axvline(x, color="tab:blue", linewidth=0.5, alpha=0.25)

for z in Z_LEVELS:
    ax.axhline(z, color="tab:red", linewidth=0.5, alpha=0.25)

for index, (x, z) in enumerate(PERIMETER):
    ax.plot(x, z, "ko", markersize=3)
    ax.annotate(
        str(index),
        (x, z),
        xytext=(3, 3),
        textcoords="offset points",
        fontsize=8,
    )

ax.set_xlim(-60, 120)
ax.set_ylim(-20, 40)
ax.set_xlabel("x (m)")
ax.set_ylabel("z (m)")
ax.set_title("Base-case perimeter and provisional blockMesh coordinate levels")
ax.set_aspect("equal", adjustable="box")
ax.grid(True, alpha=0.25)

fig.tight_layout()
fig.savefig(output, dpi=200)
print(f"Wrote {output}")
