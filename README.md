# svg-to-stl

Turn an SVG into a 3D-printable STL. You can stack a topographic contour map into terrain layers, fuse those layers onto a flat face of another model, or cut any SVG drawing into a face as grooves and pockets. The output is a single watertight solid that slicers accept without repairs.

It's one Python script, `svg_to_stl.py`. A built-in browser page shows the SVG on a face of your model before anything is cut.

![The face picker: the example drawing placed on the plaque's top face](docs/picker.png)

## What it makes

| | |
|---|---|
| ![Contour lines engraved into a plaque](docs/hills-engraved.png) | ![A drawing engraved into a plaque](docs/compass-engraved.png) |
| **Engraved contours.** Each elevation becomes a V-groove. Here every 5th contour is wider. | **Engraved drawing.** Filled shapes become pockets and stroked lines become grooves. |
| ![Terrain layers fused onto a plaque](docs/hills-on-plaque.png) | ![A stand-alone stack of terrain layers](docs/hills-terrain.png) |
| **Terrain fused onto a model.** The layers follow the face's outline, holes and edge chamfers. | **Stand-alone terrain.** One layer per elevation, in one solid. |

## Install as a command

You need Python 3.10 or newer. [pipx](https://pipx.pypa.io/) or [uv](https://docs.astral.sh/uv/) installs `svg-to-stl` as a command in its own private environment, so its dependencies never touch your other Python projects:

```sh
pipx install git+https://github.com/tjstansell/svg-to-stl
# or
uv tool install git+https://github.com/tjstansell/svg-to-stl

svg-to-stl --help
```

`pipx upgrade svg-to-stl` updates it and `pipx uninstall svg-to-stl` removes it; `uv tool upgrade` and `uv tool uninstall` do the same for uv. The examples below use `python svg_to_stl.py`; with the installed command, type `svg-to-stl` in its place.

## Working from a clone

To run the examples or change the code, clone the repo. This needs `make` as well.

```sh
git clone https://github.com/tjstansell/svg-to-stl.git
cd svg-to-stl
make setup        # creates .venv/ and installs the requirements into it
make check        # optional: builds the examples and confirms they are watertight
```

Then run the script with the environment's Python:

```sh
.venv/bin/python svg_to_stl.py --help
# or: source .venv/bin/activate && python svg_to_stl.py --help
```

You can also install your clone as the command with `pipx install .`, or skip `make` and use any virtualenv tool you like. With `uv`, for example:

```sh
uv venv && uv pip install -r requirements.txt
```

`--pick` opens a page in your web browser. Everything stays on your machine: the page talks only to the script, on `127.0.0.1`.

## Quick start

`make examples` builds four models from the files in [`examples/`](examples) into `out/`. Each command it runs is a good starting point:

```sh
# terrain layers: one 0.2 mm layer per elevation, 150 mm wide
python svg_to_stl.py examples/hills.svg -t 0.2 -w 150 -o out/hills-terrain.stl

# contour grooves cut into the plaque's top face, every 5th one wider
python svg_to_stl.py examples/hills.svg --engrave --major-every 5 \
    --fit-stl examples/plaque.stl --face=+Z -o out/hills-engraved.stl

# a drawing cut into the same face, kept 8 mm clear of its edge
python svg_to_stl.py examples/compass.svg --engrave --margin 8 \
    --fit-stl examples/plaque.stl --face=+Z -o out/compass-engraved.stl

# 8 of the elevation layers, 0.15 mm each, fused onto the plaque
python svg_to_stl.py examples/hills.svg -t 0.15 --layers 8 \
    --fit-stl examples/plaque.stl --face=+Z --attach -o out/hills-on-plaque.stl
```

Add `--pick` to any command that uses `--fit-stl` to choose the face and placement by clicking.

## The inputs

**Contour maps.** A contour map is an SVG with one filled `<path id="elev-N">` per elevation. Each path covers the area at or above that height. [contours.axismaps.com](https://contours.axismaps.com/) exports this format, and [`examples/hills.svg`](examples/hills.svg) is a synthetic one in the same layout. The script recognises the format by those `elev-` ids.

**Any other SVG.** It is read as a drawing: paths, shapes, curves, transforms, fill rules and stroke widths. Embedded images are ignored, so an Inkscape "Trace Bitmap" result works as is. White fills cover what is under them, as they do on screen.

## Choosing the face

`--fit-stl MODEL.stl` puts the SVG on a flat face of another model. There are four ways to choose the face:

- **`--pick`** opens the model in your browser. Hover to highlight a face and click to select it. The SVG is drawn on that face exactly as it will be cut, and redrawn as you change the fit, border, zoom, rotation or shift. "Reset placement" goes back to the values on your command line. Press **Use selected face** and the script carries on. It also prints the equivalent options so you can run again without the browser.
- **`--face +Y`** picks the largest flat face pointing along that axis. Write a minus with an equals sign: `--face=-Y`. `--face AUTO`, the default, picks the largest flat face.
- **`--face-at X Y Z`** picks the face at, or nearest to, that point in the model's coordinates.
- **`--list-faces`** shows the largest flat faces with a point on each, and which `--face` value picks each one:

```text
$ python svg_to_stl.py examples/plaque.stl --list-faces
plaque.stl: 154 flat faces; the 15 largest:
id     area mm2   normal                  a point on it (--face-at)   holes   --face
0         16916   (+0.000,+0.000,-1.000)  -29.27 -18.69 0.00              1   AUTO, -Z
24        16118   (+0.000,+0.000,+1.000)  -28.75 -18.13 8.00              1   +Z
...
```

The normal is the direction the face points, outward from the solid.

The face keeps its outline, holes and cut-outs. Layers follow the walls around them: they narrow along a chamfered edge, and grow to meet the walls of a recessed face. `--chamfer W` sets one fixed edge ramp instead, and `--chamfer 0` turns edge shaping off.

## Placing the SVG on the face

| Option | What it does |
|---|---|
| `--fit inside` | The largest size at which every cut stays `--margin` mm (default 3) inside the face's outer edge. The default for drawings. |
| `--fit cover` | Fills the face and crops what overhangs. The default for contour maps. |
| `--fit contain` | Fits the whole canvas within the face's bounding box. |
| `--zoom F` | Scales the SVG by F after fitting, so 2 is twice as big. Use it with `--shift DX DY` (mm) and `--rotate DEG` to choose which part of a map lands on the face. |

## Engraving

`--engrave` cuts into the face instead of adding layers, the way a V-bit router would:

- **Lines get a V-groove**, `--groove-depth` deep (default 0.5 mm) with walls at half of `--groove-angle` (default 90°). A groove can have a flat bottom: it takes each path's SVG `stroke-width`, or `--line-width MM` for all of them. The walls keep the same slope.
- **Filled shapes become pockets.** The floor is exactly the shape, at full depth. The walls lean outward, so the opening is `depth × tan(angle/2)` bigger all round: 0.5 mm at the defaults.
- **`--engrave-as auto|lines|fill`** chooses between the two. `auto` cuts contour maps as lines, and in a drawing cuts filled shapes as pockets and stroke-only paths as lines.
- **Major contours:** `--major-every N` (with `--major-start L`) makes every Nth contour wider at the surface, to `--major-width` (mm, or a percentage such as the default `200%`). They keep the same depth, so the extra width becomes a flat bottom.
- **Edges:** cuts run straight on through chamfered edges and holes, so no thin sliver is left at the edge.
- **Cutter only:** `--cutter-only` writes just the cutting body, for subtracting it yourself in CAD.

## Terrain layers

- **Thickness:** without `--engrave`, each elevation becomes a layer `-t` mm thick (default 0.2).
- **Choosing layers:** `--layers N` keeps N evenly spaced elevations, and `--skip-first N` drops the lowest ones. Messages always use the SVG's original layer numbers.
- **Fused output:** with `--fit-stl`, the layers are trimmed to the face. `--attach` writes the model with the terrain fused on, instead of the sheet alone.
- **Several faces:** to cover more than one face, feed one run's output into the next run's `--fit-stl`.
- **Thin features:** `--min-feature 0.4` removes specks and slivers narrower than your nozzle.

## Output checks

Before writing, every run:

- welds vertices;
- removes slivers;
- repairs any open edges, the way PrusaSlicer would;
- reports open edges, non-manifold edges, watertightness and face orientation.

If a result still isn't clean, it automatically retries with slightly different path settings. A normal run ends with:

```text
open edges: 0, non-manifold edges: 0, watertight: True, consistently oriented: True
```

`-h` gives a one-line summary of every option, grouped by topic. `--help` describes each one in full, with examples.

## License

[MIT](LICENSE)
