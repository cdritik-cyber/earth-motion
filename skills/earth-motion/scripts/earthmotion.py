"""EarthMotion CLI. Use Python 3.10 or newer."""

import argparse
import json
import re
import webbrowser
from pathlib import Path

from camera import FORMATS, SHOTS, Shot, dimensions
from media import encode, sequence, verify
from places import LANDMARKS, resolve, search
from project import build_project, overlay


def cli():
    parser = argparse.ArgumentParser(
        description="Build Google Earth Studio shots or render locator maps."
    )
    commands = parser.add_subparsers(dest="cmd", required=True)
    commands.add_parser("places", help="List offline place names")
    commands.add_parser("search", help="Find cities via Open-Meteo").add_argument("query")
    b = commands.add_parser("build", help="Create a new folder with .esp, .kml and shot.json")
    b.add_argument("places", nargs="+", help='Offline name or "Label@latitude,longitude,elevation"')
    b.add_argument("--out", type=Path, required=True, help="New shot folder")
    b.add_argument("--move", choices=SHOTS, help="Default: fly-orbit for one place, route for more")
    b.add_argument("--seconds", type=float, default=10)
    b.add_argument("--aspect", choices=FORMATS, default="16:9")
    b.add_argument("--fps", type=int, choices=(24, 25, 30, 50, 60), default=30)
    b.add_argument("--height", type=float, help="Close height above target in metres")
    b.add_argument("--start", type=float, help="Wide height in metres")
    b.add_argument("--turn", type=float, help="Signed orbit arc in degrees, positive clockwise")
    b.add_argument("--heading", type=float, default=0, help="Starting compass heading")
    b.add_argument("--tilt", type=float, default=48, help="Local orbit angle from vertical")
    b.add_argument("--approach", type=float, help="Seconds spent on the approach in fly-orbit")
    b.add_argument("--hold", type=float, default=0, help="End hold included in total seconds")
    b.add_argument("--color", default="FF6045", help="RRGGBB for route and map pins")
    b.add_argument(
        "--studio", action="store_true", help="Also open Earth Studio in the default browser"
    )
    for name, help_text in [
        ("map", "Render a local globe MP4 using Natural Earth"),
        ("encode", "Convert an Earth Studio JPEG sequence to MP4"),
        ("verify", "Check an existing MP4 against the requested shot"),
    ]:
        cmd = commands.add_parser(name, help=help_text)
        cmd.add_argument("folder", type=Path, help="Shot folder created by build")
        if name == "encode":
            cmd.add_argument("frames", type=Path)
        if name == "verify":
            cmd.add_argument("video", type=Path)
        else:
            cmd.add_argument("--output", type=Path, help="Optional MP4 destination")
        if name != "encode":
            cmd.add_argument("--draft", action="store_true", help="Half resolution")
    return parser


def make(args):
    move = args.move or ("route" if len(args.places) > 1 else "fly-orbit")
    opts = {
        key: getattr(args, key)
        for key in ("seconds", "fps", "aspect", "heading", "tilt", "approach", "hold")
    }
    defaults = dict(
        height=5000 if move == "route" else 1200,
        start=9500 if move == "spiral" else 15000000,
        turn=180 if move in ("orbit", "spiral") else 90,
    )
    for key, value in defaults.items():
        opts[key] = value if getattr(args, key) is None else getattr(args, key)
    shot = Shot([resolve(place) for place in args.places], move, **opts)
    color = args.color.removeprefix("#").upper()
    if not re.fullmatch("[0-9A-F]{6}", color):
        raise ValueError("Choose a six-digit RGB colour, e.g. FF533D.")
    dest = args.out
    project = build_project(shot, dest.resolve().name)
    manifest = dict(version=1, shot=shot.to_dict(), color=color)
    if dest.exists():
        raise ValueError(f"Folder already exists: {dest}. Choose another --out folder.")
    dest.mkdir(parents=True)
    (dest / "camera.esp").write_text(
        json.dumps(project, separators=(",", ":"), allow_nan=False), encoding="utf8"
    )
    (dest / "overlay.kml").write_text(overlay(shot, color), encoding="utf8")
    (dest / "shot.json").write_text(
        json.dumps(manifest, indent=2, allow_nan=False) + "\n", encoding="utf8"
    )
    print(f"{move} | {shot.aspect} | {shot.frames} frames at {shot.fps} fps")
    print(" -> ".join(p.name for p in shot.places))
    print(
        f"Import in Chrome at https://earth.google.com/studio/\n{(dest / 'camera.esp').resolve()}"
    )
    print("Optional static pins and route: overlay.kml. Use Render for Earth imagery.")
    if args.studio:
        webbrowser.open_new_tab("https://earth.google.com/studio/")


def main(args):
    if args.cmd == "places":
        for name, (lat, lon, elev) in LANDMARKS.items():
            print(f"{name}@{lat},{lon},{elev}")
        return
    if args.cmd == "search":
        return search(args.query)
    if args.cmd == "build":
        return make(args)
    folder = args.folder
    data = json.loads((folder / "shot.json").read_text(encoding="utf8"))
    if data["version"] != 1 or not re.fullmatch("[0-9A-Fa-f]{6}", data["color"]):
        raise ValueError("Unsupported or invalid shot.json")
    shot = Shot.from_dict(data["shot"])
    size = FORMATS[shot.aspect]
    if args.cmd == "verify":
        return verify(args.video, shot, dimensions(shot, args.draft))
    if args.cmd == "encode":
        path = args.output or folder / "studio.mp4"
        sequence(args.frames, path, shot)
    else:
        try:
            from globe import Globe
        except ImportError as err:
            raise ValueError(
                f"{err}. Install the optional map packages from requirements-map.txt."
            ) from None
        globe = Globe(shot, data["color"], args.draft)
        path = args.output or folder / ("map-draft.mp4" if args.draft else "map.mp4")
        size = globe.size
        encode(globe.frames(), path, shot.fps, size)
    verify(path, shot, size)
    print(path.resolve())


if __name__ == "__main__":
    parser = cli()
    try:
        main(parser.parse_args())
    except (ValueError, TypeError, KeyError, OSError, OverflowError) as error:
        parser.exit(2, f"EarthMotion: {error}\n")
