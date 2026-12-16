---
name: earth-motion
description: Turn location and camera prompts into editable Google Earth Studio projects, assist with Chrome rendering, encode exported JPEGs, or render animated globe maps and travel routes locally. Use for geographic video shots, map flyovers, landmark orbits, and .esp camera paths.
---

# EarthMotion

Translate the prompt into a camera shot. Use Python 3.10+ and the absolute path to `scripts/earthmotion.py` relative to this SKILL.md. Run from the user's working directory. Write each shot into a fresh, clearly named output folder. The examples below abbreviate that absolute script path as EM.

## Pick the output

- For Google Earth imagery or a realistic flyover, build an editable .esp. If the user wants a clip, also follow [the Chrome workflow](references/studio.md) with available browser or computer tools. An .esp alone is a project, never a video.
- For an illustrated globe, animated route, or offline MP4, use the local map renderer. Its world-scale geography comes from Natural Earth. It will not show individual streets or buildings. Do not silently substitute this for requested Google imagery.
- For an existing Google Earth Studio JPEG export paired with a shot folder, run `python EM encode SHOT FOLDER_WITH_JPEGS`. Keep Google's image credits visible.

## Plan and build

1. Resolve positions with `python EM places` or use `"Name@latitude,longitude,elevation"` in decimal degrees and metres above sea level. For other public cities, `python EM search "City, Country"` sends the query to Open-Meteo. Use the matching result and credit GeoNames via Open-Meteo. Check landmarks with an appropriate source if needed. Avoid sharing private addresses with a search provider without permission. If a material ambiguity remains, ask which location the user wants.
2. Match movement, timing, framing and direction. Default to a 10-second 16:9 fly-orbit, or route for multiple stops. Use 9:16 for Reels or Shorts. A positive turn moves clockwise. Height means metres above the target. Choose ~600–1500 m for a monument and ~5000–15000 m for a city. Account for relief and tall structures. For a series, build one folder per distinct shot.
3. Run the command and check shot.json against the request. For example

```sh
python EM build "Taj Mahal" --move fly-orbit --height 650 --turn 100 --seconds 10 --approach 6 --hold 0.5 --aspect 9:16 --out shots/taj
python EM build "New York" London --seconds 6 --fps 24 --color FF5846 --out shots/atlantic
```

Use `--move zoom`, `pullback`, `orbit`, `spiral`, `fly-orbit` or `route`. For full controls run `python EM build --help`. Coordinates starting with a minus sign need a label before @. Route visits stops in order with equal time per leg. The separate overlay.kml contains static pins and lines. Animated line drawing belongs to the local map mode.

## Local video

Use the Python environment that has the optional packages. If missing, install `requirements-map.txt` from the skill into a project virtual environment as appropriate. Run `python EM map shots/atlantic` for map.mp4 or add `--draft` for half resolution. This renders a globe animation with geographic labels and the selected timing. Local orbit rotates the map. Tilt, exact altitude and heading are Studio controls.

## Delivery

Link the finished MP4 and editable project when available. State the renderer and verification result. If sign-in, permissions, missing tools or a pending render prevent completion, keep the generated files and give the next exact step. Never claim a submitted job has downloaded.
