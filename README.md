# EarthMotion

**Turn a prompt into an editable Google Earth Studio camera move or an offline globe MP4 with Claude Code or Codex.**

[**Download EarthMotion (ZIP)**](https://github.com/cdritik-cyber/earth-motion/archive/refs/heads/main.zip) · [Install the skill](#install) · [Recreate the animation below](#render-a-local-mp4)

**Try it before installing.** Unzip the download and [import the Taj Mahal project](#render-in-chrome) in Google Earth Studio to preview a 10-second vertical shot.

**Example prompt**

> Render a six-second local globe MP4 from New York to London at 24 fps. Draw a coral route as the camera moves and keep both city names visible.

<p align="center"><img src="docs/atlantic.gif" width="720" alt="A red route draws across the Atlantic from New York to London on a rotating globe"></p>

*New York to London · 6 seconds · [example files](examples/atlantic) · local Natural Earth renderer*

[Install](#install) · [Try a prompt](#try-a-prompt) · [Render in Chrome](#render-in-chrome) · [Command reference](docs/commands.md) · [Troubleshooting](#troubleshooting)

## Choose your output

| I want… | Ask for | What you get |
|---|---|---|
| Satellite imagery, terrain or a landmark orbit | An Earth Studio shot | An editable `camera.esp` and a browser-assisted render when available |
| A moving route, location labels and a finished MP4 | A local globe animation | An H.264 video with Natural Earth geography, rendered offline |
| An MP4 from exported Earth Studio images | Encode my frame folder | An H.264 video checked against the requested shot |

**What is automatic?** The skill plans the shot and runs the generator. Local map videos render entirely on your machine. For Google Earth footage, sign in to [Earth Studio](https://earth.google.com/studio/) in Chrome. With browser control, your agent can import the project, submit a render, download the MP4 and check it. Without browser control, follow the [manual steps](#render-in-chrome). The project format is unofficial and can change.

**Tested in Earth Studio** · The [Taj Mahal example](examples/taj-mahal) was imported in Chrome and rendered using Google's cloud renderer. The downloaded H.264 video measured 1080 × 1920, 30 fps and 300 frames for exactly 10 seconds.

## Install

You need Python 3.10 or newer and a local installation of [Claude Code](https://code.claude.com/docs/en/skills) or [Codex](https://developers.openai.com/codex/skills/).

1. [Download the ZIP](https://github.com/cdritik-cyber/earth-motion/archive/refs/heads/main.zip) and unzip it. Open the folder containing `install.py`.
2. Open a terminal in that folder and run one command.

   | Install for | Command |
   |---|---|
   | Claude Code | `python install.py claude` |
   | Codex | `python install.py codex` |
   | Both | `python install.py both` |

3. Start a new chat in your agent. On Windows, use `py` if `python` is unavailable. On macOS or Linux, try `python3`.

The installer copies one self-contained folder per agent. It works offline and leaves existing installations alone. Add `--project .` to install only in the current project. See [updates and removal](docs/commands.md#manage-the-installation).

**Prefer to skip the terminal?** Open the extracted folder in your agent and paste this request.

> Read install.py, install EarthMotion for this agent, and test it by generating an editable orbit around the Eiffel Tower. Show me the project file.

## Try a prompt

Use `/earth-motion` in Claude Code or `$earth-motion` in Codex. Then describe the place, movement and timing.

**Vertical short**

> Make a 10-second 9:16 Google Earth Studio clip. Start in space, drop toward the Taj Mahal for six seconds, orbit clockwise, then pause. Render it in Chrome and give me the MP4 and the editable project.

**Documentary route**

> Render a six-second local globe MP4 at 24 fps from New York to London. Draw a coral line as the camera moves. Keep both city names visible.

**Three stops**

> Create a vertical map video from Delhi through Dubai to London. Use a gold line, spend four seconds on each leg and hold the last frame for a second. Give me the editable Studio version too.

The skill bundles common places and can use coordinates anywhere. It can search for other cities with [Open-Meteo](https://open-meteo.com/en/docs/geocoding-api). For a precise site, give a pin such as `Taj Mahal@27.17515,78.04214,171` with latitude, longitude and ground elevation in metres.

## Render in Chrome

Try the [Taj Mahal project](examples/taj-mahal/camera.esp) straight from the extracted folder. You can do this before installing anything.

1. Open [Earth Studio](https://earth.google.com/studio/) in desktop Chrome and sign in.
2. Use the arrow beside **Open project → Import .esp file**. In the editor, use **File → Import → Earth Studio Project**. Choose `examples/taj-mahal/camera.esp` and preview the first, middle and last frames.
3. For pins and a static route, import `overlay.kml` separately as an overlay. Skip this for clean footage.
4. Select **Render → Video (.mp4)** if available. Check the frame range. Studio includes both endpoints, so the example runs from 0 through 299. Leave the credits visible and click **Submit**.
5. Download the completed video from **Animation → Cloud Renders**. Ask the agent to verify it, or use the [verification command](docs/commands.md#finish-a-studio-render).

Google describes [cloud rendering](https://earth.google.com/studio/docs/making-animations/cloud-rendering/) as experimental. If you prefer [local rendering](https://earth.google.com/studio/docs/making-animations/rendering/), keep the tab focused, export JPEG frames and give the folder to your agent for encoding. The [rendering guide](skills/earth-motion/references/studio.md) explains verification and recovery.

## Render a local MP4

Install the optional packages once in your Python environment. No Google account or API key is needed for this example.

```sh
python -m pip install -r skills/earth-motion/requirements-map.txt
python skills/earth-motion/scripts/earthmotion.py map examples/atlantic
```

Open `examples/atlantic/map.mp4`. The renderer checks resolution, frame rate and decoded frame count. For a quicker trial, add `--draft`. The globe shows regional geography. Use Earth Studio for close-ups of streets, terrain and buildings.

## Troubleshooting

| Problem | First thing to try |
|---|---|
| The agent cannot find the skill | Start a fresh local session. Check the [install paths](docs/commands.md#manage-the-installation). |
| The wrong city appears | Give the country or precise coordinates and check the resolved place in `shot.json`. |
| The camera passes through terrain | Supply ground elevation, increase height, reduce tilt and preview again. |
| Studio cannot import the project | Check that the download is a real .esp file. Try the bundled example and report any Studio error with a non-sensitive reproduction. |
| A map dependency is missing | Run pip with the same Python interpreter you use to render. |
| The output exists | Choose another folder or MP4 filename. EarthMotion preserves existing results. |

## Credits and use

[MIT](LICENSE) covers the code. The offline texture uses [Natural Earth](https://www.naturalearthdata.com/). The project format draws on [CinematicEarth](https://github.com/MayerT1/CinematicEarth) and [google-studio-utils](https://github.com/mkatzef/google-studio-utils). See [third-party notices](skills/earth-motion/THIRD_PARTY.md).

EarthMotion is independent of Google, Anthropic and OpenAI. Keep the [Google Earth and provider credits](https://earth.google.com/studio/docs/attribution/) visible throughout Earth footage. Check [Google's usage guidelines](https://about.google/brand-resource-center/products-and-services/geo-guidelines/) before publishing, especially for advertising or promotional work.
