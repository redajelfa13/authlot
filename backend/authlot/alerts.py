"""Fixed rules over the scan log. Each alert says which rule fired and why, in French."""

from math import asin, cos, radians, sin, sqrt

CITIES = {
    "Casablanca": (33.57, -7.59), "Rabat": (34.02, -6.83), "Fès": (34.03, -5.00), "Meknès": (33.90, -5.55),
    "Marrakech": (31.63, -7.99), "Agadir": (30.43, -9.60), "Tanger": (35.76, -5.83), "Oujda": (34.68, -1.91),
}
MAX_KMH = 150
MIN_KM = 30
MAX_SCANS_A_DAY = 5


def kilometres(a: str, b: str) -> float:
    (la1, lo1), (la2, lo2) = (map(radians, CITIES[c]) for c in (a, b))
    h = sin((la2 - la1) / 2) ** 2 + cos(la1) * cos(la2) * sin((lo2 - lo1) / 2) ** 2
    return 2 * 6371 * asin(sqrt(h))


def _delay(hours: float) -> str:
    minutes = round(hours * 60)
    return "en moins d’une minute" if minutes < 1 else f"{minutes} minutes plus tard"


def raise_alert(db, rule: str, serial: str, at: float, explanation: str):
    db.execute(
        "INSERT OR IGNORE INTO alerts (rule, serial, at, explanation) VALUES (?, ?, ?, ?)",
        (rule, serial, at, explanation),
    )


def after_scan(db, serial: str, at: float, city: str | None):
    """Rules that only need the scan log."""
    if city:
        for other in db.execute(
            "SELECT city, at FROM scans WHERE serial = ? AND city IS NOT NULL AND city != ?", (serial, city)
        ):
            km, hours = kilometres(city, other["city"]), abs(at - other["at"]) / 3600
            if km > MIN_KM and hours < km / MAX_KMH:
                raise_alert(
                    db, "deux_villes", serial, at,
                    f"Règle « trajet impossible » : la boîte {serial} a été scannée à {other['city']} puis à {city}, "
                    f"à {km:.0f} km, {_delay(hours)}. Au-delà de {MAX_KMH} km/h, nous supposons deux boîtes.",
                )
    count = db.execute("SELECT COUNT(*) FROM scans WHERE serial = ? AND at > ?", (serial, at - 86400)).fetchone()[0]
    if count > MAX_SCANS_A_DAY:
        raise_alert(
            db, "scans_inhabituels", serial, at,
            f"Règle « trop de vérifications » : la boîte {serial} a été vérifiée {count} fois en 24 heures "
            f"(seuil : {MAX_SCANS_A_DAY}).",
        )
