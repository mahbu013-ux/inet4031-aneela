#!/usr/bin/env python3
"""Generate the synthetic logistics incident dataset described in DATA.md.

Writes data/generated.csv. Uses only the standard library and a fixed seed, so the
output is byte-for-byte identical on every run and every machine.

Usage: python3 scripts/generate.py
"""

import csv
import math
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

SEED = 4031
START = datetime(2026, 7, 10, tzinfo=timezone.utc)   # first day, inclusive
DAYS = 150                                             # through 2026-12-06
SNAPSHOT = START + timedelta(days=DAYS)                # 2026-12-07 00:00 UTC: "now"
WEEKDAY_BASE = 85          # expected incidents on a weekday in week 0
WEEKEND_FACTOR = 0.35      # weekend days get 35% of a weekday's volume
WEEKLY_GROWTH = 0.01       # 1% more incidents each week, compounded
FORGOTTEN_SHARE = 0.01     # incidents that never get closed

OUT = Path(__file__).resolve().parent.parent / "data" / "generated.csv"

# Relative incident volume by hour of day (UTC is treated as local warehouse time).
HOUR_WEIGHTS = [
    0.3, 0.2, 0.2, 0.2, 0.3, 0.8,      # 00-05: night shift, quiet
    2.0, 4.5, 5.0, 4.5, 3.5, 3.0,      # 06-11: shift start peak
    2.8, 3.8, 4.0, 3.2, 2.5, 2.0,      # 12-17: afternoon bump
    1.4, 1.0, 0.8, 0.6, 0.5, 0.4,      # 18-23: tapering off
]

# category: (share of incidents, median resolution hours, lognormal sigma, titles, description templates)
CATEGORIES = {
    "scanners_handhelds": (0.30, 6.0, 1.0, [
        "Handheld scanner will not read barcodes",
        "Scanner battery drains before end of shift",
        "Handheld stuck on boot screen",
        "Scanner cradle not charging",
        "Handheld cannot connect to WMS",
        "Cracked screen on handheld",
        "Scanner trigger unresponsive",
        "Handheld clock out of sync",
    ], [
        "Device {dev} at {site} {symptom}. Picking on aisle {aisle} is slowed down.",
        "{site}: handheld {dev} {symptom}. A spare was issued for now.",
    ]),
    "dispatch_app": (0.22, 10.0, 1.1, [
        "Dispatch app crashes when opening route",
        "Route {route} not showing stops",
        "Proof-of-delivery photo will not upload",
        "Driver app shows wrong delivery window",
        "Dispatch board not refreshing",
        "Cannot reassign load in dispatch app",
        "Signature capture fails on delivery",
        "ETA calculation wrong for route",
    ], [
        "Route {route} out of {site}: the dispatch app {symptom}.",
        "Dispatcher at {site} reports the app {symptom} for route {route}.",
    ]),
    "printers_labels": (0.20, 4.0, 0.9, [
        "Label printer jams on every roll",
        "Shipping labels print blank",
        "Barcode on labels too faint to scan",
        "Printer offline in packing area",
        "Labels printing misaligned",
        "Packing slip printer out of toner",
        "Wrong label size selected by default",
        "Printer queue stuck",
    ], [
        "Printer {dev} at {site} packing line {aisle} {symptom}.",
        "{site}: labels from {dev} {symptom}. Orders are piling up at pack-out.",
    ]),
    "logins_access": (0.16, 1.5, 0.8, [
        "Account locked out after password change",
        "Cannot log in to WMS",
        "MFA prompt not arriving",
        "New starter needs access to dispatch app",
        "Password reset request",
        "Badge does not open dock door",
        "Access removed by mistake",
        "Shared terminal login expired",
    ], [
        "User at {site} {symptom}. Shift lead confirmed identity.",
        "{site}: shift lead reports a user {symptom} on terminal {dev}.",
    ]),
    "network": (0.12, 18.0, 1.2, [
        "Wi-Fi drops in the far end of the warehouse",
        "Dock door access point down",
        "Slow network at site",
        "VPN tunnel to site flapping",
        "No connectivity in yard office",
        "Switch port dead in packing area",
        "Intermittent packet loss to WMS",
        "Guest network reachable from scanners",
    ], [
        "{site}: network {symptom} around aisle {aisle}. Handhelds keep dropping.",
        "Connectivity at {site} {symptom}. Affects scanners and printers nearby.",
    ]),
}

SYMPTOMS = {
    "scanners_handhelds": ["fails to scan", "keeps rebooting", "drops Wi-Fi", "freezes mid-pick"],
    "dispatch_app": ["crashes on open", "hangs on sync", "shows stale data", "rejects the update"],
    "printers_labels": ["jams repeatedly", "prints blank", "prints misaligned", "is offline"],
    "logins_access": ["is locked out", "cannot pass MFA", "has no access", "has an expired password"],
    "network": ["is intermittent", "is down", "is very slow", "keeps dropping"],
}

SITES = [f"DC-{n:02d}" for n in range(1, 9)]


def poisson(rng, lam):
    """Knuth's method. Fine for the small means used here."""
    limit, k, p = math.exp(-lam), 0, 1.0
    while True:
        p *= rng.random()
        if p <= limit:
            return k
        k += 1


def fill(template, rng, category):
    return template.format(
        site=rng.choice(SITES),
        dev=f"{'HH' if category == 'scanners_handhelds' else 'PR' if category == 'printers_labels' else 'TM'}-{rng.randint(1000, 9999)}",
        route=f"R-{rng.randint(100, 399)}",
        aisle=rng.randint(1, 40),
        symptom=rng.choice(SYMPTOMS[category]),
    )


def main():
    rng = random.Random(SEED)
    names = list(CATEGORIES)
    shares = [CATEGORIES[c][0] for c in names]
    rows = []

    for day in range(DAYS):
        date = START + timedelta(days=day)
        expected = WEEKDAY_BASE * (1 + WEEKLY_GROWTH) ** (day / 7)
        if date.weekday() >= 5:
            expected *= WEEKEND_FACTOR
        for _ in range(poisson(rng, expected)):
            hour = rng.choices(range(24), weights=HOUR_WEIGHTS)[0]
            created = date + timedelta(hours=hour, seconds=rng.randrange(3600))
            category = rng.choices(names, weights=shares)[0]
            _, median_h, sigma, titles, templates = CATEGORIES[category]
            hours = rng.lognormvariate(math.log(median_h), sigma)
            resolved = (created + timedelta(hours=max(hours, 5 / 60))).replace(microsecond=0)  # at least 5 min

            if rng.random() >= FORGOTTEN_SHARE and resolved <= SNAPSHOT:
                status, resolved_at = "closed", resolved.isoformat()
            else:
                age_h = (SNAPSHOT - created).total_seconds() / 3600
                status = "in_progress" if age_h > 2 and rng.random() < 0.6 else "open"
                resolved_at = ""

            title = rng.choice(titles).replace("{route}", f"R-{rng.randint(100, 399)}")
            rows.append([title, category, status, fill(rng.choice(templates), rng, category),
                         created.isoformat(), resolved_at])

    rows.sort(key=lambda r: r[4])   # chronological, so database ids follow time
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["title", "category", "status", "description", "created_at", "resolved_at"])
        writer.writerows(rows)
    print(f"wrote {len(rows)} rows to {OUT}")


if __name__ == "__main__":
    main()
