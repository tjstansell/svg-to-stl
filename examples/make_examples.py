#!/usr/bin/env python3
"""Rebuild the example files in this folder (they are committed, so you only need this to change them).

  hills.svg    a synthetic contour map in the same layout as contours.axismaps.com exports:
               one filled <path id="elev-N"> per elevation, each the area at or above it
  compass.svg  a small drawing: filled shapes (become pockets) and stroked lines (become grooves)
  plaque.stl   a 170 x 100 x 8 mm plaque with a 45 degree chamfer round its top and a hanging hole
"""
import os
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import manifold3d as mf
import trimesh

HERE = os.path.dirname(os.path.abspath(__file__))


def hills_svg(path):
    W, H = 1600, 940
    y, x = np.mgrid[0:H + 1, 0:W + 1].astype(float)
    z = np.zeros_like(x)
    rng = np.random.default_rng(7)
    for cx, cy, h, r in [(430, 380, 1000, 260), (980, 520, 820, 300), (1280, 250, 620, 200), (700, 760, 420, 180)]:
        z += h * np.exp(-((x - cx) ** 2 + (y - cy) ** 2) / (2 * r ** 2))
    for _ in range(70):                                   # gentle bumps so the contours wander
        cx, cy, r = rng.uniform(0, W), rng.uniform(0, H), rng.uniform(40, 140)
        z += rng.uniform(-60, 60) * np.exp(-((x - cx) ** 2 + (y - cy) ** 2) / (2 * r ** 2))
    levels = list(range(0, 1050, 50))
    fig, ax = plt.subplots()
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">', '<g stroke-linejoin="round">']
    for lv in levels:
        if lv == levels[0]:                               # the lowest layer is the whole map, as in the real exports
            rings = [np.array([[0, 0], [W, 0], [W, H], [0, H]], float)]
        else:
            cs = ax.contourf(x, y, z, levels=[lv, 1e9])
            rings = [p for p in cs.get_paths()[0].to_polygons() if len(p) >= 3] if cs.get_paths() else []
        if not rings: continue
        d = ''.join('M' + 'L'.join(f'{px:.1f},{py:.1f}' for px, py in r) + 'Z' for r in rings)
        out.append(f'<path id="elev-{lv}" d="{d}" stroke="#000000" stroke-width="1" fill="#ffffff"/>')
    out += ['</g>', '</svg>']
    plt.close(fig)
    open(path, 'w').write('\n'.join(out) + '\n')


def compass_svg(path):
    pts = []
    for k in range(16):                                   # an 8-point star
        a = np.pi / 2 - k * np.pi / 8
        r = 70 if k % 4 == 0 else (40 if k % 2 == 0 else 16)
        pts.append(f'{120 + r * np.cos(a):.2f},{120 - r * np.sin(a):.2f}')
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="400" height="240" viewBox="0 0 400 240">
  <!-- filled shapes: cut as pockets -->
  <polygon points="{' '.join(pts)}" fill="#000"/>
  <circle cx="120" cy="120" r="9" fill="#fff"/>
  <circle cx="330" cy="58" r="20" fill="#000"/>
  <!-- stroked lines: cut as grooves; stroke-width is the flat bottom -->
  <circle cx="120" cy="120" r="88" fill="none" stroke="#000" stroke-width="3"/>
  <path d="M 215 200 L 255 140 L 280 170 L 315 110 L 360 200" fill="none" stroke="#000" stroke-width="4" stroke-linejoin="round" stroke-linecap="round"/>
  <path d="M 30 225 C 120 190, 230 250, 380 215" fill="none" stroke="#000" stroke-width="0"/>
</svg>
'''
    open(path, 'w').write(svg)


def plaque_stl(path):
    W, H, T, C, R = 170.0, 100.0, 8.0, 1.5, 8.0
    from shapely.geometry import box, Point
    def rrect(w, h, r):                                   # rounded rectangle, centred on the origin
        q = box(-w / 2 + r, -h / 2 + r, w / 2 - r, h / 2 - r).buffer(r, quad_segs=12)
        return mf.CrossSection([np.array(q.exterior.coords)[:-1][::-1] if not q.exterior.is_ccw else np.array(q.exterior.coords)[:-1]])
    body = mf.Manifold.extrude(rrect(W, H, R), T - C)
    top = mf.Manifold.extrude(rrect(W, H, R), C, scale_top=((W - 2 * C) / W, (H - 2 * C) / H)).translate((0, 0, T - C))
    c = Point(0, 0).buffer(3.0, quad_segs=12)
    hole = mf.Manifold.extrude(mf.CrossSection([np.array(c.exterior.coords)[:-1][::-1] if not c.exterior.is_ccw else np.array(c.exterior.coords)[:-1]]), T * 3).translate((0, H / 2 - 9, -T))
    part = (body + top) - hole
    m = part.to_mesh()
    trimesh.Trimesh(np.asarray(m.vert_properties)[:, :3], np.asarray(m.tri_verts)).export(path)


if __name__ == '__main__':
    hills_svg(os.path.join(HERE, 'hills.svg'))
    compass_svg(os.path.join(HERE, 'compass.svg'))
    plaque_stl(os.path.join(HERE, 'plaque.stl'))
    print('wrote hills.svg, compass.svg, plaque.stl')
