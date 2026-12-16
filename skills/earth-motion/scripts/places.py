"""Offline coordinates and optional, explicit name search."""

import json
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from camera import Place

LANDMARKS = {
    "Taj Mahal": (27.17515, 78.04214, 171),
    "Agra": (27.1767, 78.0081, 171),
    "New Delhi": (28.6139, 77.2090, 216),
    "Delhi": (28.6517, 77.2315, 216),
    "Mumbai": (19.0760, 72.8777, 14),
    "Jaipur": (26.9124, 75.7873, 431),
    "Bengaluru": (12.9716, 77.5946, 920),
    "Kolkata": (22.5726, 88.3639, 9),
    "Varanasi": (25.3176, 82.9739, 81),
    "Gateway of India": (18.9220, 72.8347, 8),
    "Mount Everest": (27.9881, 86.9250, 8849),
    "Dubai": (25.2048, 55.2708, 15),
    "Burj Khalifa": (25.1972, 55.2744, 10),
    "Singapore": (1.2903, 103.8519, 15),
    "Tokyo": (35.6812, 139.7671, 8),
    "Seoul": (37.5665, 126.978, 38),
    "Sydney": (-33.8688, 151.2093, 58),
    "Sydney Opera House": (-33.8568, 151.2153, 8),
    "London": (51.5074, -0.1278, 15),
    "Paris": (48.8566, 2.3522, 35),
    "Eiffel Tower": (48.85837, 2.29448, 35),
    "Rome": (41.9028, 12.4964, 21),
    "Cairo": (30.0444, 31.2357, 24),
    "Cape Town": (-33.9249, 18.4241, 25),
    "New York": (40.7128, -74.0060, 10),
    "Statue of Liberty": (40.68925, -74.0445, 5),
    "San Francisco": (37.7749, -122.4194, 16),
    "Golden Gate Bridge": (37.8199, -122.4783, 67),
    "Los Angeles": (34.0522, -118.2437, 93),
    "Rio de Janeiro": (-22.9068, -43.1729, 11),
}


def search(query):
    params = urlencode({"name": query, "count": 5, "language": "en", "format": "json"})
    request = Request(
        "https://geocoding-api.open-meteo.com/v1/search?" + params,
        headers={"User-Agent": "EarthMotion/1.0"},
    )
    with urlopen(request, timeout=12) as response:
        data = json.load(response)
    for row in data.get("results", []):
        label = ", ".join(
            dict.fromkeys(row[key] for key in ("name", "admin1", "country") if row.get(key))
        )
        print(f"{label}@{row['latitude']},{row['longitude']},{row.get('elevation') or 0}")
    if not data.get("results"):
        raise ValueError("No city found. Try a nearby city or provide precise coordinates.")
    print("Source: GeoNames via Open-Meteo (CC BY 4.0). Check the match and elevation.")


def resolve(text):
    text = text.strip()
    for name, xyz in LANDMARKS.items():
        if text.casefold() == name.casefold():
            return Place(name, *xyz)
    name, _, raw = text.rpartition("@")
    try:
        numbers = list(map(float, raw.split(",")))
        if len(numbers) not in (2, 3):
            raise ValueError
    except ValueError:
        raise ValueError(
            f"Unknown location {text!r}. Try the search command or Name@lat,lon,elevation."
        ) from None
    return Place(name or text, *numbers)
