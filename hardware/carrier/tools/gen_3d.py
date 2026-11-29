"""Write simple VRML models into ../3d for parts KiCad has no fitting model for:

- The Keystone 5000-series miniature test points, one per colour. KiCad ships a model
  only for the 5005-5009 compact ones, and Keystone offers none for download. The shape
  is approximate: a lead through the board, a coloured nylon body, a wire post and a
  loop of 2.54 mm outside and 1.27 mm inside diameter (the datasheet's 0.100" and
  0.050"), about 8 mm tall.
- D1, a bidirectional TVS in DO-15: KiCad's DO-15 model prints a cathode band, which
  would suggest D1 has a direction. Same body (7.6 x 3.6 mm), no band.
"""
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "3d")

COLOURS = {  # Keystone part: (name, RGB)
    "red": (0.80, 0.08, 0.08),     # 5000
    "black": (0.08, 0.08, 0.08),   # 5001
    "orange": (0.95, 0.45, 0.05),  # 5003
    "yellow": (0.95, 0.85, 0.10),  # 5004
    "green": (0.10, 0.55, 0.20),   # 5116
    "blue": (0.10, 0.30, 0.85),    # 5117
}
METAL = (0.78, 0.78, 0.80)
N = 24  # segments around


def cylinder(r, z0, z1):
    pts = [(r * math.cos(2 * math.pi * i / N), r * math.sin(2 * math.pi * i / N), z)
           for z in (z0, z1) for i in range(N)]
    faces = [(i, (i + 1) % N, N + (i + 1) % N, N + i) for i in range(N)]
    faces.append(tuple(range(N - 1, -1, -1)))     # bottom
    faces.append(tuple(range(N, 2 * N)))          # top
    return pts, faces


def torus(R, r, zc):
    """A ring standing upright in the x-z plane, centred at height zc."""
    M = 12
    pts = []
    for i in range(N):
        a = 2 * math.pi * i / N
        for j in range(M):
            b = 2 * math.pi * j / M
            d = R + r * math.cos(b)
            pts.append((d * math.cos(a), r * math.sin(b), zc + d * math.sin(a)))
    faces = []
    for i in range(N):
        for j in range(M):
            i2, j2 = (i + 1) % N, (j + 1) % M
            faces.append((i * M + j, i * M + j2, i2 * M + j2, i2 * M + j))  # facing out
    return pts, faces


def shape(mesh, rgb):
    pts, faces = mesh
    s = 1 / 2.54  # KiCad reads VRML in units of 0.1 inch
    coords = ", ".join(f"{x * s:.4f} {y * s:.4f} {z * s:.4f}" for x, y, z in pts)
    index = ", ".join(", ".join(map(str, f)) + ", -1" for f in faces)
    r, g, b = rgb
    return (f"Shape {{\n appearance Appearance {{ material Material {{ diffuseColor {r} {g} {b} "
            f"specularColor 0.3 0.3 0.3 shininess 0.4 }} }}\n"
            f" geometry IndexedFaceSet {{ solid FALSE creaseAngle 0.8\n"
            f"  coord Coordinate {{ point [ {coords} ] }}\n  coordIndex [ {index} ] }}\n}}\n")


def main():
    os.makedirs(OUT, exist_ok=True)
    loop_r, wire_r = 0.95, 0.32          # loop centre radius and wire radius: 2.54 / 1.27 mm
    loop_z = 6.6
    for name, rgb in COLOURS.items():
        body = [
            shape(cylinder(0.3, -3.0, 0.0), METAL),         # lead through the board
            shape(cylinder(1.2, 0.0, 4.0), rgb),            # nylon body
            shape(cylinder(wire_r, 4.0, loop_z - loop_r), METAL),
            shape(torus(loop_r, wire_r, loop_z), METAL),
        ]
        path = os.path.join(OUT, f"TestPoint_Keystone_Miniature_{name}.wrl")
        with open(path, "w") as f:
            f.write("#VRML V2.0 utf8\n" + "".join(body))
        print("wrote", os.path.relpath(path, os.path.dirname(HERE)))

    # D1: DO-15 lying flat between pads 10.16 mm apart, leads bent down into the holes
    zc, pitch = 1.8, 10.16
    body = [
        shape(along_x(cylinder(1.8, 1.28, 8.88), zc), (0.12, 0.12, 0.13)),
        shape(along_x(cylinder(0.4, 0.0, 1.28), zc), METAL),     # leads stop at the body
        shape(along_x(cylinder(0.4, 8.88, pitch), zc), METAL),
        shape(cylinder(0.4, -3.0, zc), METAL),
        shape(moved(cylinder(0.4, -3.0, zc), pitch), METAL),
    ]
    path = os.path.join(OUT, "D_DO-15_Bidirectional.wrl")
    with open(path, "w") as f:
        f.write("#VRML V2.0 utf8\n" + "".join(body))
    print("wrote", os.path.relpath(path, os.path.dirname(HERE)))


def along_x(mesh, zc):
    """Turn a cylinder built along z into one lying along x at height zc."""
    pts, faces = mesh
    # Swapping x and z mirrors the mesh, so reverse every face to keep it facing out
    return [(z, y, zc + x) for x, y, z in pts], [tuple(reversed(f)) for f in faces]


def moved(mesh, dx):
    pts, faces = mesh
    return [(x + dx, y, z) for x, y, z in pts], faces


if __name__ == "__main__":
    main()
