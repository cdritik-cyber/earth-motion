"""Run from the repository root with python -m unittest discover -s tests -v."""

import importlib.util
import json
import math
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills" / "earth-motion" / "scripts"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(SCRIPTS))

from camera import SHOTS, Place, R, Shot, arc, between, vector
from media import encoder, sequence, verify
from places import resolve
from project import build_project, overlay

from install import install


class CameraTests(unittest.TestCase):
    def setUp(self):
        self.a = resolve("Taj Mahal")
        self.b = resolve("London")

    def test_camera_points_at_landmark(self):
        for move in ("orbit", "spiral", "fly-orbit"):
            shot = Shot([self.a], move=move, turn=-360, start=10000, height=800, tilt=55)
            for _, lon, lat, alt, yaw, pitch in shot.tracks():
                # Compare the line of sight to the landmark in Earth-centred space.
                normal = vector(lat, lon)
                north = vector(90 - lat, lon + 180)
                east = vector(0, lon + 90)
                target = vector(self.a.lat, self.a.lon)
                p, h = math.radians(pitch), math.radians(yaw)
                axis = [
                    math.sin(p) * (math.cos(h) * n + math.sin(h) * e) - math.cos(p) * u
                    for u, n, e in zip(normal, north, east)
                ]
                delta = [(R + self.a.elevation) * t - (R + alt) * u for t, u in zip(target, normal)]
                dot = sum(d * f for d, f in zip(delta, axis))
                self.assertAlmostEqual(dot / math.hypot(*delta), 1, places=8)

    def test_project_encodings(self):
        for move in SHOTS:
            places = [self.a, self.b] if move == "route" else [self.a]
            shot = Shot(places, move, seconds=6, fps=24, aspect="9:16", hold=0.5)
            doc = build_project(shot, move)
            self.assertEqual(doc["settings"]["duration"], 143)
            self.assertEqual(doc["settings"]["dimensions"], dict(width=1080, height=1920))
            self.assertEqual(doc["playbackManager"]["range"], {"start": 0, "end": 143})
            scene = doc["scenes"][0]
            self.assertEqual(scene["duration"], 143)
            camera = scene["attributes"][0]["attributes"]
            tracks = camera[0]["attributes"] + camera[2]["attributes"][:2]
            self.assertEqual(len(tracks), 5)
            for track in tracks:
                keys = track["keyframes"]
                times = [k["time"] for k in keys]
                self.assertEqual(times, sorted(set(times)))
                self.assertEqual((times[0], times[-1]), (0, 1))
                self.assertTrue(all(0 <= k["value"] <= 1 for k in keys))
                self.assertAlmostEqual(keys[-1]["value"], keys[-2]["value"])
            self.assertAlmostEqual(
                tracks[2]["keyframes"][-1]["value"] / 1.5356706349899208e-8, shot.sample(1)[2]
            )

    def test_inclusive_studio_render_range(self):
        for fps in (24, 25, 30, 50, 60):
            for seconds in (1, 3.75, 10, 120):
                shot = Shot([self.a], seconds=seconds, fps=fps)
                doc = build_project(shot, "timing")
                interval = doc["playbackManager"]["range"]
                self.assertEqual(interval["end"] - interval["start"] + 1, round(seconds * fps))
                self.assertEqual(doc["settings"]["duration"], interval["end"])
                self.assertEqual(doc["scenes"][0]["duration"], interval["end"])

    def test_short_route_across_date_line(self):
        east = Place("E", 12, 179)
        west = Place("W", 12, -179)
        for start, end in [(east, west), (west, east)]:
            shot = Shot([start, end], "route")
            self.assertLess(arc(start, end) * R, 230000)
            self.assertAlmostEqual(abs(between(start, end, 0.5)[1]), 180)
            doc = build_project(shot, "crossing")
            track = doc["scenes"][0]["attributes"][0]["attributes"][0]["attributes"][0]
            low = track["value"]["minValueRange"]
            path = [k["value"] * (180 - low) + low for k in track["keyframes"]]
            self.assertAlmostEqual(abs(path[-1] - path[0]), 2)
            self.assertLess(max(abs(a - b) for a, b in zip(path, path[1:])), 0.1)

    def test_draft_dimensions(self):
        from camera import FORMATS, dimensions

        for aspect, (w, h) in FORMATS.items():
            dw, dh = dimensions(Shot([self.a], aspect=aspect), True)
            self.assertTrue(dw % 2 == dh % 2 == 0)
            self.assertEqual(dw * h, dh * w)

    def test_schedule_and_orbit(self):
        shot = Shot([self.a], approach=5, seconds=9, hold=1, turn=360)
        self.assertAlmostEqual(shot.sample(5 / 9)[2], self.a.elevation + shot.height)
        self.assertEqual(shot.sample(8 / 9), shot.sample(1))
        tracks = shot.tracks()
        self.assertAlmostEqual(tracks[-1][4] - tracks[0][4], 360, places=3)
        a, b, c = self.a, self.b, resolve("Dubai")
        middle = Shot([a, b, c], "route").sample(0.5)
        self.assertAlmostEqual(middle[0], b.lat)
        self.assertAlmostEqual(middle[1], b.lon)

    def test_exact_boundaries_between_regular_samples(self):
        shot = Shot(
            [resolve(name) for name in ("Delhi", "Dubai", "London")],
            move="route",
            seconds=3,
            fps=24,
            hold=0.25,
            height=5000,
        )
        samples = {round(row[0] * 72, 7): row for row in shot.tracks()}
        self.assertAlmostEqual(samples[33][3], 5015)
        self.assertAlmostEqual(samples[66][3], 5015)
        self.assertEqual(samples[66][1:], samples[72][1:])
        fly = Shot([self.a], seconds=9, approach=4.3, hold=0.8)
        times = [row[0] for row in fly.tracks()]
        self.assertIn(4.3 / 9, times)
        self.assertIn(8.2 / 9, times)

    def test_unusable_shots(self):
        for opts in (
            dict(seconds=0),
            dict(tilt=90),
            dict(heading=float("nan")),
            dict(approach=11),
            dict(move="route"),
            dict(hold=10),
        ):
            with self.assertRaises(ValueError):
                Shot([self.a], **opts)
        with self.assertRaises(ValueError):
            Shot([Place("a", 0, 0), Place("b", 0, 180)], "route")
        with self.assertRaises(ValueError):
            resolve("unknown")
        with self.assertRaises(ValueError):
            resolve("Bad@91,0")
        with self.assertRaises(ValueError):
            resolve("Bad@nan,0")

    def test_kml_escaping_and_colour(self):
        shot = Shot([resolve("A & B@-20,45,20"), self.b], "route")
        root = ET.fromstring(overlay(shot, "FF3100"))
        self.assertEqual(root.findtext(".//{*}name"), "A & B")
        self.assertEqual(root.findtext(".//{*}color"), "ff0031FF")
        self.assertEqual(len(root.findall(".//{*}Point")), 2)
        self.assertEqual(len(root.findall(".//{*}LineString")), 1)

    def test_examples_match_generator(self):
        for path in (ROOT / "examples").glob("*/shot.json"):
            obj = json.loads(path.read_text())
            shot = Shot.from_dict(obj["shot"])
            fresh = build_project(shot, path.parent.name)
            saved = json.loads(path.with_name("camera.esp").read_text())
            # Transcendental functions can differ slightly between OS math libraries.
            self.assertEqual(fresh["settings"], saved["settings"])
            for doc in (fresh, saved):
                self.assertEqual(doc["scenes"][0]["duration"] + 1, shot.frames)
                self.assertEqual(
                    doc["playbackManager"]["range"], {"start": 0, "end": shot.frames - 1}
                )

            def camera_keys(doc):
                return doc["scenes"][0]["attributes"][0]["attributes"][0]["attributes"]

            for actual, expected in zip(camera_keys(fresh), camera_keys(saved)):
                self.assertEqual(len(actual["keyframes"]), len(expected["keyframes"]))
                for a, b in zip(actual["keyframes"], expected["keyframes"]):
                    self.assertAlmostEqual(a["value"], b["value"], places=7)
            self.assertEqual(
                ET.fromstring(overlay(shot, obj["color"])).findtext(".//{*}name"),
                ET.parse(path.with_name("overlay.kml")).findtext(".//{*}name"),
            )


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)

    def test_install_and_run_both(self):
        install("both", self.folder)
        for agent in [".claude", ".agents"]:
            skill = self.folder / agent / "skills" / "earth-motion"
            self.assertTrue((skill / "SKILL.md").is_file())
            out = self.folder / (agent + " test")
            cmd = [
                sys.executable,
                str(skill / "scripts" / "earthmotion.py"),
                "build",
                "Paris",
                "--out",
                str(out),
            ]
            subprocess.run(cmd, check=True, capture_output=True)
            self.assertTrue((out / "camera.esp").is_file())
            before = (out / "shot.json").read_bytes()
            self.assertEqual(subprocess.run(cmd, capture_output=True).returncode, 2)
            self.assertEqual(before, (out / "shot.json").read_bytes())
        with self.assertRaises(ValueError):
            install("both", self.folder)
        install("both", self.folder, update=True)
        self.assertTrue(
            list((self.folder / ".agents" / "earth-motion-backups").glob("*/earth-motion/SKILL.md"))
        )

    def test_invalid_image_exports(self):
        shot = Shot([resolve("Dubai")], seconds=1, fps=24)
        for k in range(24):
            (self.folder / f"shot_{k if k != 5 else 50}.jpg").touch()
        with patch("media.encode") as encode:
            with self.assertRaises(ValueError):
                sequence(self.folder, self.folder / "video.mp4", shot)
            encode.assert_not_called()

    def test_natural_sort(self):
        shot = Shot([resolve("Paris")], seconds=1, fps=24)
        for k in range(24):
            (self.folder / f"Shot {k}.jpg").write_bytes(bytes([k]))
        with patch("media.encode") as encode:
            sequence(self.folder, self.folder / "out.mp4", shot)
            self.assertEqual(b"".join(encode.call_args.args[0]), bytes(range(24)))

    @unittest.skipUnless(
        all(importlib.util.find_spec(name) for name in ("cv2", "numpy", "PIL")),
        "Optional map packages not installed",
    )
    def test_real_video_round_trip(self):
        try:
            encoder()
        except ValueError as err:
            self.skipTest(str(err))
        from globe import Globe
        from media import encode

        shot = Shot([resolve("London"), resolve("Paris")], move="route", seconds=1, fps=24)
        globe = Globe(shot, "FF6045", True)
        movie = self.folder / "test.mp4"
        encode(globe.frames(), movie, shot.fps, globe.size)
        verify(movie, shot, globe.size)
        with self.assertRaises(ValueError):
            verify(movie, shot, (1920, 1080))
        image = globe.frame(0.5)
        for i in range(24):
            image.save(self.folder / f"{i}.jpg")
        final = self.folder / "encoded.mp4"
        sequence(self.folder, final, shot)
        verify(final, shot, globe.size)


if __name__ == "__main__":
    unittest.main()
