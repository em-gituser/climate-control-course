#!/usr/bin/env python3
"""Draw one bench run as an SVG file with a panel per quantity. Usage: plot.py run.csv run.svg"""
import csv
import sys

WIDTH, PANEL, LEFT, RIGHT, TOP, GAP = 900, 130, 56, 16, 34, 30
BLUE, ORANGE, INK, MUTED, GRID = "#257de0", "#e76624", "#0b0b0b", "#52514e", "#e7e7e7"
PANELS = [
    ("House temperature, C", [("temp_c", "temperature", BLUE)]),
    ("Heater and fan, %", [("heater_pct", "heater", ORANGE), ("fan_pct", "fan", BLUE)]),
    ("Relative humidity, %", [("rh_pct", "humidity", BLUE)]),
    ("Heating loop terms, fraction of full output",
     [("heat_p", "proportional", BLUE), ("heat_i", "integral", ORANGE)]),
    ("Outside temperature, C", [("outside_c", "outside", BLUE)]),
]


def text(x, y, words, colour=MUTED, anchor="start", size=11):
    return (f'<text x="{x:.1f}" y="{y:.1f}" fill="{colour}" font-size="{size}" '
            f'text-anchor="{anchor}">{words}</text>')


def main(source, target):
    with open(source, newline="") as handle:
        rows = list(csv.DictReader(handle))
    stride = max(1, len(rows) // 1200)
    rows = rows[::stride]
    hours = float(rows[-1]["time_s"]) / 3600
    panels = [p for p in PANELS if rows[0][p[1][0][0]] != ""]
    height = TOP + len(panels) * (PANEL + GAP)
    plot = WIDTH - LEFT - RIGHT

    def x(row):
        return LEFT + plot * float(row["time_s"]) / 3600 / hours

    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{height}" '
           f'viewBox="0 0 {WIDTH} {height}" font-family="sans-serif">',
           f'<rect width="{WIDTH}" height="{height}" fill="#ffffff"/>']
    for number, (title, series) in enumerate(panels):
        top = TOP + number * (PANEL + GAP)
        values = [float(row[key]) for key, _, _ in series for row in rows]
        low, high = min(values), max(values)
        if high - low < 1e-9 or (title.startswith("House") and high - low < 2):
            low, high = low - 1, high + 1

        def y(value):
            return top + PANEL - PANEL * (value - low) / (high - low)

        out.append(text(LEFT, top - 8, title, INK, size=12))
        for value in (low, (low + high) / 2, high):
            out.append(f'<line x1="{LEFT}" x2="{WIDTH - RIGHT}" y1="{y(value):.1f}" '
                       f'y2="{y(value):.1f}" stroke="{GRID}"/>')
            out.append(text(LEFT - 6, y(value) + 4, f"{value:.3g}", anchor="end"))
        if title.startswith("House") and low < 24 < high:
            out.append(f'<line x1="{LEFT}" x2="{WIDTH - RIGHT}" y1="{y(24):.1f}" y2="{y(24):.1f}" '
                       f'stroke="{MUTED}" stroke-dasharray="4 4"/>')
            out.append(text(WIDTH - RIGHT, y(24) - 4, "setpoint 24", anchor="end"))
        for index, (key, name, colour) in enumerate(series):
            points = " ".join(f"{x(row):.1f},{y(float(row[key])):.1f}" for row in rows)
            out.append(f'<polyline points="{points}" fill="none" stroke="{colour}" '
                       'stroke-width="2"/>')
            if len(series) > 1:
                at = WIDTH - RIGHT - 110 * (len(series) - index)
                out.append(f'<rect x="{at}" y="{top - 16}" width="10" height="10" '
                           f'fill="{colour}"/>')
                out.append(text(at + 14, top - 7, name))
    for hour in range(int(hours) + 1):
        out.append(text(LEFT + plot * hour / hours, height - 12, f"{hour} h", anchor="middle"))
    out.append("</svg>")
    with open(target, "w") as handle:
        handle.write("\n".join(out))


if __name__ == "__main__":
    main(*sys.argv[1:3])
