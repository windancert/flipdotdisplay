"""Write simple VRML models into ../3d for parts KiCad has no fitting model for:

- The Keystone 5000-series miniature test points, one per colour. KiCad ships a model
  only for the 5005-5009 compact ones, and Keystone offers none for download. The shape
  is approximate: a lead through the board, a coloured nylon body, a wire post and a
  loop of 2.54 mm outside and 1.27 mm inside diameter (the datasheet's 0.100" and
  0.050"), about 8 mm tall.
- D1, a bidirectional TVS in DO-15: KiCad's DO-15 model prints a cathode band, which
  would suggest D1 has a direction. Same body (7.6 x 3.6 mm), no band.
- The ceramic capacitors as bought (sized from photos): the 100 nF (C4, C5, C8) is a blue dipped
  multilayer blob, about 3.8 x 2.5 x 3.8 mm; C9/C10's 4.7 nF a brown disc of about
  4.5 mm. Both on 2.5 mm leads, so they keep their footprints.
- The 1/4 W metal-film resistors (DIN0207, 6.3 x 2.5 mm, blue body) with their 5-band
  colour code, one model per value and lead spacing.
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

    caps = {
        "C_Ceramic_Blob_Blue.wrl": radial_cap(ellipsoid(1.9, 1.25, 1.9, 1.25, 3.3),
                                              (0.15, 0.45, 0.80), 1.4),
        "C_Ceramic_Disc_Brown.wrl": radial_cap(disc(2.25, 1.8, 1.25, 3.85),
                                               (0.62, 0.25, 0.15), 1.6),
    }
    # the values and lead spacings on the board: 10k on both, 220 ohm on 7.62 mm only
    for value, pitch in (("10k", "10.16"), ("10k", "7.62"), ("220", "7.62")):
        caps[f"R_DIN0207_P{pitch}mm_{value}.wrl"] = resistor(RESISTORS[value], float(pitch))
    for name, body in caps.items():
        path = os.path.join(OUT, name)
        with open(path, "w") as f:
            f.write("#VRML V2.0 utf8\n" + "".join(body))
        print("wrote", os.path.relpath(path, os.path.dirname(HERE)))


BAND = {"black": (0.05, 0.05, 0.05), "brown": (0.42, 0.22, 0.08), "red": (0.85, 0.08, 0.08),
        "orange": (0.95, 0.45, 0.05), "yellow": (0.95, 0.85, 0.10), "green": (0.10, 0.55, 0.20),
        "blue": (0.10, 0.30, 0.85), "violet": (0.55, 0.20, 0.70), "grey": (0.50, 0.50, 0.50),
        "white": (0.95, 0.95, 0.95), "gold": (0.83, 0.68, 0.22), "silver": (0.75, 0.75, 0.78)}
# value: 3 digits, multiplier, tolerance (1 % metal film)
RESISTORS = {"10k": ("brown", "black", "black", "red", "brown"),
             "220": ("red", "red", "black", "black", "brown")}
R_BODY = (0.45, 0.65, 0.85)  # light blue lacquer


def resistor(bands, pitch, length=6.3, r=1.25, zc=1.35):
    """DIN0207 lying flat between pads pitch apart (pad 1 at the origin, pad 2 at +x):
    leads bent down into the holes, four bands near one end and the tolerance band
    apart at the other."""
    x0 = (pitch - length) / 2
    out = [shape(along_x(cylinder(r, x0, x0 + length), zc), R_BODY),
           shape(along_x(cylinder(0.3, 0.0, x0), zc), METAL),
           shape(along_x(cylinder(0.3, x0 + length, pitch), zc), METAL),
           shape(cylinder(0.3, -3.0, zc), METAL),
           shape(moved(cylinder(0.3, -3.0, zc), pitch), METAL)]
    w = 0.45
    for i, colour in enumerate(bands):
        bx = x0 + (0.8 + 0.75 * i if i < 4 else length - 1.25)
        out.append(shape(along_x(cylinder(r + 0.03, bx, bx + w), zc), BAND[colour]))
    return out


def ellipsoid(ax, ay, az, xc, zc):
    """An ellipsoid centred at (xc, 0, zc)."""
    M = 12
    pts = [(xc, 0, zc - az)]
    for j in range(1, M):
        b = math.pi * j / M - math.pi / 2
        for i in range(N):
            a = 2 * math.pi * i / N
            pts.append((xc + ax * math.cos(b) * math.cos(a), ay * math.cos(b) * math.sin(a),
                        zc + az * math.sin(b)))
    pts.append((xc, 0, zc + az))
    top = len(pts) - 1
    faces = [(0, 1 + (i + 1) % N, 1 + i) for i in range(N)]
    for j in range(M - 2):
        r0, r1 = 1 + j * N, 1 + (j + 1) * N
        faces += [(r0 + i, r0 + (i + 1) % N, r1 + (i + 1) % N, r1 + i) for i in range(N)]
    last = 1 + (M - 2) * N
    faces += [(last + i, last + (i + 1) % N, top) for i in range(N)]
    return pts, faces


def disc(r, w, xc, zc):
    """A disc standing upright, its faces towards +y and -y, centred at (xc, 0, zc)."""
    pts = [(xc + r * math.cos(2 * math.pi * i / N), y, zc + r * math.sin(2 * math.pi * i / N))
           for y in (-w / 2, w / 2) for i in range(N)]
    faces = [(i, N + i, N + (i + 1) % N, (i + 1) % N) for i in range(N)]
    faces.append(tuple(range(N)))
    faces.append(tuple(range(2 * N - 1, N - 1, -1)))
    return pts, faces


def radial_cap(body, rgb, body_bottom):
    """Two leads 2.5 mm apart (pad 1 at the origin, pad 2 at +x) into a body above."""
    return [shape(cylinder(0.25, -3.0, body_bottom + 0.6), METAL),
            shape(moved(cylinder(0.25, -3.0, body_bottom + 0.6), 2.5), METAL),
            shape(body, rgb)]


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
