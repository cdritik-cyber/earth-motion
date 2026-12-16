"""Spherical camera paths. Distances are metres, angles are degrees."""

from dataclasses import asdict, dataclass
from math import atan2, cos, degrees, exp, hypot, isfinite, log, pi, radians, sin, sqrt, tan

R = 6_371_000
FORMATS = {
    "16:9": (1920, 1080),
    "9:16": (1080, 1920),
    "1:1": (1080, 1080),
    "4:5": (1080, 1350),
    "4:3": (1440, 1080),
}
SHOTS = ("fly-orbit", "orbit", "zoom", "pullback", "spiral", "route")


@dataclass(frozen=True)
class Place:
    name: str
    lat: float
    lon: float
    elevation: float = 0

    def __post_init__(self):
        if not self.name.strip() or len(self.name) > 100 or not self.name.isprintable():
            raise ValueError("Use a place label with 1 to 100 printable characters.")
        if not (
            -90 <= self.lat <= 90 and -180 <= self.lon <= 180 and -500 <= self.elevation <= 10000
        ):
            raise ValueError(
                "Use latitude -90..90, longitude -180..180 and elevation -500..10000 m."
            )


def smooth(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def dimensions(shot, draft=False):
    if not draft:
        return FORMATS[shot.aspect]
    if shot.aspect == "4:5":
        # 540x675 has an odd height, which yuv420p encoders cannot use.
        return 544, 680
    return tuple(n // 2 for n in FORMATS[shot.aspect])


def vector(lat, lon):
    p, lng = radians(lat), radians(lon)
    return cos(p) * cos(lng), cos(p) * sin(lng), sin(p)


def coordinates(v):
    x, y, z = v
    return degrees(atan2(z, hypot(x, y))), degrees(atan2(y, x))


def arc(a, b):
    p, q = vector(a.lat, a.lon), vector(b.lat, b.lon)
    chord = sqrt(sum((x - y) ** 2 for x, y in zip(p, q)))
    return 2 * atan2(chord, sqrt(max(0, 4 - chord**2)))


def between(a, b, t):
    angle = arc(a, b)
    if angle < 1e-10:
        return a.lat, a.lon
    if pi - angle < 1e-6:
        raise ValueError("Opposite points need a stop in between to choose the route.")
    u, v = sin((1 - t) * angle), sin(t * angle)
    return coordinates([u * x + v * y for x, y in zip(vector(a.lat, a.lon), vector(b.lat, b.lon))])


def unwrap(angle, previous):
    return previous + (angle - previous + 180) % 360 - 180


def aim(place, height, tilt, heading):
    """Position the camera on a sphere and aim at the subject, accounting for curvature."""
    ground = R + place.elevation
    delta = height * tan(radians(tilt)) / ground
    if delta > 0.6:
        raise ValueError("Use a lower altitude or tilt for this orbit.")
    if delta < 1e-10:
        return place.lat, place.lon, place.elevation + height, heading, 0
    p, lng, h = radians(place.lat), radians(place.lon), radians(heading)
    normal = vector(place.lat, place.lon)
    north = (-sin(p) * cos(lng), -sin(p) * sin(lng), cos(p))
    east = (-sin(lng), cos(lng), 0)
    direction = [cos(h) * n + sin(h) * e for n, e in zip(north, east)]
    lat, lon = coordinates([cos(delta) * n - sin(delta) * d for n, d in zip(normal, direction)])
    cam_lat, cam_lon = radians(lat), radians(lon)
    yaw = degrees(
        atan2(
            sin(lng - cam_lon) * cos(p),
            cos(cam_lat) * sin(p) - sin(cam_lat) * cos(p) * cos(lng - cam_lon),
        )
    )
    pitch = degrees(atan2(ground * sin(delta), height + ground * (1 - cos(delta))))
    return lat, lon, place.elevation + height, yaw, pitch


@dataclass
class Shot:
    places: list[Place]
    move: str = "fly-orbit"
    seconds: float = 10
    fps: int = 30
    aspect: str = "16:9"
    height: float = 1200
    start: float = 15_000_000
    turn: float = 90
    tilt: float = 48
    heading: float = 0
    approach: float | None = None
    hold: float = 0

    def __post_init__(self):
        if (
            self.move not in SHOTS
            or self.aspect not in FORMATS
            or self.fps not in (24, 25, 30, 50, 60)
        ):
            raise ValueError("Unsupported shot, aspect or fps. See build --help.")
        if not 1 <= len(self.places) <= 12:
            raise ValueError("Use one to twelve stops.")
        if (len(self.places) > 1) != (self.move == "route"):
            raise ValueError("Route needs two or more places. Other shots take one.")
        if not (1 <= self.seconds <= 120 and 0 <= self.hold <= self.seconds - 0.5):
            raise ValueError("Use 1 to 120 seconds and leave at least half a second for motion.")
        if self.approach is not None and (
            self.move != "fly-orbit" or not 0 < self.approach < self.seconds - self.hold
        ):
            raise ValueError("Approach must fit inside the moving part of fly-orbit.")
        if not (
            50 <= self.height <= 1_000_000
            and 50 <= self.start <= 50_000_000
            and self.height + min(p.elevation for p in self.places) > 0
        ):
            raise ValueError(
                "Check start and final height in metres. Keep the camera above sea level."
            )
        if not (0 <= self.tilt <= 80 and -720 <= self.turn <= 720 and abs(self.heading) <= 360):
            raise ValueError("Use tilt 0..80, turn -720..720 and heading -360..360.")
        for a, b in zip(self.places, self.places[1:]):
            if arc(a, b) < 1e-8:
                raise ValueError("Remove repeated consecutive stops.")
            between(a, b, 0.5)

    @property
    def frames(self):
        return round(self.seconds * self.fps)

    def progress(self, t):
        return min(1, t * self.seconds / (self.seconds - self.hold))

    def leg(self, t):
        scaled = self.progress(t) * (len(self.places) - 1)
        i = min(int(scaled), len(self.places) - 2)
        return i, smooth(scaled - i)

    def sample(self, t):
        u, a = self.progress(t), self.places[0]
        if self.move == "route":
            i, x = self.leg(t)
            a, b = self.places[i : i + 2]
            lat, lon = between(a, b, x)
            floor = (1 - x) * a.elevation + x * b.elevation
            # Gain altitude before crossing long distances to control apparent speed.
            lift = max(self.height, 0.65 * R * arc(a, b)) - self.height
            return lat, lon, floor + self.height + lift * sin(pi * x), self.heading, 0

        if self.move == "pullback":
            u = 1 - u
        split = self.approach / (self.seconds - self.hold) if self.approach is not None else 0.64
        zoom = smooth(u / split) if self.move == "fly-orbit" else smooth(u)
        height = exp((1 - zoom) * log(self.start) + zoom * log(self.height))
        if self.move == "orbit":
            height = self.height
        if self.move in ("zoom", "pullback"):
            return aim(a, height, 0, self.heading)
        if self.move == "fly-orbit":
            tilt = self.tilt * smooth((u - 0.48 * split) / (0.52 * split))
            rotation = smooth((u - 0.9 * split) / (1 - 0.9 * split))
        else:
            tilt = self.tilt
            rotation = smooth(u)
        # Stay near nadir until the ground is close enough to see the subject.
        tilt = min(tilt, degrees(atan2(self.height * 6, height)))
        return aim(a, height, tilt, self.heading + self.turn * rotation)

    def tracks(self):
        count = min(self.frames, max(24, round(self.seconds * 12), int(abs(self.turn) / 2)))
        # Place exact keys at every timing boundary, even between samples.
        moving = (self.seconds - self.hold) / self.seconds
        required = {0.0, moving, 1.0}
        if self.move == "route":
            legs = len(self.places) - 1
            required.update(moving * j / legs for j in range(1, legs))
        elif self.move == "fly-orbit":
            required.add(self.approach / self.seconds if self.approach else moving * 0.64)
        samples = {
            j / count
            for j in range(count + 1)
            if all(abs(j / count - key) > 1e-9 for key in required)
        }
        rows = []
        for t in sorted(samples | required):
            lat, lon, alt, yaw, pitch = self.sample(t)
            if rows:
                lon = unwrap(lon, rows[-1][1])
                yaw = unwrap(yaw, rows[-1][4])
            if alt <= 0 or not all(map(isfinite, (lon, lat, alt, yaw, pitch))):
                raise ValueError("Invalid camera position. Check elevation and altitude.")
            rows.append((t, lon, lat, alt, yaw, pitch))
        return rows

    def to_dict(self):
        return asdict(self)

    @classmethod
    def from_dict(cls, obj):
        return cls(**{**obj, "places": [Place(**p) for p in obj["places"]]})
