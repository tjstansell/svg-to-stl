#!/usr/bin/env python3
"""
Turn an SVG into a 3D-printable STL. A contour-map SVG (one <path> per
elevation, cumulative "this high or higher" shapes, as from
contours.axismaps.com) becomes stacked terrain layers or contour grooves; any
other SVG (filled shapes and/or stroked lines, e.g. a traced drawing) is
engraved into a face with --engrave.

Install once:   pip install shapely trimesh manifold3d numpy scipy matplotlib networkx svgelements
Example:        python3 svg_to_stl.py contours-whistler.svg -t 0.05 -w 200
                -> whistler-terrain.stl   (17 layers x 0.05 mm = 0.85 mm thick)

Options
  -t / --layer-thickness  mm per elevation layer          (default 0.20)
  -w / --width            model width in mm; depth keeps aspect   (default 200)
  -s / --simplify         drop points within this many SVG pixels of a
                          straight line; bigger = smaller file    (default 0.3)
  -o / --output           output file                      (default terrain.stl)
  --fit-stl FILE          cut the terrain to fit a flat face of another model:
                          it is trimmed to that face's outline, any holes,
                          notches or cut-outs in the face are preserved, and the
                          sheet is written in FILE's own coordinates, sitting on
                          the face, so both load aligned in the slicer. Works on
                          flat faces at ANY angle. Map "up" is the model's +Z
                          projected onto the face (+Y for faces pointing up/down);
                          seen from outside the face, map east is to the right.
  --pick                  open an in-browser face picker with FILE loaded: orbit,
                          hover a face to highlight it, click to select it. The
                          SVG is drawn on the face exactly as it will be cut,
                          and redrawn as you change the fit, border, shift and
                          rotation. Press "Use selected face" and the script
                          carries on with those settings (it prints them, so
                          you can re-run without --pick). Works offline; needs
                          a web browser.
  --face-at X Y Z         pick the face that contains (or is nearest to) this
                          point, in FILE's coordinates. The face picker page
                          prints this for you.
  --face AUTO|+X|-X|+Y|-Y|+Z|-Z   alternative: the best face pointing along an axis
                          (default AUTO = the largest flat face)
  --pieces connected|plane  a face split into separate pieces: use only the picked
                          piece (connected, default) or every coplanar piece on
                          that plane (plane).
  --list-faces            print the model's 15 largest flat faces (area, normal,
                          a point on each for --face-at, holes) and exit. Needs
                          only the model: svg_to_stl.py MODEL.stl --list-faces
                          (or an SVG with --fit-stl MODEL.stl).
  --rotate DEG            turn the map on the face, counter-clockwise as seen from
                          outside the face              (default 0)
  --shift DX DY           nudge the map on the face, mm (right, up)  (default 0 0)
  --embed MM              sink the sheet this far into the face so the parts fuse
                          (default 0)
  --chamfer W|auto       edge profile of the sheet.
                          With --fit-stl and no --chamfer given, edges are matched
                          to the model AUTOMATICALLY: each edge of the face looks
                          at the wall next to it and continues that wall's angle up
                          through the sheet. A 45 degree chamfer on a hole makes the
                          sheet's hole edge widen upward at 45 degrees; an outer
                          chamfer makes the outer edge narrow upward; a recessed face
                          with sloped walls makes the sheet grow outward so it meets
                          each wall flush; a vertical wall stays vertical.
                          --chamfer W (mm) overrides it with one fixed ramp width W
                          on every edge (layer 1 is the full outline; W of ~7 mm or
                          more keeps each step >= a nozzle width). --chamfer 0 turns
                          all edge shaping off.
  --attach                the output is the MODEL WITH THE TERRAIN FUSED ONTO THE FACE
                          (one watertight solid) instead of the sheet alone, so no
                          assembling in the slicer. Chain it to cover several faces:
                            python3 svg_to_stl.py map.svg --fit-stl part.stl --face=+Y --attach -o step1.stl
                            python3 svg_to_stl.py map.svg --fit-stl step1.stl --face=-Y --attach -o step2.stl
                          The model must be a closed, watertight solid.
  --no-cut-part           by default (automatic edges) the sheet is first built a
                          little too wide where it meets a sloped wall, then the
                          model itself is subtracted from it, so the sheet's edge
                          follows the wall's exact surface: no gap, no overlap.
                          This turns that off (also off when --embed is used).
  --min-feature MM        remove anything narrower than MM: specks, slivers and
                          thin contour steps too small for the nozzle to print,
                          and fill gaps/holes narrower than MM. Try your nozzle
                          width, e.g. 0.4.                          (default 0 = off)
  --no-hole-chamfer       keep the holes' walls vertical (by default the same
                          --chamfer ramp is applied around holes too)
  --layers N              use only N of the elevation layers, evenly spaced from
                          the lowest to the highest (17 layers, N=5 -> 1, 5, 9,
                          13, 17). Each layer keeps the -t thickness, so the
                          total is N x -t.                        (default 0 = all)
  --engrave               instead of adding layers, cut the SVG into the face,
                          the way a V-bit would. Lines get a V-groove (a sharp V,
                          or with a width, a flat bottom that wide with the
                          same sloped sides). Filled shapes get a pocket: its
                          floor is the shape itself at the full depth, and the
                          walls lean outward at half the groove angle, so the
                          opening is depth x tan(angle/2) bigger all round (0.5
                          mm at the defaults). Everything is merged into one
                          cutting body, which is subtracted from the model
                          (--fit-stl). Without --fit-stl, or with --cutter-only,
                          the output is that body alone. Where a cut reaches an
                          edge or hole whose wall falls away (a chamfer), it
                          runs on straight past it (3 x the depth) so it cuts
                          through the wall; along the walls of a recessed face
                          it stops at the edge.
  --engrave-as auto|lines|fill
                          auto: a contour map's elevations become line grooves;
                          in any other SVG, filled shapes become pockets and
                          stroke-only paths become line grooves. lines: every
                          path as a line (stroked paths along their centre,
                          filled shapes along their outline). fill: everything
                          as a pocket (a stroke counts as its painted band).
                          White fills cover what is under them, as on screen.
                                                                (default auto)
  --line-width MM         width of the flat bottom of line grooves. By default
                          each path uses its SVG stroke-width (scaled with the
                          drawing), or 0 (a sharp V) if it has none; this
                          overrides it for every line            (default: SVG)
  --groove-depth MM       depth of the grooves                   (default 0.5)
  --groove-angle DEG      included angle of the V; width = 2 x depth x
                          tan(angle/2), so 90 gives 1.0 mm at 0.5 deep
                                                                  (default 90)
  --major-every N         make every Nth layer in use a wider groove,
                          counting from --major-start (the log lists their
                          original numbers)  (default 0 = off)
  --major-start L         original SVG layer number the major grooves start on;
                          uses the first layer in use at or after it
                          (default 1 = the first layer in use)
  --major-width W         how wide the major grooves are at the surface: mm
                          (1.5) or a percentage of a normal groove's surface
                          width (200%). They keep the same depth and sloped
                          sides, so the extra width becomes a flat bottom: at
                          0.5 mm deep and 90 degrees a normal V is 1 mm wide at
                          the surface, and 1.5 gives a 0.5 mm flat bottom.
                                                              (default 200%)
  --path-tolerance MM     after smoothing, the most a path may stray from its
                          curve; larger = fewer segments = faster (default 0.05)
  --path-smoothing MM     smooth each line over about MM before cutting. Contour
                          maps follow the pixel grid, so this fits a smooth
                          curve through them rather than rounding corners after
                          they were simplified. Other SVGs keep their own curves
                          (default 0.6 for contour maps, 0 for other SVGs)
  --cutter-only           output just the groove-cutting body (a single closed
                          solid, positioned on the face when --fit-stl is given,
                          or in map coordinates without it) instead of
                          subtracting it from the model
  --fit cover|contain|inside
                          how the SVG is sized on the face. cover fills the face
                          (cropping the map); contain fits the whole canvas in
                          the face's bounding box; inside scales the drawing
                          (its actual shapes, not the blank canvas) as large as
                          it will go while every cut stays --margin away from
                          the face's outer edge, centred in the room that is
                          left. --shift DX DY instead pins its centre that far
                          from the middle of the face (the size still keeps the
                          margin). Holes in the face are not avoided.
                          (default cover for contour maps, inside otherwise)
  --margin MM             with --fit inside, the clear border between the
                          outer edge of the cuts and the face's outer edge
                                                                (default 3)
  --zoom F                after fitting, scale the SVG by F about the same centre
                          (2 = twice as big, 0.5 = half). With --shift and
                          --rotate this chooses which part of a map lands on the
                          face. With --fit inside, a zoom over 1 lets cuts come
                          closer to the edge than --margin.       (default 1)
  --skip-first N          skip the lowest N paths (e.g. 1 to drop the
                          full-rectangle -600 base layer)          (default 0)
"""
import argparse, math, re, time
_T0 = time.time()
def say(msg): print(f'[{time.time() - _T0:6.1f}s] {msg}', flush=True)     # progress line with the time since the start
import numpy as np, trimesh, manifold3d as mf
try:
    import networkx, scipy, shapely   # trimesh needs networkx for splitting and hole repair
except ImportError as _e:
    raise SystemExit(f'Missing Python package ({_e.name}). Install everything with:\n'
                     '  pip install shapely trimesh manifold3d numpy scipy matplotlib networkx svgelements')
from shapely.geometry import Polygon, LineString, box
from shapely.geometry.polygon import orient
from shapely import affinity
from shapely.ops import unary_union

import shutil, textwrap
_W = max(60, shutil.get_terminal_size((100, 24)).columns - 2)   # the whole terminal width
def _reflow(text, width=_W):
    """The notes in the file's header are hard-wrapped at 80 columns; re-wrap them to the terminal's width."""
    out, cur = [], None
    def flush():
        nonlocal cur
        if cur is not None: out.append(textwrap.fill(' '.join(cur), width=width, initial_indent='  ', subsequent_indent=' ' * 26, break_long_words=False, break_on_hyphens=False))
        cur = None
    for ln in text.splitlines():
        st = ln.strip()
        if not st: flush(); out.append(''); continue
        if st.startswith('python3'): flush(); out.append(ln.rstrip()); continue            # example commands stay as typed
        if ln.startswith('  ') and not ln.startswith('   ') and st: flush(); cur = [st]    # a new option entry
        elif cur is not None: cur.append(st)
        else: out.append(textwrap.fill(st, width=width))
    flush(); return '\n'.join(out)
class _Fmt(argparse.ArgumentDefaultsHelpFormatter, argparse.RawDescriptionHelpFormatter):
    def __init__(self, prog, **kw): super().__init__(prog, width=_W, max_help_position=30, **kw)
    def _get_help_string(self, action):                    # show "(default: X)" only where there is a real default
        h = action.help or ''
        if '%(default)' in h or action.default is None or action.default is argparse.SUPPRESS or isinstance(action, argparse._StoreTrueAction): return h
        return h + ' (default: %(default)s)'
_doc = __doc__ or ''
_i = _doc.index('Options')
ap = argparse.ArgumentParser(description=_reflow(_doc[:_i].rstrip()).replace('\n  ', '\n', 1) if False else _doc[:_i].rstrip(), formatter_class=_Fmt, epilog='Details\n\n' + _reflow(_doc[_i:].replace('Options\n', '', 1)))
ap.add_argument('svg')
ap.add_argument('-t', '--layer-thickness', type=float, default=0.20)
ap.add_argument('-w', '--width', type=float, default=200.0)
ap.add_argument('-s', '--simplify', type=float, default=0.3)
ap.add_argument('-o', '--output', default='terrain.stl')
ap.add_argument('--fit-stl'); ap.add_argument('--face', default='AUTO')
ap.add_argument('--face-at', type=float, nargs=3); ap.add_argument('--pick', action='store_true'); ap.add_argument('--pieces', choices=['connected','plane'], default='connected')
ap.add_argument('--list-faces', action='store_true'); ap.add_argument('--rotate', type=float, default=0)
ap.add_argument('--fit', choices=['cover','contain','inside'], default=None); ap.add_argument('--margin', type=float, default=3.0); ap.add_argument('--zoom', type=float, default=1.0)
ap.add_argument('--shift', type=float, nargs=2, default=[0, 0]); ap.add_argument('--embed', type=float, default=0)
ap.add_argument('--reach', type=float, default=0.6, help=argparse.SUPPRESS); ap.add_argument('--preview'); ap.add_argument('--attach', action='store_true'); ap.add_argument('--no-cut-part', action='store_true'); ap.add_argument('--no-hole-chamfer', action='store_true'); ap.add_argument('--min-feature', type=float, default=0); ap.add_argument('--chamfer', type=float, default=None)
ap.add_argument('--skip-first', type=int, default=0); ap.add_argument('--layers', type=int, default=0)
ap.add_argument('--engrave', action='store_true'); ap.add_argument('--window', type=float, nargs=4, metavar=('X','Y','Z','R'), help=argparse.SUPPRESS); ap.add_argument('--groove-depth', type=float, default=0.5); ap.add_argument('--groove-angle', type=float, default=90)
ap.add_argument('--major-every', type=int, default=0); ap.add_argument('--major-start', type=int, default=1); ap.add_argument('--major-width', default='200%'); ap.add_argument('--cutter-only', action='store_true'); ap.add_argument('--path-tolerance', type=float, default=0.05); ap.add_argument('--path-smoothing', type=float, default=None); ap.add_argument('--engrave-as', choices=['auto','lines','fill'], default='auto'); ap.add_argument('--line-width', type=float, default=None)
_HELP = {
 'svg': 'the SVG: a contour map (one <path> per elevation), or any drawing of filled shapes and/or stroked lines',
 'layer_thickness': 'mm per elevation layer', 'width': 'model width in mm; depth keeps the map\'s aspect',
 'simplify': 'drop SVG points within this many pixels of a straight line', 'output': 'output STL file',
 'fit_stl': 'cut the terrain to fit a flat face of this STL (see Details)', 'face': 'which face: AUTO (the largest flat face), or the largest one pointing +X, -X, +Y, -Y, +Z or -Z (write a minus as --face=-Y)',
 'face_at': 'pick the face containing this point, in the STL\'s coordinates', 'pick': 'choose the face by clicking it in a browser window',
 'pieces': 'for a face split in pieces: only the picked piece, or every coplanar piece', 'list_faces': 'list the model\'s 15 largest flat faces, with a point on each for --face-at, and exit (svg_to_stl.py MODEL.stl --list-faces)',
 'rotate': 'turn the map on the face, degrees counter-clockwise seen from outside',
 'fit': 'cover fills the face (crops the map); contain fits the whole map in the face\'s bounding box; inside scales the drawing as large as it can go with every cut at least --margin from the face\'s outer edge (default: cover for contour maps, inside for other SVGs)',
 'zoom': 'scale the SVG by this factor after fitting (2 = twice as big, 0.5 = half), about the same centre; with --shift and --rotate this picks which part of a map is used',
 'margin': 'with --fit inside: the clear border between the drawing (the outer edge of its cuts) and the face\'s outer edge, mm',
 'shift': 'move the SVG on the face, mm (right, up); with --fit inside this pins the drawing\'s centre that far from the middle of the face', 'embed': 'sink the sheet this far into the face, mm', 'preview': 'also write a PNG preview of the layers',
 'attach': 'output the model with the terrain fused onto the face', 'no_cut_part': 'do not trim the sheet to the model\'s walls',
 'no_hole_chamfer': 'keep hole walls vertical', 'min_feature': 'remove anything narrower than this many mm (try your nozzle width, e.g. 0.4); 0 = off',
 'chamfer': 'one fixed edge ramp of this width in mm; 0 = no edge shaping. If omitted with --fit-stl, edges follow the model\'s walls automatically',
 'skip_first': 'skip the lowest N paths (1 drops the full-rectangle base layer)', 'layers': 'use only N evenly spaced layers, from the lowest to the highest (1 = just the lowest; 0 = all)',
 'engrave': 'cut the SVG into the face (V-grooves along lines, tapered pockets for filled shapes) instead of adding layers', 'groove_depth': 'depth of the grooves and pockets, mm',
 'groove_angle': 'included angle of the V, degrees (width = 2 x depth x tan(angle/2))', 'major_every': 'make every Nth layer in use a wider groove (see --major-width); 0 = off', 'major_start': 'original layer number the major grooves start on (the first layer in use at or after it)',
 'major_width': 'surface width of the major grooves: mm (e.g. 1.5) or a percentage of a normal groove\'s surface width (e.g. 200%%); same depth, the extra width is a flat bottom', 'cutter_only': 'output just the groove-cutting body, not the model',
 'path_smoothing': 'smooth the paths over about this many mm so they curve instead of following the SVG\'s pixel steps; 0 = off (default: 0.6 for contour maps, 0 for other SVGs)',
 'engrave_as': 'auto: contour maps are cut as lines; in other SVGs filled shapes become pockets and stroke-only paths become line grooves. lines or fill forces one for the whole SVG',
 'line_width': 'width of the flat bottom of line grooves, mm (0 = sharp V); default: each path\'s SVG stroke-width, or 0 if it has none',
 'path_tolerance': 'after smoothing, the most a path may stray from its curve, mm; larger = fewer segments = faster',
}
for _ac in ap._actions:
    if _ac.dest in _HELP and _ac.help is not argparse.SUPPRESS: _ac.help = _HELP[_ac.dest]
a = ap.parse_args()
AUTO_EDGE = a.chamfer is None and bool(a.fit_stl)
if a.chamfer is None: a.chamfer = 0
EDGES, MARGIN = [], 0.0

def _flatten(path, step):
    """Sample each subpath of an svgelements Path into points (SVG units); curves at about `step` spacing."""
    import svgelements as se
    out = []
    for sub in path.as_subpaths():
        pts = []; closed = False
        for seg in se.Path(sub):
            if isinstance(seg, se.Move): pts = [(seg.end.x, seg.end.y)]; continue
            if isinstance(seg, se.Close): closed = True; continue
            if isinstance(seg, se.Line): pts.append((seg.end.x, seg.end.y)); continue
            if isinstance(seg, se.Arc): L = seg.length(error=1e-3)
            else:                                                 # the control polygon is at least as long as the curve
                cp = [seg.start] + [getattr(seg, k) for k in ('control', 'control1', 'control2') if hasattr(seg, k)] + [seg.end]
                L = sum(abs(cp[i + 1] - cp[i]) for i in range(len(cp) - 1))
            n = max(2, int(math.ceil(L / step)))
            pts += [tuple(q) for q in np.asarray(seg.npoint(np.linspace(0, 1, n + 1)[1:]))]
        if len(pts) >= 2:
            c = np.array(pts, float)
            if len(c) > 2 and np.allclose(c[0], c[-1]): closed = True; c = c[:-1]
            out.append((c, closed))
    return out

def _fill_area(subs, rule):
    """The area a filled path paints, following its fill-rule (nonzero by default, as in SVG)."""
    from shapely.ops import polygonize
    rings = [c for c, cl in subs if len(c) >= 3]
    if not rings: return Polygon()
    if rule == 'evenodd':
        g = Polygon()
        for c in rings: g = g.symmetric_difference(Polygon(c).buffer(0))
        return g
    faces = list(polygonize(unary_union([LineString(np.vstack([c, c[:1]])) for c in rings])))   # the pieces the outlines split the plane into
    signed = [(Polygon(c), 1 if Polygon(c).exterior.is_ccw else -1) for c in rings]
    keep = [f for f in faces if sum(sg for pg, sg in signed if pg.contains(f.representative_point())) != 0]
    return unary_union(keep).buffer(0) if keep else Polygon()

_CAP = {'butt': 'flat', 'round': 'round', 'square': 'square'}
_JOIN = {'round': 'round', 'bevel': 'bevel'}
def _stroke_band(it):
    """The area a stroked path paints: its centreline widened to the stroke-width, with its caps and joins."""
    sw = it['stroke_width']
    return unary_union([LineString(np.vstack([c, c[:1]]) if cl else c).buffer(sw / 2, cap_style=_CAP.get(it['cap'], 'flat'),
                        join_style=_JOIN.get(it['join'], 'mitre'), mitre_limit=it['miter']) for c, cl in it['subs']])

def read_art(path):
    """Every visible filled or stroked shape of a general SVG, transforms applied, in the SVG's user units (0..W, 0..H)."""
    try: import svgelements as se
    except ImportError: raise SystemExit('Reading this SVG needs the svgelements package:\n  pip install svgelements')
    svg = se.SVG.parse(path, reify=True)
    W, H = float(svg.width), float(svg.height)
    step = max(W, H) / 8000                                       # curve sampling; --path-tolerance thins it out later
    items = []
    for e in svg.elements():
        if not isinstance(e, se.Shape): continue
        if e.values.get('visibility') == 'hidden' or e.values.get('display') == 'none': continue
        p = se.Path(e)
        if len(p) == 0: continue
        fill = e.fill if (e.fill is not None and e.fill.value is not None and e.fill.alpha != 0) else None
        stroke = e.stroke if (e.stroke is not None and e.stroke.value is not None and e.stroke.alpha != 0) else None
        if fill is None and stroke is None: continue
        subs = _flatten(p, step)
        if not subs: continue
        it = dict(id=e.values.get('id', ''), subs=subs, filled=fill is not None, stroked=stroke is not None)
        if fill is not None:
            it['fill_rule'] = e.values.get('fill-rule', 'nonzero')
            it['white'] = str(fill.hex).lower() in ('#ffffff', '#ffffffff')
        if stroke is not None:
            sw = getattr(e, 'implicit_stroke_width', None)
            it['stroke_width'] = float(e.stroke_width if sw is None else sw)
            it['cap'] = e.values.get('stroke-linecap', 'butt'); it['join'] = e.values.get('stroke-linejoin', 'miter')
            it['miter'] = float(e.values.get('stroke-miterlimit', 4))
        items.append(it)
    return W, H, items

def art_split(items, mode):
    """Split the drawing into the area to pocket and the lines to groove.
    auto: filled shapes -> pocket (fill plus any stroke around it), stroke-only paths -> line along the centreline.
    fill: everything is pocketed (stroke-only paths as their stroke band).  lines: stroked paths along their centreline,
    filled-only shapes along their outlines. White fills cover what is under them, as on screen."""
    area = Polygon(); lines = []
    for it in items:
        m = mode if mode != 'auto' else ('fill' if it['filled'] else 'lines')
        if m == 'fill':
            g = _fill_area(it['subs'], it.get('fill_rule', 'nonzero')) if it['filled'] else Polygon()
            if it['stroked'] and it['stroke_width'] > 0: g = unary_union([g, _stroke_band(it)])
            area = area.difference(g) if (it['filled'] and it['white']) else unary_union([area, g])
        elif it['stroked']:
            for c, cl in it['subs']:
                lines.append(dict(geom=LineString(np.vstack([c, c[:1]]) if cl else c), width=it['stroke_width'],
                                  cap=it['cap'], join=it['join'], miter=it['miter']))
        elif not it['white']:
            lines.append(dict(geom=_fill_area(it['subs'], it.get('fill_rule', 'nonzero')).boundary, width=None, cap='round', join='round', miter=4))
    return area.buffer(0), lines

NORMAL_TOL, PLANE_TOL, FLAT_ANGLE, FLAT_DIST = 0.99999, 0.02, 0.5, 0.05

def find_regions(tm):
    """Group triangles into flat faces: neighbouring triangles on the same plane."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    N, C, A = tm.face_normals, tm.triangles_center, tm.area_faces
    ad = tm.face_adjacency
    i, j = ad[:, 0], ad[:, 1]
    ok = ((N[i]*N[j]).sum(1) >= NORMAL_TOL) & (abs(((C[j]-C[i])*N[i]).sum(1)) <= PLANE_TOL)
    g = coo_matrix((np.ones(ok.sum()), (i[ok], j[ok])), shape=(len(N), len(N)))
    _, lab = connected_components(g, directed=False)
    regs = []
    for L in np.unique(lab):
        idx = np.where(lab == L)[0]
        n = (N[idx]*A[idx, None]).sum(0); n /= np.linalg.norm(n)
        cen = (C[idx]*A[idx, None]).sum(0) / A[idx].sum()
        V = tm.triangles[idx].reshape(-1, 3)
        flat = (np.degrees(np.arccos(np.clip(N[idx] @ n, -1, 1))).max() <= FLAT_ANGLE and
                abs((V-cen) @ n).max() <= FLAT_DIST)
        big = idx[np.argmax(A[idx])]
        regs.append(dict(idx=idx, n=n, d=float(n @ cen), area=float(A[idx].sum()), centre=C[big], flat=flat))   # centre = a point ON the face
    return regs

def frame(n):
    up = np.array([0, 0, 1.0]) - n[2]*n
    if np.linalg.norm(up) < 1e-3: up = np.array([0, 1.0, 0]) - n[1]*n
    up /= np.linalg.norm(up)
    return np.cross(-n, up), up          # right, up  (right x up = n, pointing at the viewer)

def region_polygon(tm, regs, which):
    n = regs[which[0]]['n']; right, up = frame(n)
    idx = np.concatenate([regs[k]['idx'] for k in which])
    tris = [Polygon(np.column_stack([t @ right, t @ up])) for t in tm.triangles[idx]]
    return unary_union([t.buffer(1e-3) for t in tris if t.area > 0]).buffer(-1e-3)

def list_faces(path):
    """--list-faces: the model's biggest flat faces, with a point on each for --face-at, and which --face option picks each."""
    import os
    tm = trimesh.load(path); regs = find_regions(tm)
    flat = [k for k, r in enumerate(regs) if r['flat']]
    if not flat: raise SystemExit(f'{os.path.basename(path)}: no flat faces found')
    opts = {}                                                   # face id -> the --face values that pick it (same rule as the run)
    opts.setdefault(max(flat, key=lambda k: regs[k]['area']), []).append('AUTO')
    for ax in ('+X', '-X', '+Y', '-Y', '+Z', '-Z'):
        w = np.zeros(3); w['XYZ'.index(ax[1])] = 1 if ax[0] == '+' else -1
        cand = [k for k in flat if regs[k]['n'] @ w > 0.999]
        if cand: opts.setdefault(max(cand, key=lambda k: regs[k]['area']), []).append(ax)
    show = sorted(flat, key=lambda k: -regs[k]['area'])[:15]
    show += sorted([k for k in opts if k not in show], key=lambda k: -regs[k]['area'])   # every face a --face option picks
    print(f"{os.path.basename(path)}: {len(flat)} flat faces; the {min(15, len(flat))} largest"
          + (' and the others a --face option picks' if len(show) > 15 else '') + ':')
    print(f"{'id':<6}{'area mm2':>9}   {'normal':<24}{'a point on it (--face-at)':<28}{'holes':>5}   --face")
    for k in show:
        r = regs[k]; poly = region_polygon(tm, regs, [k])
        nh = sum(len(q.interiors) for q in getattr(poly, 'geoms', [poly]))
        pt = f'{r["centre"][0]:.2f} {r["centre"][1]:.2f} {r["centre"][2]:.2f}'
        fo = ', '.join(opts.get(k, []))
        print(f'{k:<6}{r["area"]:>9.0f}   ({r["n"][0]:+.3f},{r["n"][1]:+.3f},{r["n"][2]:+.3f})  {pt:<27} {nh:>5}   {fo}')
    print('Pick one with --face=+Y and so on (the = is needed when the value starts with a minus), or with --face-at X Y Z.')
    raise SystemExit

def _is_svg(path):
    try: head = open(path, 'rb').read(65536)
    except OSError as e: raise SystemExit(f'cannot open {path}: {e.strerror}')
    return b'<svg' in head
if a.list_faces:                                                # needs only the model: --fit-stl MODEL, or the model on its own
    if a.fit_stl and not _is_svg(a.fit_stl): list_faces(a.fit_stl)
    if not _is_svg(a.svg): list_faces(a.svg)
    raise SystemExit('--list-faces lists the flat faces of a model. Give the model: svg_to_stl.py MODEL.stl --list-faces '
                     '(or add --fit-stl MODEL.stl)')
say('reading the SVG')
if not _is_svg(a.svg):
    if a.fit_stl and _is_svg(a.fit_stl):                         # the two files were given the other way round
        print(f'note: {a.svg} is not an SVG but {a.fit_stl} is, so they are swapped: '
              f'SVG = {a.fit_stl}, model (--fit-stl) = {a.svg}')
        a.svg, a.fit_stl = a.fit_stl, a.svg
    else:
        raise SystemExit(f'{a.svg} is not an SVG file. Usage: svg_to_stl.py DRAWING.svg [--fit-stl MODEL.stl] ...')
txt = open(a.svg, encoding='utf-8', errors='replace').read()
vb = re.search(r'viewBox="([^"]+)"', txt)
VW, VH = map(float, vb.group(1).split()[2:4]) if vb else (1600, 928)
tr = re.search(r'transform="translate\(([-\d.]+)[ ,]([-\d.]+)\)"', txt)
TX, TY = (float(tr.group(1)), float(tr.group(2))) if tr else (0, 0)
_pids = re.findall(r'<path\b[^>]*?\sid="([^"]*)"', txt); _npath = len(re.findall(r'<path\b', txt))
IS_CONTOUR = _npath > 0 and len(_pids) == _npath and all(i.startswith('elev') for i in _pids)   # contours.axismaps.com: one path per elevation, ids elev-<height>
ART = None
if IS_CONTOUR:
    print(f'contour map: {_npath} elevation paths')
else:
    VW, VH, ART = read_art(a.svg); TX = TY = 0
    if not ART: raise SystemExit('no filled or stroked shapes found in this SVG')
    if a.skip_first or a.layers or a.major_every:
        raise SystemExit('--skip-first, --layers and --major-every only apply to contour-map SVGs (one path per elevation)')
    _nf = sum(it['filled'] for it in ART); _ns = sum(it['stroked'] and not it['filled'] for it in ART)
    print(f'drawing: {len(ART)} shape(s): {_nf} filled, {_ns} stroked lines; {VW:g} x {VH:g} SVG units')
if a.path_smoothing is None: a.path_smoothing = 0.6 if IS_CONTOUR else 0.0
if a.fit is None: a.fit = 'cover' if IS_CONTOUR else 'inside'
# ---- in-browser face picker (--pick) ---------------------------------------------------------
PICKER_HTML = r'''<title>Face picker</title>
<meta name="claude:search" content="A 3D viewer for choosing one flat face on an STL model. Drag to orbit, hover to highlight a face, click to select it, and the page writes out the command-line options (a point on the face, rotation, chamfer, thickness) for the contour-map-to-STL script. Works offline on the loaded file; nothing is uploaded. Also called a face selector or surface picker.">
<meta name="claude:viewport-fit-sides" content="cover">
<style>
  /* Layout: fills the window. 3D view takes all the width the controls don't; controls in one column on the right
     that fits a laptop screen without scrolling; stacks at narrow widths.
     Palette: cool workshop greys, amber = hover, teal = selected. */
  :root {
    --bg: #f1f3f5; --panel: #ffffff; --fg: #14181b; --muted: #58636b; --line: #d8dee3;
    --pick: #077a7a; --on-pick: #ffffff; --hover: #d98a00; --mesh: #b3bcc5; --edge: #7e8993;
    --viewbg: #e4e9ed; --code-bg: #eef1f3; --warn: #a14a00;
    --font-ui: "Inter", system-ui, -apple-system, "Segoe UI", sans-serif;
    --font-mono: "JetBrains Mono", ui-monospace, "SF Mono", Menlo, Consolas, monospace;
  }
  @media (prefers-color-scheme: dark) {
    :root:not([data-theme="light"]) {
      --bg: #0f1214; --panel: #171b1e; --fg: #e6ebee; --muted: #96a2aa; --line: #283035;
      --pick: #2dd4c4; --on-pick: #062a27; --hover: #ffb020; --mesh: #5e6a74; --edge: #8995a0;
      --viewbg: #0b0e10; --code-bg: #0e1113; --warn: #ffb36b; color-scheme: dark;
    }
  }
  :root[data-theme="dark"] {
    --bg: #0f1214; --panel: #171b1e; --fg: #e6ebee; --muted: #96a2aa; --line: #283035;
    --pick: #2dd4c4; --on-pick: #062a27; --hover: #ffb020; --mesh: #5e6a74; --edge: #8995a0;
    --viewbg: #0b0e10; --code-bg: #0e1113; --warn: #ffb36b; color-scheme: dark;
  }
  * { box-sizing: border-box; }
  html, body { height: 100%; }
  body {
    margin: 0; background: var(--bg); color: var(--fg); font-family: var(--font-ui); font-size: 14px; line-height: 1.45;
    padding-block: 12px;
    padding-left: max(16px, env(safe-area-inset-left, 0px));
    padding-right: max(16px, env(safe-area-inset-right, 0px));
  }
  .wrap { height: 100%; display: grid; grid-template-rows: auto minmax(0, 1fr); gap: 10px; }
  header { display: flex; flex-wrap: wrap; align-items: baseline; gap: 2px 14px; }
  h1 { font-size: 17px; font-weight: 600; letter-spacing: -0.01em; margin: 0; }
  header p { margin: 0; color: var(--muted); font-size: 13px; }
  header .files { font-family: var(--font-mono); font-size: 12.5px; }
  .main { display: grid; grid-template-columns: minmax(0, 1fr) 340px; gap: 12px; min-height: 0; }
  .stage { position: relative; background: var(--viewbg); border: 1px solid var(--line); border-radius: 8px; overflow: hidden;
    min-height: 0; touch-action: none; }
  .stage-btn { position: absolute; top: 8px; right: 8px; padding: 5px 10px; font-size: 13px; }
  @media (max-width: 880px) {
    .wrap { height: auto; } .main { grid-template-columns: minmax(0, 1fr); }
    .stage { height: 62vh; } .panel { overflow: visible; }
  }
  .stage canvas { display: block; width: 100%; height: 100%; cursor: grab; }
  .stage.drop { outline: 2px dashed var(--pick); outline-offset: -6px; }
  .readout { position: absolute; left: 10px; bottom: 10px; right: 10px; display: flex; flex-wrap: wrap; gap: 6px 14px; align-items: center;
    background: color-mix(in srgb, var(--panel) 88%, transparent); border: 1px solid var(--line); border-radius: 6px;
    padding: 6px 10px; font-size: 12.5px; pointer-events: none; }
  .readout .dot { width: 9px; height: 9px; border-radius: 50%; background: var(--muted); flex: none; }
  .readout.hov .dot { background: var(--hover); } .readout.bad .dot { background: var(--warn); }
  .readout .num { font-family: var(--font-mono); font-variant-numeric: tabular-nums; }
  .hint { position: absolute; top: 10px; left: 10px; font-size: 12px; color: var(--muted); pointer-events: none; max-width: calc(100% - 130px); }
  .hint .key { display: block; margin-top: 2px; }
  .hint .sw { display: inline-block; width: 14px; height: 3px; border-radius: 2px; vertical-align: middle; margin: 0 4px 0 8px; }
  .hint .sw:first-child { margin-left: 0; }
  .panel { display: grid; gap: 10px; min-width: 0; min-height: 0; overflow-y: auto; align-content: start; }
  .card { background: var(--panel); border: 1px solid var(--line); border-radius: 8px; padding: 11px 12px; min-width: 0; }
  .card h2 { font-size: 11.5px; font-weight: 600; letter-spacing: 0.06em; text-transform: uppercase; color: var(--muted); margin: 0 0 8px; }
  #usecard { position: sticky; bottom: 0; }
  .row { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
  button, .btn { font: inherit; font-weight: 500; background: var(--panel); color: var(--fg); border: 1px solid var(--line); border-radius: 6px;
    padding: 7px 12px; cursor: pointer; }
  button:hover, .btn:hover { border-color: var(--muted); }
  button:focus-visible, .btn:focus-within, input:focus-visible, select:focus-visible { outline: 2px solid var(--pick); outline-offset: 2px; }
  button.primary { background: var(--pick); color: var(--on-pick); border-color: var(--pick); }
  .btn input { position: absolute; opacity: 0; width: 1px; height: 1px; }
  .btn { position: relative; display: inline-block; }
  .fname { font-family: var(--font-mono); font-size: 12.5px; overflow-wrap: anywhere; color: var(--muted); }
  .stats { display: grid; grid-template-columns: auto 1fr; gap: 4px 12px; margin: 0; font-size: 13px; }
  .stats dt { color: var(--muted); } .stats dd { margin: 0; font-family: var(--font-mono); font-variant-numeric: tabular-nums; overflow-wrap: anywhere; }
  .empty { color: var(--muted); margin: 0; }
  .fields { display: grid; grid-template-columns: 1fr 1fr; gap: 8px 10px; }
  .fields label { display: grid; gap: 3px; font-size: 12px; color: var(--muted); min-width: 0; }
  .fields .wide { grid-column: 1 / -1; }
  input[type=text], input[type=number], select { font: inherit; color: var(--fg); background: var(--bg); border: 1px solid var(--line);
    border-radius: 6px; padding: 5px 8px; width: 100%; min-width: 0; }
  input[type=range] { width: 100%; accent-color: var(--pick); }
  pre { margin: 0; background: var(--code-bg); border: 1px solid var(--line); border-radius: 6px; padding: 10px; overflow-x: auto;
    font-family: var(--font-mono); font-size: 12px; line-height: 1.55; white-space: pre-wrap; overflow-wrap: anywhere; }
  .note { font-size: 12.5px; color: var(--muted); margin: 6px 0 0; }
  .stats.inline { grid-template-columns: auto 1fr auto 1fr; }
  .ok { color: var(--pick); font-size: 12.5px; }
  [hidden] { display: none !important; }
  body.pick .nopick { display: none; }
</style>

<div class="wrap">
  <header>
    <h1>Face picker</h1>
    <p id="lede">Load an STL, hover to highlight a flat face, click to select it. The page writes the options for <code>svg_to_stl.py</code>.</p>
  </header>
  <div class="main">
    <div class="stage" id="stage">
      <canvas id="cv" aria-label="3D view of the model. Drag to orbit, hover to highlight a face, click to select."></canvas>
      <div class="hint">Drag to orbit · scroll or pinch to zoom · right-drag to pan
        <span class="key" id="legend" hidden><span class="sw" style="background:var(--pick)"></span>SVG up<span class="sw" style="background:var(--hover)"></span>SVG right · amber outline: border kept clear</span></div>
      <button id="reset" class="stage-btn" type="button">Reset view</button>
      <div class="readout" id="readout"><span class="dot"></span><span id="readtxt">Move over the model</span></div>
    </div>
    <div class="panel">
      <section class="card nopick">
        <h2>Model</h2>
        <div class="row">
          <label class="btn" for="file">Open STL…<input type="file" id="file" accept=".stl,.STL"></label>
        </div>
        <p class="note" id="modelnote">Showing a sample plate with an octagonal hole. Open your own STL, or drop it onto the view. The file stays in your browser.</p>
        <p class="fname" id="fname">sample-plate.stl</p>
      </section>
      <section class="card">
        <h2>Selected face</h2>
        <p class="empty" id="noface">Nothing selected yet. Click a flat face.</p>
        <div id="facebox" hidden>
          <dl class="stats">
            <dt>Area</dt><dd id="s-area"></dd>
            <dt>Normal</dt><dd id="s-normal"></dd>
            <dt class="nopick">Faces on it</dt><dd class="nopick" id="s-tris"></dd>
            <dt class="nopick">Point on face</dt><dd class="nopick" id="s-point"></dd>
          </dl>
          <div class="row" style="margin-top:8px"><button id="clear" type="button">Clear selection</button></div>
        </div>
      </section>
      <section class="card">
        <h2 id="settings-h">Script settings</h2>
        <div class="fields">
          <label class="nopick wide">SVG file<input type="text" id="o-svg" value="drawing.svg"></label>
          <label class="nopick">Layer thickness (mm)<input type="number" id="o-t" value="0.2" step="0.01" min="0.01"></label>
          <label class="nopick">Edge chamfer (mm)<input type="number" id="o-ch" value="" placeholder="auto" step="0.5" min="0"></label>
          <label class="nopick">Min feature (mm)<input type="number" id="o-mf" value="0" step="0.1" min="0"></label>
          <label class="wide">Fit on the face<select id="o-fit"><option value="inside">Largest size inside the face's edge</option><option value="cover">Fill the face, cropped at its edges</option><option value="contain">Whole canvas within the face's bounds</option></select></label>
          <label id="l-margin">Border (mm)<input type="number" id="o-margin" value="3" step="0.5" min="0"></label>
          <label>Split faces<select id="o-pieces"><option value="connected">Picked piece only</option><option value="plane">All coplanar pieces</option></select></label>
          <label class="wide"><span>Zoom <span id="o-zoomv" style="font-family:var(--font-mono)">100%</span></span><input type="range" id="o-zoom" min="-200" max="200" step="1" value="0"></label>
          <label class="wide"><span>Rotate <span id="o-rotv" style="font-family:var(--font-mono)">0°</span></span><input type="range" id="o-rot" min="-180" max="180" step="5" value="0"></label>
          <label>Shift right (mm)<input type="number" id="o-sx" value="0" step="1"></label>
          <label>Shift up (mm)<input type="number" id="o-sy" value="0" step="1"></label>
          <label class="nopick">Output file<input type="text" id="o-out" value="fitted.stl"></label>
          <div class="row wide"><button id="o-reset" type="button">Reset placement</button></div>
        </div>
        <p class="note" id="pvnote" role="status"></p>
      </section>
      <section class="card" id="usecard" hidden>
        <h2>Use this face</h2>
        <p class="note" style="margin-top:0" id="usenote">Click a flat face, place the SVG, then confirm. The script carries on from here.</p>
        <div class="row" style="margin-top:8px"><button id="use" class="primary" type="button" disabled>Use selected face</button></div>
        <p class="ok" id="usestatus" role="status"></p>
      </section>
      <section class="card" id="cmdcard">
        <h2>Command</h2>
        <pre id="cmd">Select a face to generate the command.</pre>
        <div class="row" style="margin-top:10px"><button id="copy" class="primary" type="button">Copy command</button><span id="copied" class="ok" role="status"></span></div>
        <p class="note">Run it in a terminal from the folder that holds the SVG, the STL and the script.</p>
      </section>
    </div>
  </div>
</div>

<script src="/three.js"></script>
<script src="/orbit.js"></script>
<script>
(function () {
  // Same rules as svg_to_stl.py, so the face you pick here is the face the script finds.
  var NORMAL_TOL = 0.99999, PLANE_TOL = 0.02, FLAT_ANGLE = 0.5, FLAT_DIST = 0.05;
  var $ = function (id) { return document.getElementById(id); };
  var stage = $('stage'), cv = $('cv');

  var renderer = new THREE.WebGLRenderer({ canvas: cv, antialias: true });
  var scene = new THREE.Scene();
  var camera = new THREE.PerspectiveCamera(40, 1, 0.1, 5000);
  camera.up.set(0, 0, 1);
  var controls = new THREE.OrbitControls(camera, cv);
  controls.enableDamping = true; controls.dampingFactor = 0.12;
  scene.add(new THREE.HemisphereLight(0xffffff, 0x667788, 0.75));
  var headlight = new THREE.DirectionalLight(0xffffff, 0.7);
  camera.add(headlight); headlight.position.set(0.3, 0.5, 1); scene.add(camera);

  var C = {};
  var qs = new URLSearchParams(location.search), PICK = qs.has('pick');
  function readColors() {
    var cs = getComputedStyle(document.documentElement);
    ['mesh', 'edge', 'viewbg', 'hover', 'pick', 'on-pick'].forEach(function (k) {
      C[k] = new THREE.Color(cs.getPropertyValue('--' + k).trim() || '#888888');
    });
    scene.background = C.viewbg;
  }

  // ---- model state
  var mesh = null, edges = null, model = null, hoverR = -1, selR = -1, selPoint = null, arrows = [], pv = [], pvTimer = null, pvSeq = 0;

  function parseSTL(buf) {
    var dv = new DataView(buf), n = dv.byteLength >= 84 ? dv.getUint32(80, true) : 0, pos;
    if (dv.byteLength >= 84 && 84 + n * 50 === dv.byteLength) {
      pos = new Float32Array(n * 9);
      for (var i = 0; i < n; i++) {
        var o = 84 + i * 50 + 12;
        for (var k = 0; k < 9; k++) pos[i * 9 + k] = dv.getFloat32(o + k * 4, true);
      }
      return pos;
    }
    var txt = new TextDecoder().decode(buf), re = /vertex\s+(\S+)\s+(\S+)\s+(\S+)/g, m, a = [];
    while ((m = re.exec(txt))) a.push(+m[1], +m[2], +m[3]);
    return new Float32Array(a);
  }

  function analyze(pos) {
    var n = Math.floor(pos.length / 9);
    var nor = new Float32Array(n * 3), area = new Float32Array(n), cen = new Float32Array(n * 3);
    for (var i = 0; i < n; i++) {
      var b = i * 9, ux = pos[b + 3] - pos[b], uy = pos[b + 4] - pos[b + 1], uz = pos[b + 5] - pos[b + 2];
      var vx = pos[b + 6] - pos[b], vy = pos[b + 7] - pos[b + 1], vz = pos[b + 8] - pos[b + 2];
      var cx = uy * vz - uz * vy, cy = uz * vx - ux * vz, cz = ux * vy - uy * vx, L = Math.hypot(cx, cy, cz);
      area[i] = L / 2;
      if (L > 0) { nor[i * 3] = cx / L; nor[i * 3 + 1] = cy / L; nor[i * 3 + 2] = cz / L; }
      cen[i * 3] = (pos[b] + pos[b + 3] + pos[b + 6]) / 3;
      cen[i * 3 + 1] = (pos[b + 1] + pos[b + 4] + pos[b + 7]) / 3;
      cen[i * 3 + 2] = (pos[b + 2] + pos[b + 5] + pos[b + 8]) / 3;
    }
    // weld vertices, link neighbouring triangles that lie on one plane
    var vmap = new Map(), vid = new Int32Array(n * 3), nv = 0;
    for (var t = 0; t < n * 3; t++) {
      var key = Math.round(pos[t * 3] * 1000) + ',' + Math.round(pos[t * 3 + 1] * 1000) + ',' + Math.round(pos[t * 3 + 2] * 1000);
      var id = vmap.get(key); if (id === undefined) { id = nv++; vmap.set(key, id); } vid[t] = id;
    }
    var parent = new Int32Array(n); for (var p = 0; p < n; p++) parent[p] = p;
    function find(x) { while (parent[x] !== x) { parent[x] = parent[parent[x]]; x = parent[x]; } return x; }
    var em = new Map();
    for (var j = 0; j < n; j++) {
      if (area[j] === 0) continue;
      for (var e = 0; e < 3; e++) {
        var a = vid[j * 3 + e], c = vid[j * 3 + (e + 1) % 3], lo = Math.min(a, c), hi = Math.max(a, c), ek = lo * nv + hi;
        var o = em.get(ek);
        if (o === undefined) { em.set(ek, j); continue; }
        var dot = nor[o * 3] * nor[j * 3] + nor[o * 3 + 1] * nor[j * 3 + 1] + nor[o * 3 + 2] * nor[j * 3 + 2];
        var off = Math.abs(nor[o * 3] * (cen[j * 3] - cen[o * 3]) + nor[o * 3 + 1] * (cen[j * 3 + 1] - cen[o * 3 + 1]) + nor[o * 3 + 2] * (cen[j * 3 + 2] - cen[o * 3 + 2]));
        if (dot >= NORMAL_TOL && off <= PLANE_TOL) { var ra = find(o), rb = find(j); if (ra !== rb) parent[ra] = rb; }
      }
    }
    var rid = new Map(), regionOf = new Int32Array(n), regions = [];
    for (var q = 0; q < n; q++) {
      var r = find(q), ri = rid.get(r);
      if (ri === undefined) { ri = regions.length; rid.set(r, ri); regions.push({ tris: [], area: 0 }); }
      regionOf[q] = ri; regions[ri].tris.push(q); regions[ri].area += area[q];
    }
    regions.forEach(function (R) {
      var nx = 0, ny = 0, nz = 0, gx = 0, gy = 0, gz = 0;
      R.tris.forEach(function (i) {
        nx += nor[i * 3] * area[i]; ny += nor[i * 3 + 1] * area[i]; nz += nor[i * 3 + 2] * area[i];
        gx += cen[i * 3] * area[i]; gy += cen[i * 3 + 1] * area[i]; gz += cen[i * 3 + 2] * area[i];
      });
      var L = Math.hypot(nx, ny, nz) || 1; nx /= L; ny /= L; nz /= L;
      gx /= R.area || 1; gy /= R.area || 1; gz /= R.area || 1;
      var maxAng = 0, maxDist = 0;
      R.tris.forEach(function (i) {
        var d = nor[i * 3] * nx + nor[i * 3 + 1] * ny + nor[i * 3 + 2] * nz;
        maxAng = Math.max(maxAng, Math.acos(Math.min(1, Math.max(-1, d))) * 180 / Math.PI);
        for (var v = 0; v < 3; v++) {
          var b = i * 9 + v * 3;
          maxDist = Math.max(maxDist, Math.abs((pos[b] - gx) * nx + (pos[b + 1] - gy) * ny + (pos[b + 2] - gz) * nz));
        }
      });
      R.n = [nx, ny, nz]; R.flat = maxAng <= FLAT_ANGLE && maxDist <= FLAT_DIST;
    });
    return { n: n, pos: pos, regionOf: regionOf, regions: regions };
  }

  function colorFor(ri) { return ri === selR ? C.pick : ri === hoverR ? C.hover : C.mesh; }
  function paintRegion(ri) {
    if (!model || ri < 0) return;
    var col = colorFor(ri), arr = mesh.geometry.attributes.color.array;
    model.regions[ri].tris.forEach(function (t) {
      for (var v = 0; v < 3; v++) { var o = t * 9 + v * 3; arr[o] = col.r; arr[o + 1] = col.g; arr[o + 2] = col.b; }
    });
    mesh.geometry.attributes.color.needsUpdate = true;
  }
  function paintAll() {
    if (!model) return;
    var arr = mesh.geometry.attributes.color.array;
    for (var i = 0; i < arr.length; i += 3) { arr[i] = C.mesh.r; arr[i + 1] = C.mesh.g; arr[i + 2] = C.mesh.b; }
    mesh.geometry.attributes.color.needsUpdate = true;
    if (selR >= 0) paintRegion(selR); if (hoverR >= 0) paintRegion(hoverR);
    if (edges) edges.material.color.copy(C.edge);
  }

  function setModel(pos, name, isSample) {
    if (mesh) { scene.remove(mesh); mesh.geometry.dispose(); }
    if (edges) { scene.remove(edges); edges.geometry.dispose(); }
    clearSelection(true); hoverR = -1; $('readout').className = 'readout'; $('readtxt').textContent = 'Move over the model';
    var m = analyze(pos); model = m;
    var g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    g.setAttribute('color', new THREE.BufferAttribute(new Float32Array(pos.length), 3));
    g.computeVertexNormals();
    mesh = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.85, metalness: 0.05, side: THREE.DoubleSide,
      polygonOffset: true, polygonOffsetFactor: 1, polygonOffsetUnits: 1 }));
    scene.add(mesh);
    edges = new THREE.LineSegments(new THREE.EdgesGeometry(g, 25), new THREE.LineBasicMaterial({ color: C.edge }));
    scene.add(edges);
    paintAll();
    g.computeBoundingBox(); fitView();
    $('fname').textContent = name;
    $('modelnote').textContent = isSample
      ? 'Showing a sample plate with an octagonal hole. Open your own STL, or drop it onto the view. The file stays in your browser.'
      : m.n.toLocaleString() + ' triangles, ' + m.regions.filter(function (r) { return r.flat; }).length.toLocaleString() + ' flat faces found. Coordinates are in the file’s own units (mm).';
    updateCommand();
  }

  function fitView() {
    var bb = mesh.geometry.boundingBox, c = new THREE.Vector3(), s = new THREE.Vector3();
    bb.getCenter(c); bb.getSize(s);
    var r = Math.max(s.x, s.y, s.z) || 1, d = r * 1.9;
    controls.target.copy(c);
    camera.position.set(c.x + d * 0.55, c.y - d * 0.8, c.z + d * 0.55);
    camera.near = r / 200; camera.far = r * 30; camera.updateProjectionMatrix(); controls.update();
    headlight.position.set(0.3, 0.5, 1);
  }

  // ---- map frame, identical to the script's frame(n)
  function frame(n) {
    var up = new THREE.Vector3(0, 0, 1).addScaledVector(n, -n.z);
    if (up.length() < 1e-3) up = new THREE.Vector3(0, 1, 0).addScaledVector(n, -n.y);
    up.normalize();
    var right = new THREE.Vector3().crossVectors(n.clone().negate(), up);
    return { up: up, right: right };
  }
  function clearArrows() { arrows.forEach(function (a) { scene.remove(a); }); arrows = []; }
  function drawArrows() {
    clearArrows();
    if (selR < 0 || !selPoint) return;
    var R = model.regions[selR], n = new THREE.Vector3(R.n[0], R.n[1], R.n[2]), f = frame(n);
    var th = (+$('o-rot').value) * Math.PI / 180, ct = Math.cos(th), st = Math.sin(th);
    var north = f.up.clone().multiplyScalar(ct).addScaledVector(f.right, -st);
    var east = f.right.clone().multiplyScalar(ct).addScaledVector(f.up, st);
    var bb = mesh.geometry.boundingBox, size = bb.getSize(new THREE.Vector3()), L = Math.max(size.x, size.y, size.z) * 0.16;
    var origin = selPoint.clone().addScaledVector(n, L * 0.02);
    [[north, C.pick, 1], [east, C.hover, 0.6]].forEach(function (d) {
      var a = new THREE.ArrowHelper(d[0].clone().normalize(), origin, L * d[2], d[1].getHex(), L * 0.28 * d[2], L * 0.16 * d[2]);
      a.line.material.depthTest = false; a.cone.material.depthTest = false; a.renderOrder = 10; scene.add(a); arrows.push(a);
    });
  }

  function fmt(v) { return (Math.abs(v) < 0.0005 ? 0 : v).toFixed(2); }
  // ---- live preview: the script places the SVG on the picked face and sends back the outlines (only when run with --pick)
  function clearPreview() { pv.forEach(function (o) { scene.remove(o); o.geometry.dispose(); }); pv = []; }
  function pvLines(flat, R, color, lift) {
    if (!flat.length) return;
    var r = new THREE.Vector3().fromArray(R.right), u = new THREE.Vector3().fromArray(R.up), n = new THREE.Vector3().fromArray(R.n);
    var o = n.clone().multiplyScalar(R.pos + lift), pos = new Float32Array(flat.length / 2 * 3), v = new THREE.Vector3();
    for (var i = 0, j = 0; i < flat.length; i += 2, j += 3) {
      v.copy(o).addScaledVector(r, flat[i]).addScaledVector(u, flat[i + 1]); pos[j] = v.x; pos[j + 1] = v.y; pos[j + 2] = v.z;
    }
    var g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    var L = new THREE.LineSegments(g, new THREE.LineBasicMaterial({ color: color })); L.renderOrder = 5; scene.add(L); pv.push(L);
  }
  function requestPreview() {
    if (!PICK) return;
    clearTimeout(pvTimer);
    if (selR < 0 || !selPoint) { clearPreview(); $('pvnote').textContent = ''; return; }
    $('pvnote').textContent = 'Placing the SVG\u2026';
    pvTimer = setTimeout(function () {
      var seq = ++pvSeq;
      fetch('/preview?token=' + encodeURIComponent(qs.get('token') || ''), { method: 'POST', body: JSON.stringify(settings()) })
        .then(function (r) { return r.json(); }).then(function (R) {
          if (seq !== pvSeq) return;
          clearPreview();
          $('pvnote').textContent = R.msg || '';
          if (!R.ok) return;
          var bb = mesh.geometry.boundingBox, lift = bb.getSize(new THREE.Vector3()).length() * 0.0015;
          pvLines(R.segs, R, C['on-pick'], lift); pvLines(R.border, R, C.hover, lift);
        }).catch(function () { if (seq === pvSeq) $('pvnote').textContent = 'No preview: the script is not answering.'; });
    }, 120);
  }
  function zoomVal() { return Math.round(Math.pow(4, +$('o-zoom').value / 200) * 100) / 100; }
  function setZoom(z) { $('o-zoom').value = Math.round(Math.log(z) / Math.log(4) * 200); $('o-zoomv').textContent = Math.round(zoomVal() * 100) + '%'; }
  function settings() {
    return { point: [selPoint.x, selPoint.y, selPoint.z], rotate: +$('o-rot').value, fit: $('o-fit').value, pieces: $('o-pieces').value,
             margin: +$('o-margin').value || 0, shift: [+$('o-sx').value || 0, +$('o-sy').value || 0], zoom: zoomVal() };
  }
  function selectRegion(ri, point) {
    var old = selR; selR = ri; selPoint = point.clone();
    if (old >= 0) paintRegion(old); paintRegion(ri);
    var R = model.regions[ri];
    $('noface').hidden = true; $('facebox').hidden = false;
    $('s-area').textContent = R.area.toFixed(1) + ' mm²';
    $('s-tris').textContent = R.tris.length.toLocaleString() + ' triangles';
    $('s-normal').textContent = '(' + R.n.map(function (v) { return (v >= 0 ? '+' : '') + v.toFixed(3); }).join(', ') + ')';
    $('s-point').textContent = fmt(point.x) + ', ' + fmt(point.y) + ', ' + fmt(point.z);
    $('use').disabled = false; $('legend').hidden = !PICK; drawArrows(); updateCommand(); requestPreview();
  }
  function clearSelection(silent) {
    var old = selR; selR = -1; selPoint = null; clearArrows(); clearPreview(); $('legend').hidden = true; if (PICK) $('pvnote').textContent = '';
    if (old >= 0 && model && mesh) paintRegion(old);
    $('noface').hidden = false; $('facebox').hidden = true; $('use').disabled = true;
    if (!silent) updateCommand();
  }

  function q(s) { return /^[\w.\/-]+$/.test(s) ? s : '"' + s.replace(/"/g, '\\"') + '"'; }
  function updateCommand() {
    var el = $('cmd');
    if (selR < 0 || !selPoint) { el.textContent = 'Select a face to generate the command.'; return; }
    var stl = $('fname').textContent === 'sample-plate.stl' ? 'your-model.stl' : $('fname').textContent;
    var parts = ['python3 svg_to_stl.py ' + q($('o-svg').value || 'drawing.svg'),
      '-t ' + (+$('o-t').value || 0.2)];
    if ($('o-ch').value !== '') parts.push('--chamfer ' + (+$('o-ch').value));
    if (+$('o-mf').value > 0) parts.push('--min-feature ' + (+$('o-mf').value));
    parts.push('--fit-stl ' + q(stl));
    parts.push('--face-at ' + fmt(selPoint.x) + ' ' + fmt(selPoint.y) + ' ' + fmt(selPoint.z));
    if ($('o-pieces').value === 'plane') parts.push('--pieces plane');
    parts.push('--fit ' + $('o-fit').value);
    if ($('o-fit').value === 'inside') parts.push('--margin ' + (+$('o-margin').value || 0));
    if (+$('o-sx').value || +$('o-sy').value) parts.push('--shift ' + (+$('o-sx').value || 0) + ' ' + (+$('o-sy').value || 0));
    if (zoomVal() !== 1) parts.push('--zoom ' + zoomVal());
    if (+$('o-rot').value !== 0) parts.push('--rotate ' + (+$('o-rot').value));
    parts.push('-o ' + q($('o-out').value || 'fitted.stl'));
    el.textContent = parts.join(' \\\n  ');
  }

  // ---- picking
  var ray = new THREE.Raycaster(), mouse = new THREE.Vector2(), pending = null, last = null, down = null;
  function pick(ev) {
    if (!mesh) return null;
    var r = cv.getBoundingClientRect();
    mouse.set(((ev.clientX - r.left) / r.width) * 2 - 1, -((ev.clientY - r.top) / r.height) * 2 + 1);
    ray.setFromCamera(mouse, camera);
    var h = ray.intersectObject(mesh, false)[0];
    return h ? { ri: model.regionOf[h.faceIndex], point: h.point } : null;
  }
  function showHover(hit) {
    var ro = $('readout'), tx = $('readtxt');
    var old = hoverR; hoverR = hit ? hit.ri : -1;
    if (old !== hoverR) { if (old >= 0) paintRegion(old); if (hoverR >= 0) paintRegion(hoverR); }
    if (!hit) { ro.className = 'readout'; tx.textContent = 'Move over the model'; return; }
    var R = model.regions[hit.ri];
    if (R.flat) {
      ro.className = 'readout hov';
      tx.innerHTML = 'Flat face · <span class="num">' + R.area.toFixed(0) + ' mm²</span> · normal <span class="num">(' +
        R.n.map(function (v) { return (v >= 0 ? '+' : '') + v.toFixed(2); }).join(', ') + ')</span> · click to select';
    } else { ro.className = 'readout bad'; tx.textContent = 'Curved surface. The script needs a flat face.'; }
  }
  cv.addEventListener('pointermove', function (ev) {
    last = ev; if (pending) return;
    pending = requestAnimationFrame(function () { pending = null; if (!down || !down.moved) showHover(pick(last)); });
  });
  cv.addEventListener('pointerleave', function () { showHover(null); });
  cv.addEventListener('pointerdown', function (ev) { down = { x: ev.clientX, y: ev.clientY, moved: false }; cv.style.cursor = 'grabbing'; });
  cv.addEventListener('pointermove', function (ev) {
    if (down && Math.hypot(ev.clientX - down.x, ev.clientY - down.y) > 5) down.moved = true;
  });
  window.addEventListener('pointerup', function (ev) {
    cv.style.cursor = 'grab';
    if (!down) return; var d = down; down = null;
    if (d.moved || ev.target !== cv || ev.button > 0) return;
    var hit = pick(ev);
    if (hit && model.regions[hit.ri].flat) { showHover(hit); selectRegion(hit.ri, hit.point); }
    else if (!hit) clearSelection();
  });

  // ---- inputs
  ['o-svg', 'o-t', 'o-ch', 'o-mf', 'o-out'].forEach(function (id) {
    $(id).addEventListener('input', updateCommand); $(id).addEventListener('change', updateCommand);
  });
  ['o-fit', 'o-pieces', 'o-margin', 'o-sx', 'o-sy'].forEach(function (id) {
    var f = function () { $('l-margin').hidden = $('o-fit').value !== 'inside'; updateCommand(); requestPreview(); };
    $(id).addEventListener('input', f); $(id).addEventListener('change', f);
  });
  $('o-rot').addEventListener('input', function () { $('o-rotv').textContent = $('o-rot').value + '°'; drawArrows(); updateCommand(); requestPreview(); });
  $('o-zoom').addEventListener('input', function () { $('o-zoomv').textContent = Math.round(zoomVal() * 100) + '%'; updateCommand(); requestPreview(); });
  // the placement the page started with: the script's command-line values when run with --pick, otherwise the defaults
  var START = { rotate: +(qs.get('rotate') || 0), fit: qs.get('fit') || 'inside', margin: +(qs.has('margin') ? qs.get('margin') : 3),
                sx: +(qs.get('sx') || 0), sy: +(qs.get('sy') || 0), zoom: +(qs.get('zoom') || 1) };
  function applyStart() {
    $('o-rot').value = START.rotate; $('o-rotv').textContent = START.rotate + '\u00b0'; $('o-fit').value = START.fit;
    $('o-margin').value = START.margin; $('o-sx').value = START.sx; $('o-sy').value = START.sy; setZoom(START.zoom);
    $('l-margin').hidden = $('o-fit').value !== 'inside'; drawArrows(); updateCommand(); requestPreview();
  }
  $('o-reset').addEventListener('click', applyStart);
  $('clear').addEventListener('click', function () { clearSelection(); });
  $('reset').addEventListener('click', function () { if (mesh) fitView(); });
  $('copy').addEventListener('click', function () {
    var t = $('cmd').textContent, done = function (ok) {
      $('copied').textContent = ok ? 'Copied' : 'Select the text above and copy it';
      if (!ok) { var r = document.createRange(); r.selectNodeContents($('cmd')); var s = getSelection(); s.removeAllRanges(); s.addRange(r); }
      setTimeout(function () { $('copied').textContent = ''; }, 2500);
    };
    try { navigator.clipboard.writeText(t).then(function () { done(true); }, function () { done(false); }); } catch (e) { done(false); }
  });

  function loadFile(f) {
    if (!f) return;
    var rd = new FileReader();
    rd.onload = function () {
      var pos = parseSTL(rd.result);
      if (pos.length < 9) { $('modelnote').textContent = 'That file has no triangles. Open an STL exported as a mesh.'; return; }
      setModel(pos, f.name, false);
    };
    rd.readAsArrayBuffer(f);
  }
  $('file').addEventListener('change', function (e) { loadFile(e.target.files[0]); });
  stage.addEventListener('dragover', function (e) { e.preventDefault(); stage.classList.add('drop'); });
  stage.addEventListener('dragleave', function () { stage.classList.remove('drop'); });
  stage.addEventListener('drop', function (e) { e.preventDefault(); stage.classList.remove('drop'); loadFile(e.dataTransfer.files[0]); });

  // ---- sample part: plate with an octagonal hole and a sloped front edge
  function samplePositions() {
    var s = new THREE.Shape();
    s.moveTo(-70, -35); s.lineTo(70, -35); s.lineTo(70, 28); s.lineTo(50, 35); s.lineTo(-50, 35); s.lineTo(-70, 28); s.lineTo(-70, -35);
    var h = new THREE.Path(), r = 12 / Math.cos(Math.PI / 8);
    for (var i = 0; i < 8; i++) {
      var a = Math.PI / 8 + i * Math.PI / 4, x = 30 + r * Math.cos(a), y = 2 + r * Math.sin(a);
      if (i === 0) h.moveTo(x, y); else h.lineTo(x, y);
    }
    h.closePath(); s.holes.push(h);
    var g = new THREE.ExtrudeGeometry(s, { depth: 8, bevelEnabled: false, curveSegments: 1 }).toNonIndexed();
    return new Float32Array(g.attributes.position.array);
  }

  function resize() {
    var w = stage.clientWidth, h = stage.clientHeight;
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.setSize(w, h, false); camera.aspect = w / h; camera.updateProjectionMatrix();
  }
  new ResizeObserver(resize).observe(stage);
  function themeChanged() { readColors(); paintAll(); drawArrows(); requestPreview(); }
  matchMedia('(prefers-color-scheme: dark)').addEventListener('change', themeChanged);
  new MutationObserver(themeChanged).observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });

  readColors(); resize();
  if (PICK) {
    document.body.classList.add('pick'); $('cmdcard').hidden = true; $('usecard').hidden = false;
    $('o-pieces').value = qs.get('pieces') || 'connected'; applyStart();
    $('settings-h').textContent = 'Placement';
    $('lede').innerHTML = ''; var fl = document.createElement('span'); fl.className = 'files';
    fl.textContent = (qs.get('svg') ? qs.get('svg') + ' on ' : '') + (qs.get('name') || 'model.stl'); $('lede').appendChild(fl);
    $('lede').appendChild(document.createTextNode(' \u00b7 click a flat face, place the SVG, then press Use selected face.'));
    $('usenote').hidden = true;
    $('modelnote').textContent = 'Loading your model\u2026';
    fetch('/model.stl').then(function (r) { return r.arrayBuffer(); }).then(function (b) {
      setModel(parseSTL(b), qs.get('name') || 'model.stl', false);
    });
    $('use').addEventListener('click', function () {
      if (selR < 0 || !selPoint) return;
      $('use').disabled = true;
      fetch('/select?token=' + encodeURIComponent(qs.get('token') || ''), { method: 'POST', body: JSON.stringify({
        point: settings().point, rotate: settings().rotate, fit: settings().fit, pieces: settings().pieces, margin: settings().margin, shift: settings().shift, zoom: settings().zoom })
      }).then(function (r) {
        $('usestatus').textContent = r.ok ? 'Sent to the script. You can close this tab.' : 'The script did not accept that. Check the terminal.';
        if (!r.ok) { $('use').disabled = false; return; }
        setTimeout(function () { try { window.close(); } catch (e) {} }, 400);   // browsers allow this for a tab the terminal opened; if not, the message stays
      }).catch(function () { $('usestatus').textContent = 'Could not reach the script. Is it still running?'; $('use').disabled = false; });
    });
  } else {
    setModel(samplePositions(), 'sample-plate.stl', true);
  }
  (function loop() { controls.update(); renderer.render(scene, camera); requestAnimationFrame(loop); })();
  window.__picker = { get model() { return model; }, select: selectRegion, camera: camera, pick: pick };
})();
</script>
'''
_THREE = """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
34zhc/LPAJ8UoR5l8usCnwvktgTlzK9jH4zSUC5GkbMYSdGJA5RySf/FlAtlWyh6QZ65ckV24sULoEcdA6x5CYjF5M942lNlIZTc
NdWUFvehtaGYMx1/mRNaizs9HGMbHdkoBuFdTB/3IKuuNFOfm142/RpYq3BK8pBGyEKUO+NqmQ0JgKJDr46CfWDILzNvYdiooNZR
E2aOCmodOtmnhnN0tRaX607JjNncNTGb2NKkOYR0YOw0twobR/iuAV9B/niMRzmG+I3LwZ2rxWRpOlNDLzSUyHemV9GlRbwzvZYu
b0KivgQykWIIOc5yQyR4lWb4SKuGj1g3fKSVw0esHT7S6uEj1g8faQXx0TUa4iNbRXzk6oiPXCXxkaMl3tzeG6iPj1z98ZGrQD5y
NchHV6iQK0Qgjob3qKTiPSrpeI9KSl7dtNLO77dZWS9XdMbn9fq+K4w3NGBE7083it6vuiZk5FPe9jZmDXpNLmmXRvG94ULPt9zj
+Rde3/kX3tD5z72L8++9dvNt922+8VZN/z/nVs233qT5bvdnvuOFmW+8ItP/z7ki863XYr7bZZhvOyOYfvzGA8J1Peqnc7r1+ns5
9T9zGWddVXm5gxtuBzfcDm4YcqcLPVKJYIoh7kQqEaCFrPJ8a60cpoQ/rz6Q68fCOQfVHhauxJV8aXMaT0Rq98LmMtxMX/X8gb7T
tOkqUyauMmXiHQRyMKrErfB8LK4wZeKaE3kSVXHgVMXVpUxcb8r4CpQ1QFd5VfTQd0VM33Bdy3bj2t2pZeK+VCbuS2XyvlRG96Xq
XuNruvUD0wpK2vtQb+T6zobuB9nWA5mqb1KR3FT1yFDW25HJBjrZ2h/jm7aQfVYDGPKUTFnbhstMdC2sEeMkltCdJtQKF5w43MZ0
tYnqZmfWEQ4uAEYIQpzaiL0+mOMMvWy0MihzSWzcaOl2T0RMDrV2C6JdRKu2zkRMCD1JK4fP0Ja8hwaulLx4XTHgA+1W59c0m+Nx
NH5zru4nkQVpwX19DacjNyrcz7mpBgsJy4nGoziL9Gtj32VaDbzpYU8ri5xK08omorIk9queV8FlOsNwfe1VwX/PtaN/09Wi/8jr
Q/9hl4L+9133+dde6vnX3935v/aGzp+/bPOVt2v+zJWa73GJ5rtem/lfc0vm33EdRr0J9E2HLpH3ZicuTnvdcctJZClhXLjUvpQS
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"""
_ORBIT = """eNrtPWt328axn6lfsdWHilRISnZu0lSqkuNacq1zLUu1pJuqObk5ELE0EYMAAoCS6Nb/vTOzi31hAYKUfPvI1fFD3MfM7Mzs7Mzs
g302XSSTMkoT1h+wv21t9fb22HUSRx84u8qDyYfbII5fpkmZp3ExZFHJ5kGUlPC3YOWMs+1Fts3CKOcCRnr7M/w2XmSs/8UNu12y
kE+DRVwOxgiYgMPPeX4LgEYs5lOAly4KzvZYmS4mswOWJnw0jZL3PIeaO151+WuazqHHPArDmIs+Q5bm4rf7GeexBlHepxWIIst5
EGLD4pdFVMwqcBdBAtDy6P2sNIAZ9HzBJmUe7815GewVs2ha/jdfUpsgz9N79oEvCy9ConmrN0mTomQ/TWYBlJ7c8aRkR8DdXq9c
ZvyA7YiKna3ep0PVuCiDvPS0pXK7KU9CT0MoFc2gXRwUheBzJTzGH0poUbCr1+9OTsbU/zgqsqCczIBwFL0Any8mZZr3pSyHLEzn
JzGfIzqhIb1esch43h8c4u/RlPXNNkdHR2yRgNyjhIfQA2GmMR/fB3nSZzsCu0XZAbsCTSo4tAxZFuQBcB0o2tZAt1lUsAT4Pg+S
MADqluMd1ow+TCcLSW+FnYPY8ib021WHbVbM0kUcAq6S3XIGmhCyQGg6SOE9Ly2qxuwi5kFB7dh2DtzlOc/HFt3AUNBARW45i4qx
4CwIT/yiK8xxGIM6ZKC1l4C8TNk0iAEZ/BJGRXALcwE74jBxLFsKEk+wMgQwIE9OALbFCGCMvBRDitNJIKbtlE2BBTDBYSrlnCol
kSmyqgC1T0GoGr7kxhFL+L3UqP/hqDdfglogttcgrWmQs2W6YBOYbWEax0tgBwMJsnRRgtQueF5kaDju+EuQeR7A5Ic2A41lHiWg
omWQTDig2teMmgcPRsVpAsoWlUsv4o9oOSy853k5S9/nQTaLJs2IyeK4SGVhK0LiGLvjeRlNwHiC2VhkMF2IgDi9h9/iaA48HSNg
6P8OTQEq+D6K9SwoZ+OLU5YHYRQk0Mik6SKNg/xF8j4W7EDsst2WSaXVTAK0GgvEfsJnaR59BHXqQvrpFJVpSPoCqwLP74KY/QBW
OhnCVH1gP7L5oqCZFLBicTtSbUDhfgAD/JxdnA7pX/Yj6F5UzkA82BEtfcL+IKpsubz4GM0X5awa3sgWho8dTg9vezEeOcdwyuD/
YhKxMJhnYN1ZHywaCDUY6NFXVSA9OeOGxE4aNkq/mpkFrIlguTgssjAwaIJMjeZi+sVpmrlT91hCPhIz3rARouJVgLMN1WC8/xUN
5QoNQZoRRKhcoAAlVYWYfkSpmgmHYr0D87aNc2QbTEDObmHJB0sdokmZw9oQ3UYx8GpsM6hmhBAAQHcHIacLmSBVhW0vM07G6dl4
v9W45WkJNNQBv8NyXgNNzXlX4FmQJB7Y6Bu4gKGpCVWVF5Occ6gKJtgtEQJTFhfWJkI6RFQwvdDspAmoPxBxn+ZxOCqwp+E/Tcgc
ga5oosDVuNDYfyfHlEUPHNZ0dDdgzeSGX8KyBfo5Pn0OFmWKKkdmSfCWS8tuLHFau7H9SDZ7Sg1HuEqCjnrrumrIz+WQv9yXPkJB
AxbWCtarhE2zAun7el+Sju7ElAhQzprFz0L6Tb3em5NXV+A5vcB2b2A27Ayp+PqiKrzOZNG70z+9Vk3foeMoK/54fnV1flbVHKf3
yQ6WfyKaz8iZvF2UZWoZJSz+oyh1aBFr6dn59eXJ+N351YurE4Hm7PT4+M2JXX98/ubNjUWeWXvx4q0m5Ao9VSacVIMQcmC5puH8
rUJxdX798rVFwtX353Yl4f/JwoM2JOewKLiuwj5ODP1xPInB0+8bTlGWFhHqimooY4mqvN4DDYnbGsuIEMNlOz4/Y1y6VUgfThKO
7q/BiJ+0twWePjnHyJVkEccITipWtriNowkD/3SWhnLR0DAAl7XyupEV/OS8XOQJhCXgZuE0HIMPcrgl2GcBkmtWEK8DDMZcBnVw
MXhKPLlKzYFpcD7/vqfLxkEoYo03BIWjEw0MDFHPISBKACjqvHRvW5lpOLQ1Govgjl9WFqE+1GKSZrzSpDF8WPaZWVahF2VKlayW
jj7ZXSpdspqSMtVIJfVeTaaHyn0bZ03BjQ56Nvi6fBTrqkG6p5Ewxxd5+rNYXMARzKOHvgUvlAEgyahvB6xWw8q2yzIpqUs0DuO3
YDUqNompB8ZYzBFaNh5gMLhsgBlEyz0L0FyD6aZIC3zDW15ivAer5T0nR3QeQPYBWmR5dAeIxmPwghX7BSV+/ovwOJ1Oi9bYpEj1
QosUUrhDy0nwEBUmqF8WgQ3oz1DA8wTQ9gdjwPIqT+fX4E0KBEVfZ0CGHvRsf8ieDcHRH1Tc1WhOEwgZChwYfqqs3TjC4rJvNYfg
HiyNVGP/MJ3WmuzG0ZhdIKEBfjcsvWxXxQ+myVGsV0u+FIDsn2nivKougPWEoKTe63k5hlChNr3JWRc+g5QvODTbyxFKbAR/MA9F
3tSWBTvIsnhpDFNIVIALyLROQYLsI8GpfCEBVQLS5lWKWwlT0jE4lC0pFSHINjyc3/6WyelyZE4YbWuBq9QS/Y8+Q9tfdQaCyfz3
BxrJpzoyO2Aw4DorA/viSC8WxzwuA1m+KwFZocVhDQisVR4QWNoAQFIMiy/o9bpUrYFfY0Il4ZDCiiBzIaCDlggTcw+OOqQjC/C1
QxnGbsl+MUgR481KW50o89BoBbGpamVHlpYWRMUrjDF5n+AOUAmMIgAyMOVEXUTAO1IJgAGVwHhpMh4KJqqW3zrtRlU7CyQgckBC
iRcklH/rtNMga2QeyTGoEdSEKvMO0Kwv0gHiY5QQrqHrtDBDw2sK4wHulnwrKftCErYHpus7l4Q6zoOVZGmivDqGKtlFw2wlNpmj
NE67jiazlKqZ1TY0tZYYWHAFvQymasE2qjDjsSjYLqpxEItAVY1HVrYPyQ/QO6gqSecdkq6sARtIE43xbeXGA1EYsSMhMm+5yhSi
xaXY17SJposGvu0lMiEUNr2PCM7Jqg99Fs2wwq5Nc6AakOqmWy5Ncjm5rMbe12zwrneYmqFFT/gusOKN7ojsdZe/ytOodMPrgFYL
rxiNXup6NT8TYvsPL8q6P76JcLyrE+RcwIh1WaKMFWllJyWg8Rw2qCLgE6pCAErQ0LFF+jZ+gEme3j55enV8br2tHTQrMc9EKiC9
XUx7CO8oKg5EO5wdMJ2EMmBOK4tB/BhdDaV3K7Nn2CmpEp2D/30OxvLk4lIBWRQojWIOqZyR8IhAafL0oUrdTNKi/7D3fMAERx8A
wB77xpQuBiAvKXAI2d//bnmnGGDQHL9KL0H1wIo0RmOCLATwDfgTQgq26wrbI6XT/Rft1w4UiNps7xDlwPJukt0hbhQ9DOo8fUzy
ql4mt8zsl/auRerR1orK8RbNqUzGpJ/6AyM4xaGmRWsUbcT2OUcD64b3mNCDzUJosaAQ/6X4fAaf7aBwJaQspYy/ShZciM9mwqAj
JNriJRiUUvuednzXA0G5LrGZinAoI3aJHzeBg3utCsoJxAwbwMAKDeQMl7omKMAwZJvYpWxntoIqmf1UcBeZCfU6U5bLsPDexM9v
jkQezZiXza0baGjIOG1VHpl3nv+NyY1xOSl22Ce5sMpdXkpU4OZUGMJkxJ3P73QaQ6b8aLSQs1fZvi0V5RJSmX881MUU46mM6ltK
qY4g7Bd5WsqnHoDtp4+UQT2oKiGTesCey2QrZlh/qpp/aRZSs/8yS1Qi9oB9VS+vgHwtM1kylvElcdQg0I7S3hL+iKVosshztJjK
EEZG7hGWiTQPowRAFiaLVL2ZdtAuz+DQ05ZW0dYORL5aJzUI7XQ1Z0Wwb5MNFlDkLhKZhjqc5xbRoi0agG4t62PztcXtpk7ooWEX
3NCsG2LaJuyGmpp2QU4NW9FjW7VcNSRA7Jy3kZgCb+TrffHPbi37QntIcp2socHdSXL/a+AJdJbeg5s2/v1XQyPRKjalBl6QZhpH
eFJ65fU5thBgBzpz4AV2na0Chc6uD5ASPNLTli29a8sguvk+Ca/PQhW7CVdHJJcNE39XxTei5mUaL+ZJ32ot3F80LRgx/AVMCLbB
swFmKwXPddNHiggdySgfm6KWO71GOL6S4g6sY0/IGxTXSs4Y66Vv+9gTFnXi5bPm+KSzLFT7SZ4WhcppO9sKQ4OxykGty2cj6aA2
hKjYf6FjCvTrDeRl8XyJ3PQ+lOf2qB4dAawVixKevbPEu/E2QZOE+5K6YUWam/rm6vyW62x5ImLJ0qioH4UyxI8bj7peFq6VaF8r
015FN5hyoTLjpJWEE/PkfTmT4oJNyilO2pJ23e9wQ2XC0WuiowdphnVC0asBOWB3ZeqoDBKHMQhuzzH2z74Br0TajXtx9I5Ob03i
CLC+5qQbdIoNtnkC4hoEvzBeUBZe0Mk+1Ew4jQEeBxjzLR2fC9OG6KQK7roc2KvkOzbRDW2q53LGG5E/GgYF9+bRcK1p7tMnzxE3
W6FSo4HLADV4B6yYdiO7kM4QYcK1vkHpDur7KCxn3Xil+OSQgOrkEHCbwjGKeUcS1uGryS6ZUEk4HFGjsyeae6BRecP8NI69fv/i
3dvTt386sM/kjn/GUzUT2HSC6YJHTWFHLfmQoFGTGDGCgRGjKZPHlvRZUhVImeeWzAxBZZzd1U8ZNHLNzhcoc3L8yKVWirKuoRIe
+d6RAUyFaJtpqm/T25NlRkfOm2EWFXUou/Z4vWnN9u1zJ41jpGwc7XlaPSCy92gMHnUwtUEevbMSRj4/kyCeJk+pAbv/Bhqw92vW
AJ3doGNQdIwPdxcKgC8TzsYJcMoTmNkPpTsweLiNQQk5zMiIkKsvgeqYSofTIvVN9dIggyNlfrxpCK0cTMfIhBoiHbw+FZ4L9Egc
LFVs/hQ4MDfXyjWIr7vh0V3kHsTiVrnvCtTQSm0Mah670B7zEK11KqTNtXWPMZg+266Z+xg/NCzK0qVbcriFMKMSkxGVA+WHuWyG
WVNB4QPrvE3DMafVgmtRwrXEpvMjltQqQEMzKWPlXI2OS9j62DfMpl7YnTzHwGOPLTh/qMPB1aEJTG3mCfaq5NDG3G2Yemtxtkp7
WXwVQIY6x9Y0D9SZbw2trzJp44eh/n1pNDG5ILNzG/EAFR4GjlMiSUdwerq1Ne2H1PhF0hWckQ71mtI1lMQCs66yba3HAJnhr40H
Q9IEJFJcqzOAxuJWwP2RyUyROklDM4kywXtaggI8AT6GI9465KDtWFV54Qi+17ORqqsB8HML9ws/HDbgkEfDHTyjz4CJzo6beGoo
rATPhljEIXMTzehJEH0y1NXsoaWHKZBcaAN6Jrdw0r6AOIzO7kFuARQQc2e4W73IC3HEuxA9hTLIzsfiNmrfdpdsjfS7yUIx9Z5h
w6ptTBV5tF7mSiCvhxk6NaAGp0h2+gF4+CMYoPdcmbZazY07Te081ANt33xFIXQTbDgu5VQ9U1UViwS05WpoN83QlEGuDxvM6JKt
xXnfwtCZ7T7n7T+d5/aY12e438+Rezs45MahjhqHarqV4bIZxk0zjBsLhk5RkodY/JJjUuMBI3048Yg4dvEf0+UymAJW2cxWd2VK
oyrWwrDBCq4e+vtiSmfQOgO6E9tmsZ6KXnnkebDKXK6iuiUuWtPCOv7ir8O+qkF7Jvv/R4mbRomrVfaxS9OvTFnNEfs09V8nfFst
+v/URVIJyFki3cSFbKIPTqjeS5VrJdYuPacpLIB6O8KRTmuSoaOENlyx6xLuumC7ZqEzpZsv152J9a3WnpV3FckgAU+qws0xiw45
pphfXcJ1aXEple7jiru4tJ8v7lY2Z5ytI6SrmRPScQpx8X/AxHa+P1sgDzleYZLdSRrs0G3tnQOzKONJVdCTR1Itipwol8kfvIh9
fnwu3g1qccGtw5v/WsO0KHqqYeK67QzyyQk3cDya7LrAK5IAxsXKRAW9ptGUmaBnA4JEPN9B9xzpXAW8zsPgpP6E024NZjvsniy4
TeXms06WFB4i4LItvQNS2s9BjBuOiAvM3zF/RR/vUN1HCZzDqQoOVaqO5PJiIs6h+IQq3kVw5blfCc7ory/dGS8nUNarOXH1rDMc
8bZCM6TnnSFRhswLSD6E5oc0wlOsVqq0YpTZzuFT7SWIA/OeXn0n0GMiRPvWzTV10sA6LUz4mhlWf8TCok0maOGBNcj04o0PUYCP
rVkF1cNr1k1D75rbPLhey5aeamMPDs5RN99FbFpFu1NQW169RAi21a4frmA2HgH/fJz+PxrqSpZ/XolvdZi+TQ8gWKls0eg3Tde+
V1zG8Ly70eGGx+ZQffc7Wu5QGa8VtmYTfW7Dmo5MWxrftpZFaW8b0PwwlazRRK5U7fZd+2ZTaNjLJ7DPTb59M2bXInSfRy0bss2b
OH7p+/y7f5MrTmvqqbODy+svqbgTSb3lueptFS9nWzZ+mwgGo9+ifFjrs1vqGQtdLqZUx4na1ZI4TLTH15WPXn417Sqvw6y2GePf
u24gRqfGP4NVZMZ2qQo6vB64k5J0LKfyoLWBFUfFZS/nGRPTHTFfD6ugbORR9FZuJfS8S7p5f063saykh2DDWq7vd/TaN2ra6CQH
pIFIx/VocT5a3cTnK4QJr7u1C1NfMmzmkGNM0Gg8gn+1lF07ExWB3eVtXZDcdFgbKLEvxddlcCv0+fGq8vn83I39R5WX/CdZyhan
0rqk+0jXsjn92us1vcPW7Pbpm8KPcf4aUtibE1SzIU9qQVZl/B9P+QpRP9JOdNgHWGMI601l/7Sj3P7ms87dJfic7rDxSsXnCjRp
U0M8gO9GGZ64evUzGl2grH5CowsU3/MZQ/lCQQZfFQCXOQ4EO8Q4u0NufFXjCcE3PLbRuX/9oY124uRDtpBrD6onDllA21J56T5E
KXUD1fGTeoUb0/Zw67F6GRmvhwG8eSFemYQlZqgf5O7Lt7MHQ9oBk49Sjz/rF3EIKuEPPAQFmwzwrhdsnON1TetOChKU0n03OR5i
JjyYMQvuojT3faPHmt+o4f0KDXHo4rN+8Ycmq/E7PdzvIVFfqnEWZLWv1LC/aGODr9LwtljxzLg4+0wezOavi9f2UwCwk1A+9Dem
rQ6nteGems9LU6B45AZa9WYYghw1+ud6nsFfidWQxZEpmcOqhS2ZI1tSABGmO87gfwAj0wFH"""

def pick_face_in_browser(stl_path, rotate, fit, pieces):
    import http.server, threading, webbrowser, secrets, zlib, base64, json, os, urllib.parse
    token = secrets.token_urlsafe(9)
    three = zlib.decompress(base64.b64decode(_THREE)); orbit = zlib.decompress(base64.b64decode(_ORBIT))
    stl = open(stl_path, 'rb').read()
    ptm = trimesh.load(stl_path); pregs = find_regions(ptm); pflat = [k for k, r in enumerate(pregs) if r['flat']]   # for the live preview
    got, done = {}, threading.Event()
    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def _send(self, body, ctype, code=200):
            self.send_response(code); self.send_header('Content-Type', ctype)
            self.send_header('Content-Length', str(len(body))); self.send_header('Cache-Control', 'no-store'); self.end_headers()
            self.wfile.write(body)
        def do_GET(self):
            p = urllib.parse.urlparse(self.path).path
            if p == '/': self._send(('<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">' + PICKER_HTML).encode(), 'text/html; charset=utf-8')
            elif p == '/three.js': self._send(three, 'text/javascript')
            elif p == '/orbit.js': self._send(orbit, 'text/javascript')
            elif p == '/model.stl': self._send(stl, 'application/octet-stream')
            elif p == '/favicon.ico': self._send(b'', 'image/x-icon', 204)
            else: self._send(b'not found', 'text/plain', 404)
        def do_POST(self):
            u = urllib.parse.urlparse(self.path)
            ok = u.path in ('/select', '/preview') and urllib.parse.parse_qs(u.query).get('token', [''])[0] == token
            if not ok: return self._send(b'no', 'text/plain', 403)
            try: req = json.loads(self.rfile.read(int(self.headers.get('Content-Length', 0))))
            except Exception: return self._send(b'bad', 'text/plain', 400)
            if u.path == '/preview':
                try: res = preview_for(ptm, pregs, pflat, req)
                except Exception as e: res = dict(ok=False, msg=f'preview failed: {e}')
                return self._send(json.dumps(res).encode(), 'application/json')
            got.update(req); self._send(b'ok', 'text/plain'); done.set()
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    q = urllib.parse.urlencode(dict(pick=1, token=token, name=os.path.basename(stl_path), rotate=rotate, fit=fit, pieces=pieces,
                                   margin=a.margin, sx=a.shift[0], sy=a.shift[1], zoom=a.zoom, svg=os.path.basename(a.svg)))
    url = f'http://127.0.0.1:{srv.server_address[1]}/?{q}'
    print('Face picker:', url); print('Opening your browser. Click a flat face, then press "Use selected face" (Ctrl-C here to cancel).')
    webbrowser.open(url)
    try:
        if not done.wait(timeout=1800): raise SystemExit('Timed out waiting for a face to be picked.')
    except KeyboardInterrupt:
        raise SystemExit('Cancelled.')
    finally:
        srv.shutdown()
    return got

if a.pick and not a.fit_stl: raise SystemExit('--pick needs --fit-stl FILE')
if a.attach and not a.fit_stl: raise SystemExit('--attach needs --fit-stl FILE')
# ---- automatic edge matching ----------------------------------------------------------------
REACH = a.reach                # mm the sheet is grown past a sloped wall before the model is subtracted
WALL_MIN_ANGLE = 10.0          # a neighbouring surface within this many degrees of the face is not a wall

def boundary_shifts(tm, regs, which, NRM, RIGHT, UP):
    """For every boundary edge of the face: how far its outline moves, per mm of height, if the wall
    next to it simply continues upward (in the face's 2D frame; outward = away from the face)."""
    members = np.zeros(len(tm.faces), bool)
    for k in which: members[regs[k]['idx']] = True
    V2 = np.column_stack([tm.vertices @ RIGHT, tm.vertices @ UP])
    smin = math.sin(math.radians(WALL_MIN_ANGLE)); cap = 1 / math.tan(math.radians(WALL_MIN_ANGLE))
    out = []
    for (t0, t1), e in zip(tm.face_adjacency, tm.face_adjacency_edges):
        for t, o in ((t0, t1), (t1, t0)):
            if not members[t] or members[o]: continue
            third = [v for v in tm.faces[t] if v not in e]
            a2, b2 = V2[e[0]], V2[e[1]]; tv = b2 - a2; L = float(np.hypot(*tv))
            if not third or L < 1e-9: continue
            tv = tv / L; perp = np.array([-tv[1], tv[0]])
            if perp @ (V2[third[0]] - a2) > 0: perp = -perp          # outward, away from the face
            nw = tm.face_normals[o]; cosf = float(nw @ NRM); m = np.array([nw @ RIGHT, nw @ UP]); mm = float(m @ m)
            s = np.zeros(2)
            if mm > smin*smin:
                s = -cosf * m / mm                                     # continue the wall plane upward
                if np.hypot(*s) > cap: s *= cap / np.hypot(*s)
            out.append(dict(a=a2, b=b2, t=tv, s=s, perp=perp, ang=math.degrees(math.acos(max(-1, min(1, cosf))))))
    return out

def auto_footprint(F, edges, i, T):
    """The sheet's outline for layer i: the face outline with every edge moved by its own wall angle."""
    gq, cq, vert = [], [], {}
    for k, e in enumerate(edges):
        if not e['s'].any(): continue
        grow = e['s'] @ e['perp'] > 0
        h = (i+1)*T if grow else i*T                 # growing edges reach the wall at the layer's top
        if h <= 0: continue
        d = e['s'] * h + (e['perp'] * REACH if grow else 0); e['_d'] = d; e['_grow'] = grow   # grow past the wall; the cut trims it
        (gq if grow else cq).append(Polygon([e['a'], e['b'], e['b']+d, e['a']+d]).buffer(0))
        for end in (e['a'], e['b']): vert.setdefault((round(end[0], 4), round(end[1], 4)), []).append(k)
    for key, ks in vert.items():                       # fill the corner between neighbouring edges
        v = np.array(key)
        for x in range(len(ks)):
            for y in range(x+1, len(ks)):
                e1, e2 = edges[ks[x]], edges[ks[y]]
                if e1['_grow'] != e2['_grow']: continue
                d1, d2 = e1['_d'], e2['_d']; den = e1['t'][0]*e2['t'][1] - e1['t'][1]*e2['t'][0]
                pts = [v, v+d1]
                if abs(den) > 1e-6:
                    r = (v + d2 - (v + d1)); aa = (r[0]*e2['t'][1] - r[1]*e2['t'][0]) / den
                    M = v + d1 + aa*e1['t']
                    if np.hypot(*(M - v)) <= 4*max(np.hypot(*d1), np.hypot(*d2)) + 1e-9: pts.append(M)
                pts.append(v+d2)
                w = Polygon(pts).buffer(0)
                if not w.is_empty: (gq if e1['_grow'] else cq).append(w)
    G = F.union(unary_union(gq)) if gq else F
    if cq: G = G.difference(unary_union(cq))
    return G.buffer(0.005, join_style=2).buffer(-0.005, join_style=2)

FACE = None
def face_from_point(tm, regs, P):
    P0 = np.array([P], float)
    dist = np.linalg.norm(trimesh.triangles.closest_point(tm.triangles, np.repeat(P0, len(tm.triangles), 0)) - P0, axis=1)
    tri = int(np.argmin(dist))
    return [k for k, r in enumerate(regs) if tri in set(r['idx'].tolist())][0]

def setup_face(tm, regs, flat, pick, pieces):
    """The picked face (and, with pieces=plane, every flat piece on its plane): its exact plane, frame and outline."""
    which = [pick]
    if pieces == 'plane':
        r0 = regs[pick]
        which = [k for k in flat if regs[k]['n'] @ r0['n'] >= NORMAL_TOL and abs(regs[k]['d']-r0['d']) <= PLANE_TOL]
    nrm = regs[pick]['n']
    fv = np.unique(tm.faces[np.concatenate([regs[k]['idx'] for k in which])].ravel())
    pts = tm.vertices[fv]; c = pts.mean(0)                              # best-fit plane through the face's own vertices
    n = np.linalg.svd(pts - c, full_matrices=False)[2][-1]
    if n @ nrm < 0: n = -n
    nrm = n / np.linalg.norm(n); pos = float(nrm @ c); right, up = frame(nrm)
    return which, nrm, pos, right, up, fv, region_polygon(tm, regs, which)

def edge_margin(tm, regs, which, nrm, right, up):
    edges = boundary_shifts(tm, regs, which, nrm, right, up)
    nl = len(re.findall(r'<path\b[^>]*?\sd="', txt)) - a.skip_first
    return edges, min(6.0, max([float(np.hypot(*e['s'])) for e in edges] + [0]) * nl * a.layer_thickness + REACH)

_HULL = {}
def fit_place(face, margin_cover, fit, rotate, shift, margin, zoom=1.0):
    """Size and place the SVG on a face. Returns the scale S (mm per SVG unit), the offset (OX, OY) of the SVG's
    corner and the centre (cx, cy) it is rotated about, in face coordinates, plus a note and the border region."""
    fb = face.bounds; shift = np.array(shift, float)
    if fit == 'inside':
        # as large as possible with the drawing's outline (convex hull) inside the face's outer edge, less the margin and, when
        # engraving, the extra width the leaning walls add at the surface. Holes in the face are not avoided.
        from shapely.ops import polylabel
        outer = unary_union([Polygon(p.exterior) for p in ([face] if face.geom_type == 'Polygon' else face.geoms)])
        extra = a.groove_depth * math.tan(math.radians(a.groove_angle / 2)) if a.engrave else 0.0
        R = outer.buffer(-(margin + extra), join_style=2)
        if R.is_empty: raise SystemExit(f'a {margin:g} mm margin leaves no room on this face')
        if 'h' not in _HULL:
            if ART is not None:
                ca, cl = art_split(ART, a.engrave_as if a.engrave else 'fill')
                cont = unary_union([ca] + [L['geom'].buffer(L['width'] / 2) if L['width'] else L['geom'] for L in cl])
            else: cont = box(0, 0, VW, VH)
            _HULL['h'] = cont.intersection(box(0, 0, VW, VH)).convex_hull.buffer(1e-9)
        hull = _HULL['h']; hb = hull.bounds; fc = ((hb[0] + hb[2]) / 2, (hb[1] + hb[3]) / 2)
        H = np.array(hull.exterior.coords) - fc; H[:, 1] *= -1                  # SVG y runs down, the face's up
        if rotate: ct, st = math.cos(math.radians(rotate)), math.sin(math.radians(rotate)); H = H @ np.array([[ct, st], [-st, ct]])
        rb = R.bounds; hi0 = max(rb[2] - rb[0], rb[3] - rb[1]) / max(np.ptp(H, axis=0).min(), 1e-9)
        Rp = R if R.geom_type == 'Polygon' else max(R.geoms, key=lambda q: q.area)
        HP = Polygon(H)
        tol = 0.002 * np.ptp(H, axis=0).max()                                   # a few corners of the hull, slightly enlarged, stand in for it
        HV = np.array(HP.simplify(tol).buffer(tol, join_style=2).exterior.coords)[:-1]
        def spot(sc):
            """Where the drawing's centre can go at scale sc, or None if nowhere: R shrunk by the drawing's shape."""
            if any(shift):                                                  # a shift pins the centre; only the size is searched
                t = np.array([(rb[0] + rb[2]) / 2, (rb[1] + rb[3]) / 2]) + shift
            else:
                E = Rp
                for v in HV * sc:
                    E = E.intersection(affinity.translate(Rp, -v[0], -v[1]))
                    if E.is_empty: return None
                E = E if E.geom_type == 'Polygon' else max([q for q in getattr(E, 'geoms', []) if q.geom_type == 'Polygon'] or [Polygon()], key=lambda q: q.area)
                if E.is_empty: return None
                t = np.array(E.centroid.coords[0]) if E.area > 1e-9 else np.array(E.representative_point().coords[0])   # the middle of the room left
                if not R.contains(Polygon(H * sc + t)) and E.area > 1e-9: t = np.array(polylabel(E, max(1e-3, 0.01 * math.sqrt(E.area))).coords[0])
            return t if R.contains(Polygon(H * sc + t)) else None
        lo, hi, best_t = 0.0, hi0, None
        for _ in range(30):
            mid = (lo + hi) / 2; t = spot(mid)
            if t is not None: lo, best_t = mid, t
            else: hi = mid
        sc = lo * 0.999; t = spot(sc)                               # a hair under the limit, so the room left is an area and its middle is defined
        best = (sc, t) if t is not None else (lo, best_t)
        if best[1] is not None:                                     # the search used a slightly enlarged outline: grow to the exact limit
            lo2, hi2 = best[0], best[0] * 1.05
            for _ in range(25):
                mid = (lo2 + hi2) / 2
                if R.contains(Polygon(H * mid + best[1])): lo2 = mid
                else: hi2 = mid
            best = (lo2, best[1])
        if best[1] is None: raise SystemExit('the drawing does not fit inside this face at any size (try a smaller margin or shift)')
        Sf, (cx, cy) = best; Sf *= zoom; w, h = np.ptp(H, axis=0) * Sf
        return dict(S=Sf, OX=cx - fc[0]*Sf, OY=cy - (VH - fc[1])*Sf, cx=cx, cy=cy, R=R,
                    msg=f'fit inside: drawing scaled to {w:.1f} x {h:.1f} mm, ' + (f'every cut at least {margin:g} mm from the face\'s outer edge' if zoom <= 1
                        else f'zoomed to {zoom:.0%} of the size that keeps {margin:g} mm clear, so cuts can reach closer to the edge'))
    th = math.radians(rotate); c_, s_ = abs(math.cos(th)), abs(math.sin(th))
    fw, fh = fb[2]-fb[0] + 2*margin_cover, fb[3]-fb[1] + 2*margin_cover
    if fit == 'cover': Sf = max((fw*c_+fh*s_)/VW, (fw*s_+fh*c_)/VH)
    else: Sf = min(fw/(VW*c_+VH*s_), fh/(VW*s_+VH*c_))
    Sf *= zoom
    cx, cy = (fb[0]+fb[2])/2 + shift[0], (fb[1]+fb[3])/2 + shift[1]
    return dict(S=Sf, OX=cx - VW*Sf/2, OY=cy - VH*Sf/2, cx=cx, cy=cy, R=None,
                msg=f'{fit}: canvas scaled to {VW*Sf:.1f} x {VH*Sf:.1f} mm' + (f' (zoom {zoom:.0%})' if zoom != 1 else ''))

def place_with(g, fp, rotate):
    g = affinity.scale(affinity.translate(g, 0, -VH), fp['S'], -fp['S'], origin=(0, 0))
    g = affinity.translate(g, fp['OX'], fp['OY'])
    return affinity.rotate(g, rotate, origin=(fp['cx'], fp['cy'])) if rotate else g

_PREV = {}
def preview_content():
    """What the picker draws on the face: every edge that will be cut (or raised), lightly simplified, in SVG units."""
    if 'g' in _PREV: return _PREV['g']
    tol = max(VW, VH) / 1500
    if ART is not None:
        ar, al = art_split(ART, a.engrave_as if a.engrave else 'fill')
        g = unary_union([x.simplify(tol) for x in [ar.boundary] + [L['geom'] for L in al] if not x.is_empty])
    else:
        polys = []
        for m in re.finditer(r'<path\b[^>]*?\sd="([^"]*)"', txt):
            g = Polygon()
            for sub in m.group(1).split('M')[1:]:
                pts = [(float(x)+TX, float(y)+TY) for x, y in re.findall(r'(-?[\d.]+),(-?[\d.]+)', sub)]
                if len(pts) >= 3: g = g.symmetric_difference(Polygon(pts).buffer(0))
            polys.append(g.simplify(tol).intersection(box(0, 0, VW, VH)))
        polys = polys[a.skip_first:]
        if a.layers: polys = [polys[i] for i in sorted({int(round(x)) for x in np.linspace(0, len(polys) - 1, a.layers)})]
        if a.engrave and a.engrave_as == 'fill': g = unary_union(polys).boundary
        else: g = unary_union([q.boundary for q in polys]).difference(box(0, 0, VW, VH).boundary.buffer(tol))
    _PREV['g'] = g
    return g

def preview_for(tm, regs, flat, req):
    """The picker's live preview: the face the user clicked, the SVG placed on it exactly as the script will place it."""
    pick = face_from_point(tm, regs, req['point'])
    if not regs[pick]['flat']: return dict(ok=False, msg='That surface is curved; pick a flat face.')
    which, nrm, pos, right, up, fv, face = setup_face(tm, regs, flat, pick, req.get('pieces', 'connected'))
    mc = edge_margin(tm, regs, which, nrm, right, up)[1] if AUTO_EDGE else 0.0
    rot = float(req.get('rotate', 0))
    try: fp = fit_place(face, mc, req.get('fit', a.fit), rot, req.get('shift', [0, 0]), float(req.get('margin', a.margin)), float(req.get('zoom', 1.0)))
    except SystemExit as e: return dict(ok=False, msg=str(e))
    g = place_with(preview_content(), fp, rot).intersection(face.buffer(0.01))
    def segs(geom):
        out = []
        for ln in (geom.geoms if hasattr(geom, 'geoms') else [geom]):
            if ln.geom_type in ('LineString', 'LinearRing'):
                c = np.round(np.array(ln.coords), 3)
                if len(c) > 1: out.append(np.column_stack([c[:-1], c[1:]]).ravel())
            elif hasattr(ln, 'geoms') or ln.geom_type == 'Polygon': out += [segs(ln.boundary if ln.geom_type == 'Polygon' else ln)]
        return np.concatenate(out) if out else np.zeros(0)
    border = segs(fp['R'].boundary) if fp['R'] is not None else np.zeros(0)
    return dict(ok=True, right=right.tolist(), up=up.tolist(), n=nrm.tolist(), pos=pos, segs=segs(g).tolist(), border=border.tolist(), msg=fp['msg'])

if a.fit_stl:
    if a.pick:
        sel = pick_face_in_browser(a.fit_stl, a.rotate, a.fit, a.pieces)
        a.face_at = sel['point']; a.rotate = sel['rotate']; a.fit = sel['fit']; a.pieces = sel['pieces']
        a.margin = float(sel.get('margin', a.margin)); a.shift = [float(v) for v in sel.get('shift', a.shift)]; a.zoom = float(sel.get('zoom', a.zoom))
        print(f'picked point {a.face_at[0]:.2f} {a.face_at[1]:.2f} {a.face_at[2]:.2f}  '
              f'(re-run without --pick using: --face-at {a.face_at[0]:.2f} {a.face_at[1]:.2f} {a.face_at[2]:.2f}'
              + (f' --rotate {a.rotate:g}' if a.rotate else '') + f' --fit {a.fit}' + (f' --margin {a.margin:g}' if a.fit == 'inside' else '')
              + (f' --shift {a.shift[0]:g} {a.shift[1]:g}' if any(a.shift) else '') + (f' --zoom {a.zoom:g}' if a.zoom != 1 else '') + (' --pieces plane' if a.pieces == 'plane' else '') + ')')
    tm = trimesh.load(a.fit_stl)
    regs = find_regions(tm)
    flat = [k for k, r in enumerate(regs) if r['flat']]
    if a.face_at:
        pick = face_from_point(tm, regs, a.face_at)
        if not regs[pick]['flat']:
            raise SystemExit('the face at that point is curved, not flat. Pick a flat face.')
    elif a.face.upper() != 'AUTO':
        w = np.zeros(3); w['XYZ'.index(a.face[1].upper())] = 1 if a.face[0] == '+' else -1
        cand = [k for k in flat if regs[k]['n'] @ w > 0.999]
        if not cand: raise SystemExit(f'no flat face pointing {a.face}')
        pick = max(cand, key=lambda k: regs[k]['area'])
    else:                                                     # AUTO: the largest flat face
        if not flat: raise SystemExit('no flat face found')
        pick = max(flat, key=lambda k: regs[k]['area'])
    which, NRM, POS, RIGHT, UP, FACE_VERTS, FACE = setup_face(tm, regs, flat, pick, a.pieces)
    fb = FACE.bounds
    nholes = sum(len(p.interiors) for p in ([FACE] if FACE.geom_type == 'Polygon' else FACE.geoms))
    print(f'face: normal ({NRM[0]:+.3f},{NRM[1]:+.3f},{NRM[2]:+.3f}), {FACE.area:.0f} mm2, '
          f'{len(which)} piece(s), {nholes} hole(s), size {fb[2]-fb[0]:.1f} x {fb[3]-fb[1]:.1f} mm')
    if AUTO_EDGE:
        EDGES, MARGIN = edge_margin(tm, regs, which, NRM, RIGHT, UP)
        act = [e for e in EDGES if e['s'].any()]
        print(f'auto edges: {len(act)} of {len(EDGES)} boundary edges have a sloped wall'
              + (f' (wall angles {min(e["ang"] for e in act):.0f} to {max(e["ang"] for e in act):.0f} deg from the face)' if act else ''))
    FP = fit_place(FACE, MARGIN, a.fit, a.rotate, a.shift, a.margin, a.zoom)
    print(FP['msg'])
    a.width = VW * FP['S']
S = a.width / VW
T = a.layer_thickness

def rdp(pts, eps):
    if len(pts) < 4: return pts
    keep = [False]*len(pts); keep[0] = keep[-1] = True
    st = [(0, len(pts)-1)]
    while st:
        i, j = st.pop()
        (ax, ay), (bx, by) = pts[i], pts[j]
        dx, dy = bx-ax, by-ay; L = math.hypot(dx, dy)
        md, mi = -1, -1
        for k in range(i+1, j):
            px, py = pts[k]
            d = abs(dy*(px-ax)-dx*(py-ay))/L if L else math.hypot(px-ax, py-ay)
            if d > md: md, mi = d, k
        if md > eps: keep[mi] = True; st += [(i, mi), (mi, j)]
    return [p for p, k in zip(pts, keep) if k]

clip = box(0, 0, VW, VH)
layers = []
for _k, m in enumerate(re.finditer(r'<path\b[^>]*?\sd="([^"]*)"', txt) if ART is None else []):
    say(f'reading SVG path {_k + 1}')
    g = None
    for sub in m.group(1).split('M')[1:]:
        pts = [(float(x)+TX, float(y)+TY) for x, y in re.findall(r'(-?[\d.]+),(-?[\d.]+)', sub)]
        if len(pts) > 1 and pts[0] == pts[-1]: pts = pts[:-1]
        pts = rdp(pts+[pts[0]], a.simplify)[:-1]
        if len(pts) < 3: continue
        r = Polygon(pts).buffer(0)
        g = r if g is None else g.symmetric_difference(r)   # even-odd: lakes/holes
    if g is not None: layers.append(g.intersection(clip))
if ART is not None:                                            # a drawing: one layer, everything it paints
    _ar, _al = art_split(ART, 'fill')
    _e = 0.02 / S                                              # close gaps under 0.04 mm, where a traced outline touches itself
    layers = [_ar.buffer(_e, join_style=2).buffer(-_e, join_style=2).intersection(clip)]
layers = layers[a.skip_first:]
ORIG = [k + 1 + a.skip_first for k in range(len(layers))]     # each layer's number in the SVG, however many are skipped or left out
if a.layers:
    _n = len(layers)
    if not 1 <= a.layers <= _n: raise SystemExit(f'--layers must be between 1 and {_n} (the layers left after --skip-first)')
    _pick = sorted({int(round(x)) for x in np.linspace(0, _n - 1, a.layers)})
    print(f'using layer{"s" if len(_pick) > 1 else ""} {', '.join(str(i + 1 + a.skip_first) for i in _pick)} of the original {_n + a.skip_first}' + ('' if a.engrave else f', each {T:.4g} mm thick ({len(_pick) * T:.3f} mm total)'))
    layers = [layers[i] for i in _pick]; ORIG = [ORIG[i] for i in _pick]
if ART is None: say(f'{len(layers)} layers in use; making each one sit inside the one below')
for i in range(1, len(layers)):                              # each layer inside the one below
    layers[i] = layers[i].intersection(layers[i-1]).buffer(0)
layers = [affinity.scale(affinity.translate(g, 0, -VH), S, -S, origin=(0, 0)) for g in layers]

OUTER = Polygon(affinity.scale(box(0, 0, VW, VH), S, S, origin=(0, 0)).exterior)
HOLES = None
if FACE is not None:
    fb = FACE.bounds
    cx, cy, OX, OY = FP['cx'], FP['cy'], FP['OX'], FP['OY']
    layers = [affinity.translate(g, OX, OY) for g in layers]
    if a.rotate: layers = [affinity.rotate(g, a.rotate, origin=(cx, cy)) for g in layers]
    fparts = [FACE] if FACE.geom_type == 'Polygon' else list(FACE.geoms)
    OUTER = unary_union([Polygon(p.exterior) for p in fparts])
    hs = [Polygon(h) for p in fparts for h in p.interiors]
    if hs: HOLES = unary_union(hs)
def _place(g):
    """SVG units -> mm on the face, exactly as the layers were placed."""
    g = affinity.scale(affinity.translate(g, 0, -VH), S, -S, origin=(0, 0))
    if FACE is not None:
        g = affinity.translate(g, OX, OY)
        if a.rotate: g = affinity.rotate(g, a.rotate, origin=(cx, cy))
    return g
def _is_major(i):
    # the first major is the first layer in use whose original number is >= --major-start; then every Nth layer in use after it
    st = next((k for k, n in enumerate(ORIG) if n >= a.major_start), None)
    return st is not None and i >= st and (i - st) % a.major_every == 0
CUT = None
if a.engrave:
    a.attach = not a.cutter_only                              # the result is the model itself, grooved (or just the cutter)
    _tan = math.tan(math.radians(a.groove_angle / 2))
    if FACE is not None:
        _map = affinity.translate(box(0, 0, VW*S, VH*S), OX, OY)
        if a.rotate: _map = affinity.rotate(_map, a.rotate, origin=(cx, cy))
        _REG = FACE
    else:
        _map = box(0, 0, VW*S, VH*S); _REG = _map                # no model: the cutter covers the whole map
    _frame = _map.boundary.buffer(0.02)                       # the edge of the map is not a contour
    _lines = {'minor': [], 'major': []}
    _prev = None
    for i, g in enumerate(layers if (ART is None and a.engrave_as != 'fill') else []):
        say(f'layer {ORIG[i]}: tracing its contour')
        _pl = [q for q in (g.geoms if hasattr(g, 'geoms') else [g]) if q.geom_type in ('Polygon', 'MultiPolygon')]   # an intersection can leave stray points or lines beside the polygons
        g = unary_union(_pl) if _pl else Polygon()
        if a.min_feature > 0:
            r = a.min_feature / 2
            g = g.buffer(-r, join_style=1, quad_segs=2).buffer(2*r, join_style=1, quad_segs=2).buffer(-r, join_style=1, quad_segs=2)
            g = g.simplify(0.02, preserve_topology=True).buffer(0)
            if _prev is not None: g = g.intersection(_prev).buffer(0)
            _prev = g
        if g.is_empty: continue
        _bd = g.boundary
        if _bd is None or _bd.is_empty: continue
        ln = _bd.difference(_frame)
        if not ln.is_empty:
            _lines['major' if (a.major_every and _is_major(i)) else 'minor'].append(ln)
    # what to cut: _jobs are lines (a V, or a flat-bottomed groove when they have a width), _pockets are areas
    _jobs, _pockets = [], []
    _w_minor = a.line_width or 0.0                            # flat bottom of a normal contour groove
    _surf_minor = _w_minor + 2 * a.groove_depth * _tan          # its width at the surface
    _mw = str(a.major_width).strip()
    try: _surf_major = _surf_minor * float(_mw[:-1]) / 100 if _mw.endswith('%') else float(_mw)
    except ValueError: raise SystemExit(f'--major-width {_mw}: give mm (e.g. 1.5) or a percentage (e.g. 200%)')
    _w_major = _surf_major - 2 * a.groove_depth * _tan         # same depth and walls, so the extra width is a flat bottom
    if a.major_every and _w_major < -1e-9:
        raise SystemExit(f'--major-width {_mw} is {_surf_major:.2f} mm, narrower than a sharp V at this depth '
                         f'({2 * a.groove_depth * _tan:.2f} mm at the surface); it must be at least that')
    for kind, width in (('minor', _w_minor), ('major', max(_w_major, 0.0))):
        if _lines[kind]:
            _jobs.append(dict(geom=unary_union(_lines[kind]), depth=a.groove_depth, width=width, cap='round', join='round', miter=4,
                              label=f'{kind} grooves', smooth=True))
    if a.major_every and _lines['major']:
        print(f'major grooves: {_surf_major:.2f} mm wide at the surface ({_w_major:.2f} mm flat bottom), normal grooves {_surf_minor:.2f} mm')
    if ART is None and a.engrave_as == 'fill':                # a contour map forced to fill: pocket everything the layers in use cover
        _pl = [q for L in layers for q in (L.geoms if hasattr(L, 'geoms') else [L]) if q.geom_type in ('Polygon', 'MultiPolygon')]
        if _pl: _pockets.append(dict(geom=unary_union(_pl), depth=a.groove_depth, label='pockets'))
    if ART is not None:
        _ar, _al = art_split(ART, a.engrave_as)
        _cb = box(0, 0, VW, VH)
        if not _ar.is_empty: _pockets.append(dict(geom=_place(_ar.intersection(_cb)), depth=a.groove_depth, label='pockets'))
        _grp = {}
        for L in _al:                                         # lines with the same width and ends are cut together
            w = a.line_width if a.line_width is not None else (L['width'] or 0.0) * S
            _grp.setdefault((round(w, 4), L['cap'], L['join'], L['miter']) if w > 0 else (0.0, 'round', 'round', 4), []).append(_place(L['geom'].intersection(_cb)))
        for (w, cap, join, miter), gs in _grp.items():
            _jobs.append(dict(geom=unary_union(gs), depth=a.groove_depth, width=w, cap=cap, join=join, miter=miter,
                              label='line grooves', smooth=a.path_smoothing > 0))
    if a.window and FACE is not None:                         # debugging aid: only cut a square of half-size R around a world point
        from shapely.geometry import box as _bx
        _wx, _wy = np.array(a.window[:3]) @ RIGHT, np.array(a.window[:3]) @ UP
        _win = _bx(_wx - a.window[3], _wy - a.window[3], _wx + a.window[3], _wy + a.window[3]).buffer(2)
        for _j in _jobs + _pockets: _j['geom'] = _j['geom'].intersection(_win)
    _REG_IN = _REG.buffer(-0.05, join_style=2)                # stop 50 micron short of the face's edges and holes...
    if FACE is not None:
        # ...except where the wall next to the edge falls away (a chamfer, or a vertical wall): there the groove must run straight on past
        # the edge, far enough to leave through the wall, or a thin lip is left. Edges whose wall rises (a recessed face) are not extended.
        _over = 3 * a.groove_depth
        if EDGES: _ex = [e for e in EDGES if not (e['s'] @ e['perp'] > 0)]
        else:
            _ex = []
            for _fp in ([FACE] if FACE.geom_type == 'Polygon' else list(FACE.geoms)):
                for _rg in [_fp.exterior, *_fp.interiors]:
                    _cc = np.array(_rg.coords); _sg = 1.0 if _rg is _fp.exterior else -1.0
                    for _k in range(len(_cc) - 1):
                        _t = _cc[_k + 1] - _cc[_k]; _L = np.hypot(*_t)
                        if _L > 1e-9: _t = _t / _L; _ex.append(dict(a=_cc[_k], b=_cc[_k + 1], perp=_sg * np.array([_t[1], -_t[0]])))
        _quads = [Polygon([e['a'] - e['perp'] * 0.1, e['b'] - e['perp'] * 0.1, e['b'] + e['perp'] * _over, e['a'] + e['perp'] * _over]).buffer(0) for e in _ex]   # start inside the face, overlapping the inset region, so no strip is left between them
        _quads = [q for q in _quads if not q.is_empty]
        if _quads: _REG_IN = unary_union([_REG_IN, *_quads])
        say(f'grooves run {_over:g} mm past {len(_quads)} of the face\'s edges so they cut through the walls')
    UP_EXT = 0.2                                              # the V is continued this far above the face so nothing is coincident with it
    # one segment of the groove = a triangular prism (V profile) along the segment; one vertex = a cone (the V turned around the corner)
    _tmpl = np.array([[0, 1, 2], [3, 5, 4], [0, 3, 4], [0, 4, 1], [0, 2, 5], [0, 5, 3], [1, 4, 5], [1, 5, 2]])
    def _vprism(p0, p1, depth, w_top):
        d = p1 - p0; L = np.hypot(*d)
        if L < 1e-6: return None
        n = np.array([-d[1], d[0]]) / L * w_top
        V = np.array([[*(p0 + n), UP_EXT], [*(p0 - n), UP_EXT], [*p0, -depth], [*(p1 + n), UP_EXT], [*(p1 - n), UP_EXT], [*p1, -depth]])
        F = _tmpl
        t = V[F]; vol = np.einsum('ij,ij->i', t[:, 0], np.cross(t[:, 1], t[:, 2])).sum() / 6
        if vol < 0: F = F[:, ::-1]
        return mf.Manifold(mf.Mesh64(vert_properties=V, tri_verts=np.ascontiguousarray(F, dtype=np.uint32)))
    def _wedge(q, dA, dB, depth, w_top):
        """Fills the gap on the outside of a bend between two prisms that end square: a tetrahedron from the corner point
        down to the V's bottom, spanning the two outer edges of the groove."""
        sgn = 1.0 if (dA[0] * dB[1] - dA[1] * dB[0]) < 0 else -1.0      # a left turn leaves the gap on the right, and vice versa
        oA = sgn * np.array([-dA[1], dA[0]]) * w_top; oB = sgn * np.array([-dB[1], dB[0]]) * w_top
        V = np.array([[*q, UP_EXT], [*(q + oA), UP_EXT], [*(q + oB), UP_EXT], [*q, -depth]])
        F = np.array([[0, 1, 2], [0, 3, 1], [1, 3, 2], [2, 3, 0]])
        t = V[F]; vol = np.einsum('ij,ij->i', t[:, 0], np.cross(t[:, 1], t[:, 2])).sum() / 6
        if vol < 0: F = F[:, ::-1]
        return mf.Manifold(mf.Mesh64(vert_properties=V, tri_verts=np.ascontiguousarray(F, dtype=np.uint32)))
    def _cone(depth, n=24):
        """The V turned all the way round: for sharp corners and the ends of open lines. The polygon is drawn around
        the true circle, so it covers it."""
        r = (depth + UP_EXT) * _tan / math.cos(math.pi / n); ang = np.linspace(0, 2*np.pi, n + 1)[:-1]
        return mf.Manifold.extrude(mf.CrossSection([np.column_stack([np.cos(ang), np.sin(ang)]) * r]), depth + UP_EXT, scale_top=(0.0, 0.0)) \
                 .rotate((180, 0, 0)).translate((0, 0, UP_EXT))   # apex down, wide at the top
    def _vpath(c, depth, cone, out):
        """V pieces along one polyline: a prism per segment, a wedge (or, past 30 degrees, a cone) at each bend, cones at open ends."""
        w_top = (depth + UP_EXT) * _tan
        for k in range(len(c) - 1):
            pr = _vprism(c[k], c[k + 1], depth, w_top)
            if pr is not None: out.append(pr)
        dv = np.diff(c, axis=0); nv = np.hypot(dv[:, 0], dv[:, 1]); dv = dv[nv > 1e-9] / nv[nv > 1e-9][:, None]
        if len(dv) == 0: return
        closed = len(c) > 3 and np.allclose(c[0], c[-1])
        q_at = c[1:][nv > 1e-9]
        joints = [(q_at[k], dv[k], dv[k + 1]) for k in range(len(dv) - 1)]
        if closed: joints.append((c[0], dv[-1], dv[0]))          # the seam of a closed loop is a corner like any other
        for q, dA, dB in joints:
            cs = dA @ dB
            if cs > math.cos(math.radians(2)): continue        # under 2 degrees the gap between the two prisms is invisible
            out.append(cone.translate((q[0], q[1], 0)) if cs < math.cos(math.radians(30)) else _wedge(q, dA, dB, depth, w_top))
        if not closed:                                            # an open path ends in a round cap
            out += [cone.translate((c[0][0], c[0][1], 0)), cone.translate((c[-1][0], c[-1][1], 0))]
    def _lstrings(g):
        if g.is_empty: return []
        if g.geom_type in ('LineString', 'LinearRing'): return [LineString(g.coords)]
        if g.geom_type in ('Polygon',): return [LineString(r.coords) for r in [g.exterior, *g.interiors]]
        return [x for q in getattr(g, 'geoms', []) for x in _lstrings(q)]
    def _smooth(g):                                              # low-pass the dense path, then keep only as many points as the curve needs
        from scipy.ndimage import gaussian_filter1d
        c = np.array(g.coords); seg = np.hypot(*np.diff(c, axis=0).T); L = seg.sum()
        if L < 1.0: return g
        closed = np.allclose(c[0], c[-1]); d = np.concatenate([[0], np.cumsum(seg)])
        n = max(int(L / 0.1), 8); t = np.linspace(0, L, n, endpoint=not closed)   # even 0.1 mm spacing
        xy = np.column_stack([np.interp(t, d, c[:, 0]), np.interp(t, d, c[:, 1])])
        xy = gaussian_filter1d(xy, a.path_smoothing / 0.1, axis=0, mode='wrap' if closed else 'nearest')
        if closed: xy = np.vstack([xy, xy[:1]])
        return LineString(xy).simplify(a.path_tolerance)
    _pieces = []
    for j in _jobs:
        ls = [x for x in _lstrings(j['geom']) if x.length > 0]
        say(f"{j['label']}: preparing {len(ls)} path(s)")
        ls = [_smooth(x) if (j['smooth'] and a.path_smoothing > 0) else x.simplify(a.path_tolerance) for x in ls]
        ls = [x for x in ls if not x.is_empty and x.length > 0]
        if j['width'] > 0:                                        # a flat bottom this wide = a pocket in the shape of the widened line
            band = unary_union([x.buffer(j['width'] / 2, cap_style=_CAP.get(j['cap'], 'round'), join_style=_JOIN.get(j['join'], 'mitre'),
                                         mitre_limit=j['miter']) for x in ls])
            _pockets.append(dict(geom=band, depth=j['depth'], label=f"{j['label']} ({j['width']:.2f} mm flat bottom)"))
            continue
        say(f"{j['label']}: building the V-shaped pieces")
        n0 = len(_pieces); cone = _cone(j['depth'])
        for x in ls: _vpath(np.array(x.coords), j['depth'], cone, _pieces)
        say(f"{j['label']}: {len(ls)} path(s), V {j['depth']:g} mm deep, {2*j['depth']*_tan:.2f} mm wide at the surface, {len(_pieces) - n0} pieces")
    for pk in _pockets:
        # floor = the shape, at the full depth; walls lean out at half the groove angle. That is the shape's own prism
        # plus a V along every edge of its outline, whose inner half the prism already covers.
        g = pk['geom'].simplify(a.path_tolerance, preserve_topology=True).buffer(0)
        polys = [q for q in ([g] if g.geom_type == 'Polygon' else getattr(g, 'geoms', [])) if q.geom_type == 'Polygon' and q.area > 1e-6]
        if not polys: continue
        say(f"{pk['label']}: building {len(polys)} pocket(s)")
        depth = pk['depth']; n0 = len(_pieces); cone = _cone(depth); rings = []
        for q in polys:
            q = orient(q, 1.0); rings.append(np.array(q.exterior.coords)[:-1]); rings += [np.array(r.coords)[:-1] for r in q.interiors]
        _pieces.append(mf.Manifold.extrude(mf.CrossSection(rings), depth + UP_EXT).translate((0, 0, -depth)))
        for q in polys:
            for r in [q.exterior, *q.interiors]: _vpath(np.array(r.coords), depth, cone, _pieces)
        say(f"{pk['label']}: {len(polys)} shape(s), {depth:g} mm deep with a flat floor; the walls lean out {a.groove_angle / 2:g} deg, "
            f"so the opening is {depth*_tan:.2f} mm bigger all round; {len(_pieces) - n0} pieces")
    if a.major_every:
        _mj = [n for k, n in enumerate(ORIG) if _is_major(k)]
        print('major (wider) grooves on original layer' + ('s ' if len(_mj) != 1 else ' ') + (', '.join(map(str, _mj)) if _mj else '- none of the layers in use') )
    if not _pieces: raise SystemExit('nothing to cut falls on this face')
    print(f'cutting tool: {len(_pieces)} pieces')
    CUT = mf.Manifold.batch_boolean(_pieces, mf.OpType.Add)
    say('building the cutter: merging the pieces (the library only does the work when the result is first needed)')
    _nt = CUT.num_tri(); say(f'cutter body built: {_nt} triangles')
    say('keeping the cutter inside the face outline')
    _dmax = a.groove_depth
    _rr = []
    for pp in ([_REG_IN] if _REG_IN.geom_type == 'Polygon' else [q for q in getattr(_REG_IN, 'geoms', []) if q.geom_type == 'Polygon']):
        if pp.is_empty: continue
        pp = orient(pp, 1.0); _rr.append(np.array(pp.exterior.coords)[:-1]); _rr += [np.array(q.coords)[:-1] for q in pp.interiors]
    CUT = CUT ^ mf.Manifold.extrude(mf.CrossSection(_rr), _dmax + 2).translate((0, 0, -_dmax - 1))   # keep it inside the face outline
    _nt = CUT.num_tri(); say(f'cutter clipped to the face: {_nt} triangles')
    layers = []                                               # nothing is added on top
n_l = len(layers)
step = a.chamfer / max(n_l - 1, 1)
out = []
prev = None
for i, g in enumerate(layers):
    say(f'layer {ORIG[i]}: shaping its footprint')
    if a.min_feature > 0:
        r = a.min_feature / 2
        g = g.buffer(-r, join_style=1, quad_segs=2).buffer(2*r, join_style=1, quad_segs=2).buffer(-r, join_style=1, quad_segs=2)   # open, then close
        g = g.simplify(0.02, preserve_topology=True).buffer(0)      # drop the extra points the rounding adds
        if prev is not None: g = g.intersection(prev).buffer(0)       # stay nested inside the layer below
        prev = g
    if EDGES:                                                    # automatic: every edge follows its own wall
        g = g.intersection(auto_footprint(FACE, EDGES, i, T))
    else:
        foot = OUTER.buffer(-i*step) if step > 0 else OUTER      # one fixed ramp on every edge
        g = g.intersection(foot)
        if HOLES is not None:                                   # holes get the same ramp, widening upward
            hole = HOLES if (step == 0 or a.no_hole_chamfer) else HOLES.buffer(i*step, join_style=2)
            g = g.difference(hole)
    out.append(g.buffer(-0.003, join_style=2).buffer(0))   # 3 micron shrink: separates corner-touching pieces
layers = out
if a.chamfer > 0: print(f'chamfer: {a.chamfer} mm wide, {step:.3f} mm per layer')
parts = lambda g: [g] if g.geom_type == 'Polygon' else [p for p in g.geoms if p.geom_type == 'Polygon']
def prism(g, z0):
    rings = []
    for p in parts(g):
        if p.is_empty or p.area < 1e-9: continue
        p = orient(p, 1.0)
        rings.append(np.array(p.exterior.coords)[:-1])
        rings += [np.array(r.coords)[:-1] for r in p.interiors]
    if not rings: return None
    return mf.Manifold.extrude(mf.CrossSection(rings), T).translate((0, 0, z0))
if layers: say(f'extruding {len(layers)} layers')
solids = [x for x in (prism(g, i*T) for i, g in enumerate(layers)) if x is not None]
if a.attach and solids and layers:                               # fused on: a thin slab under the bottom layer reaches 20 micron into the
    _b = prism(layers[0], 0)                                     # model, so the union never meets the face flat on flat
    if _b is not None: solids.append(_b.scale((1, 1, min(0.04, T) / T)).translate((0, 0, -0.02)))
if solids: say(f'merging {len(solids)} layers into one body')
solid = mf.Manifold.batch_boolean(solids, mf.OpType.Add)           # one closed, valid solid
EMB = a.embed
if FACE is not None and (a.attach or (AUTO_EDGE and EDGES and not a.no_cut_part and a.embed == 0 and CUT is None)):
    V = np.column_stack([tm.vertices @ RIGHT, tm.vertices @ UP, tm.vertices @ NRM - POS])
    V[FACE_VERTS, 2] = 0.0                                          # the face is exactly the sheet's floor
    part = mf.Manifold(mf.Mesh64(vert_properties=V, tri_verts=np.asarray(tm.faces, dtype=np.uint32)))
    part_ok = part.status() == mf.Error.NoError
    if not part_ok and a.attach: raise SystemExit('--attach needs the model to be a closed, watertight solid.')
    if part_ok and AUTO_EDGE and EDGES and not a.no_cut_part and a.embed == 0 and CUT is None:
        before = solid.volume()
        if not a.attach:                                            # attached: the union below absorbs the overlap, with no coincident surfaces
            solid = solid - part                                    # trim the sheet to the wall's exact surface
            print(f'cut to the model: removed {before - solid.volume():.2f} mm3 of sheet that overlapped walls')
        pieces = solid.decompose()                                  # drop numerical crumbs the cut can leave
        keep = [x for x in pieces if x.volume() > 0.01]
        if len(keep) < len(pieces):
            print(f'dropped {len(pieces) - len(keep)} fragment(s) under 0.01 mm3')
            solid = mf.Manifold.batch_boolean(keep, mf.OpType.Add)
        solid = solid.simplify(0.0005)                              # merge micron-thin slivers where a layer just grazes a wall
    elif not part_ok:
        print('note: the model is not a closed solid, so the exact cut was skipped (use a watertight STL for this)')
    if a.attach:
        if CUT is not None:
            say('cutting the grooves out of the model')
            solid = part - CUT; EMB = 0
            print(f'engraved: removed {part.volume() - solid.volume():.2f} mm3 from the face')
        else:
            say('fusing the layers onto the model')
            solid = solid.translate((0, 0, -a.embed)) + part        # sheet + model = one solid; the model does not move
            EMB = 0
            print('attached: the output is the model with the terrain fused onto the face')
if CUT is not None and (a.cutter_only or FACE is None):
    solid = CUT; EMB = 0; print(f'cutter body: {solid.volume():.1f} mm3')
say('converting to a mesh')
mm = solid.to_mesh()
m = trimesh.Trimesh(np.asarray(mm.vert_properties)[:, :3], np.asarray(mm.tri_verts), process=False)
if FACE is not None:
    P = m.vertices.copy()
    m.vertices = P[:, [0]] * RIGHT + P[:, [1]] * UP + (POS - EMB + P[:, [2]]) * NRM
m.vertices = m.vertices.astype(np.float32).astype(np.float64)        # exactly what the STL will hold
m.merge_vertices(digits_vertex=3)                                      # weld vertices closer than 0.1 micron
m.update_faces(m.area_faces > 1e-10)                                  # zero-area triangles from rounding are not geometry
m.remove_unreferenced_vertices()
def _repair(m, rounds=2, gap=0.002, again=True):
    """Where two surfaces of the solid touch along one edge (a knife-edge ridge pinched to nothing), that edge has four
    faces, which slicers report as errors. Split the shared vertices so each surface gets its own, and move the
    copy 2 micron into its own side: the two surfaces no longer touch, and nothing visible changes."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    for _ in range(rounds):
        F = np.asarray(m.faces); N = len(m.vertices)
        e = np.sort(np.stack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1).reshape(-1, 2), axis=1)
        key = e[:, 0].astype(np.int64) * N + e[:, 1]
        uk, cnt = np.unique(key, return_counts=True)
        badk = uk[cnt > 2]
        if len(badk) == 0: break
        bv = np.unique(np.concatenate([badk // N, badk % N]))
        V = np.asarray(m.vertices).copy(); newv = []
        ck, cc = uk, cnt
        F0 = F.copy()                                               # the faces as they were: splitting one vertex renames corners that its neighbours still look up
        for v in bv:
            fs = np.where((F0 == v).any(1))[0]
            # faces around v are linked when they share an edge at v that has exactly two faces
            rows, cols = [], []
            edge_faces = {}
            for li, f in enumerate(fs):
                for w in F0[f]:
                    if w != v: edge_faces.setdefault(int(w), []).append(li)
            for w, lis in edge_faces.items():
                k = min(v, w) * N + max(v, w)
                ix = np.searchsorted(ck, k)
                if ix < len(ck) and ck[ix] == k and cc[ix] == 2 and len(lis) == 2: rows.append(lis[0]); cols.append(lis[1])
            ncomp, lab = connected_components(coo_matrix((np.ones(len(rows)), (rows, cols)), shape=(len(fs), len(fs))), directed=False)
            if ncomp < 2: continue
            cen = m.triangles_center[fs]
            for c in range(1, ncomp):
                sel = fs[lab == c]
                d = m.triangles_center[sel].mean(0) - V[v]
                d = d / (np.linalg.norm(d) + 1e-30) * gap
                newv.append(V[v] + d); F[sel] = np.where(F[sel] == v, N + len(newv) - 1, F[sel])
        if not newv: break
        m = trimesh.Trimesh(np.vstack([V, np.array(newv)]), F, process=False)
    # a sliver triangle a few micron wide can sit folded against its neighbours (two faces running the same way along an edge)
    F = np.asarray(m.faces); N = len(m.vertices)
    de = np.stack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1).reshape(-1, 2)
    dk = de[:, 0].astype(np.int64) * N + de[:, 1]
    uk, inv, cnt = np.unique(dk, return_inverse=True, return_counts=True)
    dup = np.where(cnt > 1)[0]
    if len(dup):
        fo = np.repeat(np.arange(len(F)), 3); drop = set(); ar = m.area_faces
        for b in dup:
            fs = fo[inv == b]; drop.add(int(fs[np.argmin(ar[fs])]))
        keep = np.ones(len(F), bool); keep[list(drop)] = False
        m = trimesh.Trimesh(m.vertices, F[keep], process=False)
        trimesh.repair.fill_holes(m)                          # the hole is the sliver itself: it is refilled with the right winding
    n_before = len(m.faces); m = _fill_loops(m)
    if again and len(m.faces) != n_before:                 # filling a hole can leave a new pinched edge: run the checks once more
        return _repair(m, rounds, gap, again=False)
    return m
def _fill_loops(m):
    """Close the remaining holes the way a slicer's repair does: follow each loop of open edges and triangulate it
    (ear clipping in the loop's own plane), with the new triangles wound to match their neighbours."""
    F = np.asarray(m.faces); V = np.asarray(m.vertices); N = len(V)
    de = np.stack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1).reshape(-1, 2)
    key = np.minimum(de[:, 0], de[:, 1]).astype(np.int64) * N + np.maximum(de[:, 0], de[:, 1])
    uk, inv, cnt = np.unique(key, return_inverse=True, return_counts=True)
    bnd = de[cnt[inv] == 1]
    if len(bnd) == 0: return m
    nxt = {}
    for a_, b_ in bnd: nxt.setdefault(int(b_), []).append(int(a_))      # the filler runs b -> a
    new_faces = []; skipped = 0
    while nxt:
        s0 = next(iter(nxt)); loop = [s0]
        while True:
            cur = loop[-1]; outs = nxt.get(cur)
            if not outs: break
            t = outs.pop()
            if not outs: del nxt[cur]
            if t == loop[0]: break
            loop.append(t)
        if len(loop) < 3: continue
        if len(loop) > 2000: skipped += 1; continue
        P = V[loop]; c = P.mean(0); ax = np.linalg.svd(P - c, full_matrices=False)[2]
        uv = np.column_stack([(P - c) @ ax[0], (P - c) @ ax[1]])
        area = 0.5 * np.sum(uv[:, 0] * np.roll(uv[:, 1], -1) - np.roll(uv[:, 0], -1) * uv[:, 1])
        if area < 0: uv[:, 1] = -uv[:, 1]                                  # mirror so the loop runs counter-clockwise
        idx = list(range(len(loop)))
        def cross(i, j, k): return (uv[j, 0] - uv[i, 0]) * (uv[k, 1] - uv[i, 1]) - (uv[j, 1] - uv[i, 1]) * (uv[k, 0] - uv[i, 0])
        def inside(i, j, k, q):
            return cross(i, j, q) > 0 and cross(j, k, q) > 0 and cross(k, i, q) > 0
        guard = 0
        while len(idx) > 3 and guard < 100000:
            guard += 1; ear = None; best = (-1e300, 0)
            for pos in range(len(idx)):
                i, j, k = idx[pos - 1], idx[pos], idx[(pos + 1) % len(idx)]
                cr = cross(i, j, k)
                if cr > best[0]: best = (cr, pos)
                if cr > 1e-12 and not any(inside(i, j, k, q) for q in idx if q not in (i, j, k)): ear = pos; break
            if ear is None: ear = best[1]                                  # a degenerate corner: clip the best one anyway
            i, j, k = idx[ear - 1], idx[ear], idx[(ear + 1) % len(idx)]
            new_faces.append([loop[i], loop[j], loop[k]]); idx.pop(ear)
        if len(idx) == 3: new_faces.append([loop[idx[0]], loop[idx[1]], loop[idx[2]]])
    if new_faces:
        m = trimesh.Trimesh(V, np.vstack([F, np.array(new_faces)]), process=False)
    if skipped: print(f'note: {skipped} hole(s) too large to close automatically were left')
    return m
say('cleaning the mesh: welding vertices, removing slivers')
m = _repair(m)
_bits = m.split(only_watertight=False)
if len(_bits) > 1:                                                    # crumbs that collapse at STL precision
    _big = [q for q in _bits if abs(np.einsum('ij,ij->i', q.triangles[:, 0], np.cross(q.triangles[:, 1], q.triangles[:, 2])).sum() / 6) > 0.01]   # plain signed volume: trimesh's own divides by zero on empty crumbs
    if len(_big) < len(_bits):
        print(f'dropped {len(_bits) - len(_big)} crumb(s) smaller than 0.01 mm3 at export')
        m = trimesh.util.concatenate(_big)
say(f'writing {a.output} ({len(m.faces)} triangles)')
m.export(a.output)
if a.preview and FACE is not None:
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(11, 6))
    for k, g in enumerate(layers):
        for pp in parts(g):
            ax.fill(*pp.exterior.xy, color=plt.cm.terrain(k/len(layers)), lw=0)
            for h in pp.interiors: ax.fill(*h.xy, color='white', lw=0)
    for fp in ([FACE] if FACE.geom_type == 'Polygon' else FACE.geoms):
        for ring in [fp.exterior, *fp.interiors]: ax.plot(*ring.xy, 'r-', lw=1)
    ax.set_aspect('equal'); ax.set_title('view from outside the face (red = face outline and holes)')
    fig.savefig(a.preview, dpi=110, bbox_inches='tight')
say('checking the result: open edges and face orientation')
e = trimesh.Trimesh(m.vertices.astype(np.float32).astype(np.float64), m.faces); e.merge_vertices(digits_vertex=7)
u, c = np.unique(e.edges_sorted, axis=0, return_counts=True)
try:   # manifold3d only accepts a mesh that is a consistently oriented 2-manifold: the strictest test of what a slicer will see
    mf.Manifold(mf.Mesh64(vert_properties=np.asarray(e.vertices, dtype=np.float64), tri_verts=np.asarray(e.faces, dtype=np.uint32))); _oriented = True
except Exception:
    _oriented = False
print(f'open edges: {(c==1).sum()}, non-manifold edges: {(c>2).sum()}, watertight: {e.is_watertight}, consistently oriented: {_oriented}')
if not (e.is_watertight and _oriented) and a.engrave and a.path_tolerance < 0.05 + 0.02:
    import sys, os     # a groove edge grazed another within a micron: smooth the paths a little differently and rebuild
    _nt = round(a.path_tolerance + 0.01, 4); print(f'retrying with path tolerance {_nt} mm')
    _ar = list(sys.argv[1:])
    if '--path-tolerance' in _ar: _i = _ar.index('--path-tolerance'); del _ar[_i:_i+2]
    os.execv(sys.executable, [sys.executable, os.path.abspath(__file__), *_ar, '--path-tolerance', str(_nt)])
if not (e.is_watertight and _oriented) and not a.engrave and a.reach < 0.6 + 0.05:
    # a layer edge grazed the wall within a micron: change the overshoot slightly and rebuild
    import sys, os
    nxt = round(a.reach - 0.03 if a.reach >= 0.6 else a.reach - 0.03, 3) if a.reach > 0.45 else None
    if nxt:
        print(f'retrying with overshoot {nxt} mm to avoid a grazing contact')
        args = [x for x in sys.argv[1:]]
        if '--reach' in args: i = args.index('--reach'); del args[i:i+2]
        os.execv(sys.executable, [sys.executable, os.path.abspath(__file__), *args, '--reach', str(nxt)])
print((f'{"cutter body" if (a.cutter_only or not a.fit_stl) else "engraved model"}, cuts {a.groove_depth:g} mm deep; ' if a.engrave
       else f'{len(layers)} layers x {T} mm = {len(layers)*T:.3f} mm thick; ') +
      f'size {m.extents[0]:.1f} x {m.extents[1]:.1f} x {m.extents[2]:.3f} mm; '
      f'{len(m.faces)} triangles -> {a.output}')
