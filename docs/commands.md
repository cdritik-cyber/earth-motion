# Command reference

Run these from the extracted repository folder with Python 3.10+. Claude Code and Codex translate natural language into these same commands. The command line accepts structured arguments.

## Build a project

```sh
python skills/earth-motion/scripts/earthmotion.py build "Taj Mahal" --move fly-orbit --seconds 10 --approach 6 --hold 0.5 --aspect 9:16 --height 650 --turn 100 --out shots/taj
```

Use a new folder name for each version. You get three files.

| File | Purpose |
|---|---|
| `camera.esp` | Editable Studio camera animation. Import it in Chrome. |
| `overlay.kml` | Optional static markers and route lines. Import separately in Studio. |
| `shot.json` | Resolved places, shot parameters, timing and colour for the local renderer and verifier. |

The CLI does not send the project to Google. Add `--studio` to open the Earth Studio page in your default browser. Use Chrome for rendering.

### Find a location

```sh
python skills/earth-motion/scripts/earthmotion.py places
python skills/earth-motion/scripts/earthmotion.py search "Prague, Czechia"
python skills/earth-motion/scripts/earthmotion.py build "Prague@50.08804,14.42076,202" --move orbit --seconds 8 --height 4500 --out shots/prague
```

`places` reads the bundled list. Only `search` contacts a geocoder. It sends a city query to Open-Meteo and lists up to five matches. Confirm the city, region and country, then copy a result into `build`. Search results use GeoNames via Open-Meteo under CC BY 4.0. Review [usage and attribution](../skills/earth-motion/THIRD_PARTY.md).

Coordinate order is **latitude, longitude, ground elevation in metres**. Negative means south or west. Omitted elevation defaults to sea level. Supply an elevation for mountain shots or low orbits. Absolute camera altitude is the target elevation plus height. The software does not query a terrain model or avoid obstacles.

### Choose a move

| Move | Camera behaviour | Useful controls |
|---|---|---|
| `zoom` | Look straight down and descend | `--start`, `--height` |
| `pullback` | Rise from close framing to a wide view | `--height`, `--start` |
| `orbit` | Circle the subject at constant height | `--turn`, `--tilt`, `--heading` |
| `spiral` | Descend and turn simultaneously | `--start`, `--height`, `--turn` |
| `fly-orbit` | Descend, tilt and ease into an orbit | `--approach`, `--turn`, `--height` |
| `route` | Visit 2–12 stops in order, rising between them | Place order, `--height`, `--hold` |

The default is fly-orbit for a single place and route for a list of places. At long distances the camera uses a spherical Earth approximation. Check the preview for date-line crossings, polar paths and terrain.

### Frame and time the shot

| Option | Meaning |
|---|---|
| `--seconds` | 1–120 seconds including the hold. Default 10. Duration rounds to the nearest frame. |
| `--fps` | 24, 25, 30, 50 or 60. Default 30. |
| `--aspect` | 16:9 (1920×1080), 9:16 (1080×1920), 1:1 (1080×1080), 4:5 (1080×1350) or 4:3 (1440×1080). |
| `--height` | Metres above the target for a close shot. Default 1200 for a landmark, 5000 for a route. |
| `--start` | Wide height in metres. Default 15,000,000 or 9500 for a spiral. |
| `--turn` | Signed degrees. Try 90 clockwise or -90 counterclockwise. Up to two turns. |
| `--tilt` | Angle from straight down, 0–80°. Default 48°. Limited at long range. |
| `--heading` | Starting camera direction in degrees clockwise from north. Default 0. |
| `--approach` | Seconds before the orbit settles in, for fly-orbit only. Default 64% of moving time. |
| `--hold` | Seconds frozen at the end. Leave at least half a second for movement. |
| `--color` | Six hex digits for the KML route and local line and pins. Default FF6045. |

### Make a route MP4

```sh
python -m pip install -r skills/earth-motion/requirements-map.txt
python skills/earth-motion/scripts/earthmotion.py build Delhi Dubai London --seconds 9 --hold 1 --color FFC933 --aspect 9:16 --out shots/trip
python skills/earth-motion/scripts/earthmotion.py map shots/trip --draft
python skills/earth-motion/scripts/earthmotion.py map shots/trip
```

The outputs are `map-draft.mp4` and `map.mp4`. Draft is approximately half resolution with even dimensions for H.264. Local videos use a generalised regional map. Nearby places may overlap. They share the locations, timing, aspect and rotation of the plan. Studio controls such as altitude and tilt do not simulate 3D buildings in map mode.

### Finish a Studio render

Follow the [Chrome guide](../skills/earth-motion/references/studio.md) to render your .esp. For local JPEG export, choose a fresh folder and keep the dimensions and full frame range. Install FFmpeg on PATH or run `python -m pip install imageio-ffmpeg`.

```sh
python skills/earth-motion/scripts/earthmotion.py encode shots/taj "renders/Taj frames"
python skills/earth-motion/scripts/earthmotion.py verify shots/taj shots/taj/studio.mp4
```

The encoder takes one uninterrupted numbered JPEG sequence and sorts by frame number. A missing or duplicate frame stops the command. The verifier checks resolution, decoded frame count and frame rate. Use it on downloaded MP4 files as well. Pass `--output movie.mp4` to `map` or `encode` to change the destination. Existing MP4 files are preserved.

## Manage the installation

| Command | Effect |
|---|---|
| `python install.py claude` | Copies the skill to `~/.claude/skills/earth-motion` or the configured Claude directory |
| `python install.py codex` | Copies the skill to `~/.agents/skills/earth-motion` |
| `python install.py both --project .` | Installs both under the current folder |
| `python install.py both --update` | Backs up old versions under each agent's `earth-motion-backups` folder and installs the new copy |

To uninstall, remove just the installed `earth-motion` folder under the relevant skills directory. Your generated shot folders remain separate.

## Run the tests

```sh
python -m unittest discover -s tests -v
```

The suite checks spherical camera alignment, exact timing, date-line motion, aspect ratios, project structure, KML, install and update behaviour, and video handling. The video round trip runs with the optional map packages. Tests never sign into an account or submit a cloud render.
