#!/usr/bin/env python3
"""
presets/arena.json from source/Presets.h, so Resolume's own preset menu and the
plugin's Preset control cannot disagree.

    tools/arena_presets_table.py           rewrite presets/arena.json
    tools/arena_presets_table.py --check   exit 1 if it is stale (tools/verify.sh)

Orrery is two plugins, the source (SW Orrery) and the effect (SW Orrery
Mask), with one preset table between them. Each row of Presets.h becomes an
Arena preset for both that sets every control the row covers AND the plugin's
own Preset choice to the row's name. Option controls are written by option NAME,
which comes from presets/arena-schema.json (harvested from Arena by
stoatworks-backend/resolume-presets/arena_presets.py). Arena-only presets, which
the plugin's table does not have, live in presets/arena-extra.json under each
plugin's name and are appended as they are.

`keep` is what Presets.h says a preset stays off -- Sync, Phase, Centre, Seed,
Mask Mode and Mix -- plus the audio routing and how much the audio drives,
which belong to the rig, not the look. Shade and Light aren't in the plugin's
table, so an Arena preset puts them back to their defaults: flat shapes.

After this, `arena_presets.py build <repo>` turns arena.json into the XML that
CMake compiles in.
"""
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
PLUGINS = [("SW Orrery", "source", "OY01"), ("SW Orrery Mask", "effect", "OY02")]

# The order of presets::Param, by the names Arena shows.
ORDER = ["Shape", "Count", "Size", "Size Variation", "Stretch", "Roundness", "Outline", "Softness",
         "Path", "Speed", "Spread", "Scatter", "Path Size", "Ratio X", "Ratio Y", "Direction",
         "Grid Columns", "Grid Rows", "Spin", "Spin Phase", "Pulse Size", "Pulse Bright", "Pulse Width",
         "Colour Mode", "Colour", "Colour_Green", "Colour_Blue", "Hue Spread", "Opacity",
         "Background", "Background_Green", "Background_Blue", "Background Alpha", "Blend"]
KEEP = ["Sync", "Phase", "Centre X", "Centre Y", "Seed", "Mask Mode", "Mix",
        "Audio", "Audio Size", "Audio Bright"]


def rows():
    src = (ROOT / "source/Presets.h").read_text()
    src = re.sub(r"/\*.*?\*/", " ", src, flags=re.S)
    src = re.sub(r"//[^\n]*", " ", src)
    enum = re.search(r"enum Param\s*\{(.*?)\};", src, re.S).group(1)
    names = re.findall(r"\bk[A-Z]\w*", enum)
    if len(names) != len(ORDER) + 1:  # + kParamCount
        sys.exit(f"presets::Param has {len(names) - 1} entries and ORDER {len(ORDER)}: update ORDER")
    table = src[src.index("kPresets[]"):]
    out = []
    for m in re.finditer(r'\{\s*"([^"]+)",\s*\{(.*?)\}\s*\}', table, re.S):
        vals = [float(x.rstrip("f")) for x in re.findall(r"-?\d*\.?\d+f?", m.group(2))]
        if len(vals) != len(ORDER):
            sys.exit(f"{m.group(1)}: {len(vals)} values, expected {len(ORDER)}")
        out.append((m.group(1), vals))
    return out


def build():
    schema = json.loads((ROOT / "presets/arena-schema.json").read_text())
    extra = json.loads((ROOT / "presets/arena-extra.json").read_text())
    table = rows()
    out = {}
    for display, kind, uid in PLUGINS:
        by_name = {p["name"]: p for p in schema[display]["params"]}
        presets = []
        for name, vals in table:
            params = {}
            for n, v in zip(ORDER, vals):
                p = by_name[n]
                if p["type"] == "choice":
                    params[n] = p["options"][int(v)]
                elif p["type"] == "bool":
                    params[n] = bool(v)
                else:
                    params[n] = v
            params["Preset"] = name
            presets.append({"name": name.replace(",", ""), "params": params})
        listed = [p["params"]["Preset"] for p in presets]
        if listed != by_name["Preset"]["options"][1:]:
            sys.exit(f"{display}: Presets.h rows {listed} do not match the Preset choice Arena listed "
                     f"{by_name['Preset']['options'][1:]}: re-harvest the schema")
        presets += extra.get(display, [])
        out[display] = {"kind": kind, "uid": uid, "keep": KEEP, "presets": presets}
    return json.dumps(out, indent=2) + "\n"


def main():
    want = build()
    path = ROOT / "presets/arena.json"
    if "--check" in sys.argv[1:]:
        if path.read_text() != want:
            print("presets/arena.json is stale against source/Presets.h: run tools/arena_presets_table.py, "
                  "then arena_presets.py build")
            return 1
        print("   presets/arena.json agrees with source/Presets.h")
        return 0
    path.write_text(want)
    print(f"wrote {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
