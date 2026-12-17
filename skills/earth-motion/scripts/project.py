"""Earth Studio v17 interchange, following CinematicEarth. See THIRD_PARTY.md."""

import math
import xml.etree.ElementTree as ET

from camera import FORMATS, between

ALT_UNIT = 1.5356706349899208e-8


def leaf(kind, **value):
    return {"type": kind, "value": value}


def group(kind, *children, visible=False):
    obj = {"type": kind, "attributes": list(children)}
    if visible:
        obj["inTimeline"] = True
    return obj


def build_project(shot, name):
    rows = shot.tracks()
    times, lons, lats, altitudes, headings, tilts = zip(*rows)
    # Keep longitude continuous across the date line without values above 180.
    offset = 360 * math.ceil((max(lons) - 180) / 360)
    lons = [lon - offset for lon in lons]

    def channel(kind, values, lo, hi, **props):
        if hi <= lo:
            raise ValueError(f"Invalid {kind} range")
        item = leaf(kind, relative=0, **props)
        keys = [{"time": t, "value": (v - lo) / (hi - lo)} for t, v in zip(times, values)]
        item.update(intimeline=True, keyframes=keys)
        return item

    def position(kind, values, upper):
        low = min(values) - 1e-6
        return channel(kind, values, low, upper, minValueRange=low)

    xyz = group(
        "cameraPositionGroup",
        position("longitude", lons, 180),
        position("latitude", lats, 90),
        channel("altitude", altitudes, 0, 1 / ALT_UNIT, logarithmic=False),
        visible=True,
    )
    low, high = min(headings) - 1, max(headings) + 1
    rot = group(
        "cameraRotationGroup",
        channel("rotationX", headings, low, high, minValueRange=low, maxValueRange=high),
        channel("rotationY", tilts, 0, 180),
        leaf("rotationZ"),
        visible=True,
    )
    poi = group(
        "poi", leaf("longitudePOI"), leaf("latitudePOI"), leaf("altitudePOI", logarithmic=False)
    )
    target = group("cameraTargetEffect", leaf("enabled"), poi, leaf("influence"))
    lens = group("cameraLensGroup", *map(leaf, ("fov", "exposure", "aperture", "minFocusLength")))
    camera = group("cameraGroup", xyz, target, rot, lens, visible=True)
    world = group(
        "environmentGroup",
        group("sunGroup", leaf("sunVisibility"), leaf("worldTime", relative=0.5)),
        group(
            "cloudGroup",
            leaf("cloudVisibility"),
            leaf("cloudopacity"),
            leaf("cloudheight"),
            leaf("clouddate", relative=0.95),
        ),
        group("starsPlanetsGroup", leaf("starsEnabled")),
        group("seawaterGroup", leaf("seawater"), leaf("influence", relative=1)),
        leaf("buildingsEnabled"),
    )
    w, h = FORMATS[shot.aspect]
    # Studio renders both endpoints. A 300-frame shot runs from 0 through 299.
    last_frame = shot.frames - 1
    return {
        "modelVersion": 17,
        "settings": dict(
            name=name,
            frameRate=shot.fps,
            duration=last_frame,
            dimensions=dict(width=w, height=h),
            timeFormat="frames",
        ),
        "playbackManager": {"range": {"start": 0, "end": last_frame}},
        "scenes": [
            dict(
                duration=last_frame,
                attributes=[camera, world],
                animationModel=dict(roving=False, logarithmic=False, groupedPosition=True),
                cameraExport=dict(logarithmic=False, modelVersion=2),
            )
        ],
    }


def overlay(shot, color):
    root = ET.Element("kml", xmlns="http://www.opengis.net/kml/2.2")
    doc = ET.SubElement(root, "Document")
    for place in shot.places:
        mark = ET.SubElement(doc, "Placemark")
        ET.SubElement(mark, "name").text = place.name
        ET.SubElement(
            ET.SubElement(mark, "Point"), "coordinates"
        ).text = f"{place.lon},{place.lat},0"
    for a, b in zip(shot.places, shot.places[1:]):
        mark = ET.SubElement(doc, "Placemark")
        style = ET.SubElement(ET.SubElement(mark, "Style"), "LineStyle")
        ET.SubElement(style, "color").text = "ff" + color[4:] + color[2:4] + color[:2]
        ET.SubElement(style, "width").text = "4"
        line = ET.SubElement(mark, "LineString")
        ET.SubElement(line, "tessellate").text = "1"
        points = [between(a, b, j / 160) for j in range(161)]
        ET.SubElement(line, "coordinates").text = " ".join(
            f"{lon:.7f},{lat:.7f},0" for lat, lon in points
        )
    return ET.tostring(root, encoding="unicode")
