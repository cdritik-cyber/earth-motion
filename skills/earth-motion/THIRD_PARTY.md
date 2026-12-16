# Sources and licences

## Earth Studio project compatibility

The .esp writer in scripts/project.py adapts the modelVersion 17 structure and camera track encoding documented by [CinematicEarth](https://github.com/MayerT1/CinematicEarth/blob/137c1eaa2f03e06c918c1b22b059637fe3c17790/src/cinematicearth/esp.py) and informed by [google-studio-utils](https://github.com/mkatzef/google-studio-utils). The following licence applies to the CinematicEarth material.

```text
MIT License

Copyright (c) 2026 Tim Mayer

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## Map data

The offline globe uses a precomputed 4096 × 2048 texture made with [Natural Earth](https://www.naturalearthdata.com/about/terms-of-use/). Land, lakes, shaded relief and international land boundaries at 1:50m are public domain. Boundaries are illustrative and generalized. The texture is independent of Google imagery.

Place search uses [GeoNames](https://www.geonames.org/) data via [Open-Meteo](https://open-meteo.com/en/docs/geocoding-api). Credit both sources for search results under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Check the provider's [service terms](https://open-meteo.com/en/terms) before commercial use. Coordinates and offline names work without that service.

## Google Earth Studio

Google Earth Studio, Google Earth, Claude and Codex belong to their respective owners. EarthMotion is an independent tool. No Google imagery is bundled or licensed here. Follow [Google's terms](https://www.google.com/help/terms_maps-earth/), [permissions](https://about.google/brand-resource-center/products-and-services/geo-guidelines/) and [attribution rules](https://earth.google.com/studio/docs/attribution/) for Earth Studio output.

## Optional software

NumPy, OpenCV, Pillow, imageio-ffmpeg and FFmpeg are installed separately. Each is subject to its own licence. This project does not bundle their binaries.
