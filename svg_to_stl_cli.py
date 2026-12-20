"""Entry point for the installed `svg-to-stl` command.

svg_to_stl.py is a script that runs top to bottom, so this runs it exactly as
`python svg_to_stl.py ...` would, with the same arguments.
"""
import runpy


def main():
    runpy.run_module("svg_to_stl", run_name="__main__")   # sys.argv is left as is, so --help names the command


if __name__ == "__main__":
    main()
