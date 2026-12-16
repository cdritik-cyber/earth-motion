"""Animated orthographic locator maps with public-domain Natural Earth geography."""

import sys
from math import ceil, cos, radians, sin
from pathlib import Path

import cv2 as cv
import numpy as np
from camera import arc, between, dimensions, smooth, vector
from PIL import Image, ImageDraw, ImageFont


def font_for(size):
    for filename in (
        "C:/Windows/Fonts/seguisb.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "DejaVuSans.ttf",
    ):
        try:
            return ImageFont.truetype(filename, size)
        except OSError:
            pass
    return ImageFont.load_default(size=size)


class Globe:
    def __init__(self, shot, color, draft):
        self.shot = shot
        w, h = self.size = dimensions(shot, draft)
        self.scale = min(w, h)
        self.width = max(2, round(self.scale * 0.005))
        self.accent = tuple(bytes.fromhex(color))
        self.font = font_for(round(self.scale * 0.037))
        path = Path(__file__).resolve().parents[1] / "assets" / "atlas.jpg"
        tex = cv.imdecode(np.frombuffer(path.read_bytes(), dtype=np.uint8), cv.IMREAD_COLOR)
        self.texture = cv.cvtColor(tex, cv.COLOR_BGR2RGB)
        # Keep trigonometry off the full-size grid.
        self.grid_w, self.grid_h = (ceil(w / 2), ceil(h / 2))
        y, x = np.mgrid[0 : self.grid_h, 0 : self.grid_w].astype(np.float32)
        self.x = (x * 2 + 0.5 - w / 2) / self.scale
        self.y = (h / 2 - y * 2 - 0.5) / self.scale
        sky = np.zeros((h, w, 3), np.uint8)
        sky[:] = [6, 14, 26]
        rng = np.random.default_rng(418)
        for _ in range(round(w * h / 2900)):
            i, j = rng.integers(w), rng.integers(h)
            sky[j, i] = rng.integers(34, 108)
        self.sky = cv.GaussianBlur(sky, (3, 3), 0.5)
        self.markers = np.array([vector(p.lat, p.lon) for p in shot.places])
        self.legs = [
            np.array([vector(*between(a, b, k / 240)) for k in range(241)])
            for a, b in zip(shot.places, shot.places[1:])
        ]

    def camera(self, t):
        s = self.shot
        a = s.places[0]
        u = s.progress(t)
        if self.legs:
            i, x = s.leg(t)
            a, b = s.places[i : i + 2]
            lat, lon = between(a, b, 0.28 + 0.44 * x)
            # A stationary moment at each stop keeps cuts between route legs clean.
            if len(self.legs) > 1:
                lat, lon = between(a, b, x)
            span = max(arc(p, q) for p, q in zip(s.places, s.places[1:]))
            radius = min(2.9, max(0.57, (0.57 * self.size[0] / self.scale) / max(0.15, span)))
            return lat, lon, radius * (1 + 0.12 * cos(x * 6.283)), 0
        if s.move == "pullback":
            u = 1 - u
        reach = s.approach / (s.seconds - s.hold) if s.approach else 0.64
        q = smooth(u / reach) if s.move == "fly-orbit" else smooth(u)
        if s.move == "orbit":
            q = 1
        pan = (
            s.turn * smooth((u - reach) / (1 - reach))
            if s.move == "fly-orbit"
            else s.turn * smooth(u)
        )
        if s.move in ("zoom", "pullback"):
            pan = 0
        return a.lat, a.lon - 36 * (1 - q), 0.42 + 0.92 * q, radians(pan)

    def frame(self, t):
        w, h = self.size
        lat, lon, radius, roll = self.camera(t)
        p, lng = radians(lat), radians(lon)
        east = np.array([-sin(lng), cos(lng), 0])
        north = np.array([-sin(p) * cos(lng), -sin(p) * sin(lng), cos(p)])
        basis = np.stack(
            [
                cos(roll) * east - sin(roll) * north,
                sin(roll) * east + cos(roll) * north,
                vector(lat, lon),
            ]
        )
        x, y = self.x / radius, self.y / radius
        d = cv.magnitude(x, y)
        z = np.sqrt(np.maximum(1 - d * d, 0))

        # Map screen coordinates to a unit sphere and invert longitude/latitude.
        def axis(c):
            a, b, e = basis[:, c].astype("float32")
            return x * a + y * b + z * e

        xx, yy, zz = axis(0), axis(1), axis(2)
        lon_map = np.arctan2(yy, xx)
        lat_map = np.arcsin(np.clip(zz, -1, 1))
        m, n = self.texture.shape[:2]
        mx = (lon_map / (2 * np.pi) + 0.5) * n
        my = np.clip((0.5 - lat_map / np.pi) * m, 0, m - 1)
        # Wrap longitude before resizing so the date line stays continuous.
        globe = cv.remap(
            self.texture,
            mx.astype("float32"),
            my.astype("float32"),
            cv.INTER_LINEAR,
            borderMode=cv.BORDER_WRAP,
        )
        brightness = np.clip(0.63 + 0.42 * z + 0.17 * y - 0.15 * x, 0.32, 1.12)
        glow = np.exp(-np.abs(d - 1) * 45)
        glow_color = np.array([64, 161, 209], np.float32)
        lit = globe * brightness[:, :, None] + ((1 - z) ** 3 * 0.46)[:, :, None] * glow_color
        edge = np.clip((1 - d) * self.scale * radius * 0.55 + 0.5, 0, 1)
        # Add a fine graticule to the globe.
        grid = np.minimum(abs(np.sin(lon_map * 12)), abs(np.sin(lat_map * 12)))
        shimmer = np.clip(1 - grid * self.scale * radius / 21, 0, 1)
        lit += (shimmer * z * 12)[:, :, None]
        surface = lit * edge[:, :, None] + (0.39 * glow)[:, :, None] * glow_color
        surface = cv.resize(
            np.clip(surface, 0, 255).astype("uint8"), (w, h), interpolation=cv.INTER_CUBIC
        )
        sky = cv.resize((1 - edge).astype("float32"), (w, h))
        picture = cv.add(surface, (self.sky * sky[:, :, None]).astype("uint8"))

        def project(points):
            v = points @ basis.T
            return np.rint(
                v[:, :2] * [self.scale * radius, -self.scale * radius] + [w / 2, h / 2]
            ).astype("int32"), v[:, 2]

        active = 0
        if self.legs:
            leg, progress = self.shot.leg(t)
            active = leg + int(progress >= 0.5)
            for i, track in enumerate(self.legs):
                xy, depth = project(track)
                count = int(round(240 * progress)) if i == leg else (240 if i < leg else 0)
                for k in range(0, 240, 5):
                    if depth[k] > 0 and depth[k + 2] > 0:
                        cv.line(
                            picture,
                            xy[k],
                            xy[k + 2],
                            (218, 232, 222),
                            max(1, self.width // 3),
                            cv.LINE_AA,
                        )
                front = xy[: count + 1][depth[: count + 1] > 0]
                if len(front) > 1:
                    cv.polylines(picture, [front], False, (41, 42, 40), self.width + 2, cv.LINE_AA)
                    cv.polylines(picture, [front], False, self.accent, self.width, cv.LINE_AA)
                if i == leg and depth[count] > 0:
                    cv.circle(picture, xy[count], self.width * 2, (255, 255, 246), -1, cv.LINE_AA)
                    cv.circle(picture, xy[count], self.width, self.accent, -1, cv.LINE_AA)

        xy, depth = project(self.markers)
        labels = []
        for i in sorted(range(len(xy)), key=lambda j: abs(j - active)):
            pt = xy[i]
            if depth[i] < 0.01 or not (5 < pt[0] < w - 5 and 5 < pt[1] < h - 5):
                continue
            cv.circle(picture, pt, self.width * 2 + 2, (8, 22, 29), -1, cv.LINE_AA)
            cv.circle(picture, pt, self.width * 2, (251, 250, 237), -1, cv.LINE_AA)
            cv.circle(picture, pt, max(2, round(self.width * 1.4)), self.accent, -1, cv.LINE_AA)
            labels.append((pt, self.shot.places[i].name, i))
        img = Image.fromarray(picture)
        draw = ImageDraw.Draw(img)
        used = []
        for (x, y), name, i in labels:
            font = self.font
            text_w = font.getlength(name)
            if text_w > w * 0.79:
                font = font_for(max(10, int(font.size * w * 0.79 / text_w)))
                text_w = font.getlength(name)
            pad = self.width * 3
            x = min(w - 2 * pad - text_w / 2, max(2 * pad + text_w / 2, x))
            for side in (1, -1):
                cy = y - side * pad * 3.7
                box = (
                    x - text_w / 2 - pad,
                    cy - font.size * 0.8,
                    x + text_w / 2 + pad,
                    cy + font.size * 0.8,
                )
                if box[1] < pad or box[3] > h - pad:
                    continue
                if any(
                    box[0] < r and box[2] > left and box[1] < b and box[3] > top
                    for left, top, r, b in used
                ):
                    continue
                used.append(box)
                draw.rounded_rectangle(box, radius=self.width * 1.4, fill=(9, 23, 35))
                draw.text((x, cy - 1), name, font=font, fill=(253, 251, 238), anchor="mm")
                break
        return img

    def frames(self):
        for i in range(self.shot.frames):
            if i % self.shot.fps == 0:
                print(f"Globe: frame {i + 1}/{self.shot.frames}", file=sys.stderr, flush=True)
            yield self.frame(i / (self.shot.frames - 1)).tobytes()
