"""The lot's rosette for printed labels. Same drawing as frontend/src/rosette.js (a test compares them)."""

from math import cos, pi, sin

STEPS = 720


def _line(radius):
    return [(radius(t) * cos(t), radius(t) * sin(t)) for t in (i / STEPS * 2 * pi for i in range(STEPS))]


def rosette(fingerprint: str) -> list[dict]:
    h = bytes.fromhex(fingerprint.removeprefix("0x"))
    assert len(h) == 32, "not a 32-byte hash"
    unit = lambda i: h[i] / 255

    lobes = 5 + h[0] % 9
    depth = 7 + 5 * unit(1)
    turn = unit(2) * (2 * pi / lobes)
    bands = [  # radius, depth, waves, turn
        (66, 7 + 5 * unit(3), lobes * (2 + h[4] % 3), unit(4)),
        (45, 6 + 4 * unit(5), 9 + h[6] % 14, unit(6)),
        (23, 7 + 4 * unit(7), 3 + (h[0] >> 4) % 6, 0),
    ]
    rings = [
        {"width": 0.8 if inset else 3.2,
         "points": _line(lambda t: 86 - inset + depth * sin(lobes * t + turn))}
        for inset in (0, 4)
    ]
    for b, (radius, band_depth, waves, band_turn) in enumerate(bands):
        for k in range(8):
            byte = unit(8 + b * 8 + k)
            phase = (k / 8 + byte / 8 + band_turn) * 2 * pi
            rings.append({"width": 0.45, "points": _line(
                lambda t: radius + band_depth * (0.75 + 0.25 * byte) * sin(waves * t + phase))})
    return rings
