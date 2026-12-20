# Notes for coding agents

This repository is one command-line tool, `svg_to_stl.py`. It turns an SVG (a contour map or any drawing) into a watertight STL: stacked terrain layers, layers fused onto a face of another model, or grooves and pockets engraved into that face. Read `README.md` for what users see. This file covers what you need to change it safely.

## Setting up and checking your work

```sh
make setup     # .venv with requirements.txt installed
make check     # compiles the script, builds the 4 examples into out/, fails unless all 4 are watertight
pipx install --force .   # optional: check the installed `svg-to-stl` command too
```

Run `make check` after every change to geometry or mesh code. Every run of the script prints a final line like this, and it is the acceptance test:

```text
open edges: 0, non-manifold edges: 0, watertight: True, consistently oriented: True
```

A result that is watertight but not consistently oriented still fails in slicers. Don't loosen these checks to make a run pass.

For quick checks on a big face, the hidden option `--window X Y Z R` cuts only a square of half-size R mm around a model-space point.

## Layout of `svg_to_stl.py`

The file runs top to bottom as a script; there is no `main()`. In order:

1. **Docstring:** a short summary for people reading the code. The help text does not come from it.
2. **Options:** `_OPTIONS` lists every option once, in topic groups. Each entry has its flags, its `argparse` settings, a one-line summary (shown by `-h`) and a full description (shown by `--help`). Write the default into both texts yourself, because some defaults depend on the input. In the full description, `\n` starts a new paragraph, and a line starting with four spaces is a command, printed as typed. `_EXAMPLES` and `_NOTES` close `--help`. `_Fmt` wraps everything to the terminal width.
3. **SVG reading.**
   - Contour maps, detected by every `<path>` id starting with `elev`, are parsed with fast regexes. They are absolute `x,y` pixel-grid polylines.
   - Every other SVG goes through `read_art()` (`svgelements`), and `art_split()` sorts it into an area to pocket and lines to groove.
   - Swapped file arguments (STL first) are detected and corrected. `--list-faces` is handled here, before any SVG is read.
4. **`PICKER_HTML`:** the browser face picker, a self-contained page with three.js inlined so it works offline. `pick_face_in_browser()` serves it on 127.0.0.1 with a random token. Its `/preview` endpoint calls `preview_for()`, so the picker always shows the same placement the script will cut.
5. **Face handling:**
   - finding faces: `find_regions`, `face_from_point`, `setup_face`;
   - edge matching: `boundary_shifts`, `edge_margin`;
   - placement: `fit_place`, shared by the CLI and the picker, and `place_with`.
6. **Layers:** footprints, nesting, edge shaping, extrusion.
7. **Engraving:** the block starting `if a.engrave:` builds one cutter body from:
   - V prisms along every line segment, with a wedge or cone at each bend;
   - flat-bottomed lines, which become pockets of the line buffered to its width;
   - pockets: the shape's prism plus a V along its outline, which together are exactly the shape grown outward at the wall angle.
   
   The pieces are merged once with `Manifold.batch_boolean`. The cutter is clipped to the face, extended straight through edges where the wall falls away, then subtracted from the model.
8. **Mesh export:**
   - welding;
   - sliver and crumb removal;
   - `_repair()`, which unpinches non-manifold edges and fixes folds;
   - `_fill_loops()`, which closes open-edge loops by ear-clipping;
   - the final checks, then automatic retries that re-run the script with a slightly different `--reach` or `--path-tolerance`.

## Things that are easy to get wrong

- **manifold3d is lazy.** Boolean results are computed on first use, so time the step that forces evaluation (`num_tri()`), not the line that builds it.
- **Coplanar contact breaks unions.** When the layers are fused onto a face, the bottom layer reaches 20 µm into the model, so the union never meets the face flat on flat. Keep tiny overlaps like that rather than exact coincidence.
- **Layer numbers are the SVG's own.** Messages and `--major-every` / `--major-start` use original SVG layer numbers, even with `--layers` or `--skip-first`.
- **`--fit inside` must stay exact.** It searches size and position against the drawing's convex hull, then grows to the exact limit. The margin is measured from the outer edge of the cut, including the extra width the sloped walls add at the surface.
- **No model-specific behaviour.** `AUTO` picks the largest flat face, full stop. Don't add rules that only suit one model.
- **Dependencies.** New ones go in `requirements.txt` (used by `make setup`), in `pyproject.toml` (used by `pipx install` and `uv tool install`), in the install hint at the top of the docstring, and in the import check near the top.
- **The installed command.** `pyproject.toml` installs `svg_to_stl.py` as a module. It also installs `svg_to_stl_cli.py`, whose `main()` runs the script with `runpy` exactly as `python svg_to_stl.py` would. Keep the script runnable both ways: don't rely on its folder holding other files, and leave `sys.argv` alone (`--help` takes the command's name from it). The automatic retries re-run the script with `sys.executable` and its own `__file__`, which works in both cases.

## Examples and docs

- `examples/make_examples.py` regenerates `hills.svg`, `compass.svg` and `plaque.stl`. They are committed, and all of them are original: don't add third-party maps or models to the repo.
- `docs/*.png` are the README screenshots, taken from the picker page in a browser. If the picker's layout or the examples change visibly, retake them.

## Style

- The script is deliberately a single file that users can copy anywhere. Keep it that way.
- Progress goes through `say()` (a timestamped line). Messages are plain sentences in the user's terms (face, groove, layer), not internal names.
- Comments explain why, not what.
