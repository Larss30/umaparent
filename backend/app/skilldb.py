"""Builds data/skills.json (what the app uses) from data/skills_source.json (the game's own skill list).

    python -m app.skilldb          # rewrite data/skills.json

Every entry keeps the game's skill id. Green sparks are the "Inherited Unique" versions of unique skills, so their id
is the inherited id and `unique_id` is the trainee's own; `owner`, `character` and `outfit` say whose unique it is.
Gold and negative skills are left out because they never appear as sparks. A unique skill with no inherited version in
the game data keeps `id: null` but is still included, so a screenshot that shows it can still be matched.
"""
import json
import re
import sys
from pathlib import Path

import yaml

from .scoring.config import data_dir, norm

STYLES = {"front runner": "front-runner", "pace chaser": "pace-chaser", "late surger": "late-surger", "end closer": "end-closer"}
COURSES = "Tokyo|Nakayama|Hanshin|Kyoto|Chukyo|Sapporo|Hakodate|Fukushima|Niigata|Kokura|Oi|Kawasaki|Funabashi|Morioka"
OWNER = re.compile(r"^\[(.+?)\]\s*(.+)$")


def name_rules(name: str) -> dict:
    """Conditions that the skill's own name states (course, direction, season, weather, ground, distance length)."""
    base = re.sub(r"\s*[◎○]$", "", name)
    for pattern, key, value in (
        (rf"^({COURSES}) Racecourse$", "course", lambda m: m.group(1).lower()),
        (r"^(Right|Left)-Handed$", "direction", lambda m: m.group(1).lower()),
        (r"^(Spring|Summer|Fall|Winter) Runner$", "season", lambda m: m.group(1).lower()),
        (r"^(Sunny|Cloudy|Rainy|Snowy) Days$", "weather", lambda m: m.group(1).lower()),
    ):
        m = re.match(pattern, base)
        if m:
            return {key: [value(m)]}
    if base == "Firm Conditions":
        return {"ground": ["firm"]}
    if base == "Wet Conditions":
        return {"ground": ["wet"]}
    if base == "Standard Distance":
        return {"standard": ["standard"]}
    if base == "Non-Standard Distance":
        return {"standard": ["non-standard"]}
    return {}


def source_block(r: dict) -> dict:
    """Style, distance and surface exactly as the game data tags them (all must match)."""
    block = {}
    if r["running_style"] != "Any":
        block["style"] = sorted(STYLES[s.strip().lower()] for s in r["running_style"].split(","))
    dist = sorted(s.strip().lower() for s in r["race_distance"].split(",")) if r["race_distance"] != "Any" else []
    if dist and len(dist) < 4:
        block["distance"] = dist
    if r["surface"] != "Any":
        block["surface"] = [r["surface"].lower()]
    return block


def build(source: list[dict], extra: list[dict]) -> list[dict]:
    whites: dict[str, dict] = {}
    for r in source:
        if r["skill_type"] != "White" or norm(r["skill_name"]) in whites:
            continue
        entry = {"id": r["skill_id"], "name": r["skill_name"], "type": "skill"}
        block = {**name_rules(r["skill_name"]), **source_block(r)}
        if block:
            entry["requires"] = [block]
        whites[norm(r["skill_name"])] = entry
    out = list(whites.values())
    for x in extra:                                   # race sparks and scenario sparks
        entry = whites.get(norm(x["name"]))
        if entry:
            entry["type"] = x["type"]
        else:
            out.append({"id": None, "name": x["name"], "type": x["type"]})
    inherited = {norm(r["skill_name"]): r for r in source if r["skill_type"] == "Inherited Unique"}
    seen: set[str] = set()
    for r in source:
        k = norm(r["skill_name"])
        if r["skill_type"] != "Unique" or k in seen:
            continue
        seen.add(k)
        m = OWNER.match(r["character_owner"] or "")
        inh = inherited.get(k)                        # the game has no inherited version for some, so their id stays empty
        entry = {"id": inh["skill_id"] if inh else None, "unique_id": r["skill_id"], "name": r["skill_name"], "type": "unique",
                 "owner": r["character_owner"], "character": m.group(2).strip() if m else r["character_owner"],
                 "outfit": m.group(1).strip() if m else None}
        block = source_block(r)
        if block:
            entry["requires"] = [block]
        out.append(entry)
    return sorted(out, key=lambda e: (e["type"], e["name"].lower()))


def load_inputs(folder: Path | None = None) -> tuple[list[dict], list[dict]]:
    folder = folder or data_dir()
    return (json.loads((folder / "skills_source.json").read_text(encoding="utf-8")),
            json.loads((folder / "skills_extra.json").read_text(encoding="utf-8")))


def diff(old: list[dict], new: list[dict]) -> dict:
    """What an update changed. Skills are matched by game id (race and scenario sparks by name)."""
    def key(e):
        return ("id", e["id"]) if e["id"] is not None else ("name", norm(e["name"]))
    o, n = {key(e): e for e in old}, {key(e): e for e in new}
    both = n.keys() & o.keys()
    rest = lambda e: {k: v for k, v in e.items() if k != "name"}          # noqa: E731
    return {"added": sorted(n[k]["name"] for k in n.keys() - o.keys()),
            "removed": sorted(o[k]["name"] for k in o.keys() - n.keys()),
            "renamed": sorted(f"{o[k]['name']} -> {n[k]['name']}" for k in both if o[k]["name"] != n[k]["name"]),
            "changed": sorted(n[k]["name"] for k in both if rest(o[k]) != rest(n[k]))}


def problems(skills: list[dict], folder: Path) -> dict:
    """Things an update can break: skills our own files name that no longer exist, and unique skills nobody has rated."""
    known = {norm(e["name"]) for e in skills}
    wanted: dict[str, tuple[str, list[str]]] = {}                        # normalised name -> (name as written, files)

    def want(name: str, where: str) -> None:
        shown, places = wanted.setdefault(norm(name), (name, []))
        if where not in places:
            places.append(where)

    for kind in ("styles", "profiles"):
        for f in sorted((folder / kind).glob("*.yaml")):
            if not f.name.startswith("_"):
                for names in (yaml.safe_load(f.read_text(encoding="utf-8")).get("tiers") or {}).values():
                    for name in names or []:
                        want(name, f"{kind}/{f.name}")
    rated = set()
    uniques = folder / "uniques.yaml"
    for u in (yaml.safe_load(uniques.read_text(encoding="utf-8")) or []) if uniques.exists() else []:
        want(u["name"], "uniques.yaml")
        rated.add(norm(u["name"]))
    missing = [f"{shown} (in {', '.join(places[:3])}{', ...' if len(places) > 3 else ''})"
               for k, (shown, places) in wanted.items() if k not in known]
    return {"missing": sorted(missing),
            "unrated_uniques": sorted(e["name"] for e in skills if e["type"] == "unique" and norm(e["name"]) not in rated)}


def _show(label: str, items: list[str], limit: int = 12) -> None:
    if items:
        more = f" ... and {len(items) - limit} more" if len(items) > limit else ""
        print(f"{label} ({len(items)}): " + "; ".join(items[:limit]) + more)


def main() -> None:
    folder = data_dir()
    target = folder / "skills.json"
    old = json.loads(target.read_text(encoding="utf-8")) if target.exists() else []
    new = build(*load_inputs(folder))
    target.write_text(json.dumps(new, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"wrote {len(new)} skills to {target}")
    changes = diff(old, new)
    if not any(changes.values()):
        print("no changes from the previous skills.json")
    for label, items in changes.items():
        _show(label, items)
    issues = problems(new, folder)
    _show("new or unrated unique skills (they use the green default until rated in data/uniques.yaml)", issues["unrated_uniques"])
    if issues["missing"]:
        _show("PROBLEM: named in your data files but missing from the skill list; fix the names or remove them", issues["missing"], 30)
        sys.exit(1)


if __name__ == "__main__":
    main()
