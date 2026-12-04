import json

from app.scoring.config import data_dir, load_profiles, load_skills, load_styles, load_tiers, load_uniques, norm
from app.scoring.engine import apply_style, checklists, score_all, unique_tier
from app.scoring.models import Parent, Spark, SparkBlock
from app.skilldb import build, load_inputs

ARIES, GENERIC = load_profiles()["pisces-cup"], load_profiles()["generic"]
BY_NAME = {norm(u["name"]): u for u in load_uniques()}


def entry(name):
    return BY_NAME[norm(name)]


def styled(style_id):
    return apply_style(ARIES, load_styles()[style_id])


def green_score(name, style=None):
    p = Parent("t", [SparkBlock("self", [Spark("green", name, 2)])], style=style)
    return score_all(p)["events"][0]["categories"]["green"]


def test_skills_json_is_built_from_the_game_source():
    built = json.loads(json.dumps(build(*load_inputs()), ensure_ascii=False))
    assert built == json.loads((data_dir() / "skills.json").read_text(encoding="utf-8"))


def test_every_skill_with_an_id_has_a_unique_one():
    ids = [s["id"] for s in load_skills() if s["id"] is not None]
    assert len(ids) == len(set(ids)) and len(ids) > 400


def test_unique_skills_know_their_trainee():
    uniques = [s for s in load_skills() if s["type"] == "unique"]
    assert len(uniques) == 134 and all(u["character"] and u["owner"] and u["unique_id"] for u in uniques)
    by = {u["name"]: u for u in uniques}
    assert by["Now We're Cruisin'!"]["character"] == "Inari One" and by["Now We're Cruisin'!"]["outfit"] == "Edomurasaki"
    assert by["KEEP IT REAL."]["character"] == "Gold City"
    assert by["Victoria por plancha \u2606"]["character"] == "El Condor Pasa"


def test_unique_tier_data_is_consistent():
    known = {s["name"] for s in load_skills() if s["type"] == "unique"}
    styles, profiles, tiers = set(load_styles()), set(load_profiles()), set(load_tiers())
    for u in load_uniques():
        assert u["name"] in known and u["rank"] in tiers, u["name"]
        assert set(u.get("styles", [])) <= styles and u.get("spurt", "corner") in ("corner", "straight")
        assert set(u.get("events", {})) <= profiles and set(u.get("events", {}).values()) <= tiers


def test_a_style_restricted_unique_is_zero_for_the_other_styles():
    teio = entry("Sky-High Teio Step")
    assert unique_tier(teio, styled("front-runner")) == "Z"
    assert unique_tier(teio, styled("pace-chaser")) == "A" and unique_tier(teio, ARIES) == "A"


def test_wrong_kind_of_track_drops_a_unique_two_tiers():
    hug = entry("Give Mummy a Hug \u2661")                  # wants the spurt to start on a straight
    assert unique_tier(hug, GENERIC) == "B" and unique_tier(hug, ARIES) == "D"


def test_event_overrides_apply_per_track_and_still_respect_style():
    assert unique_tier(entry("Festive Miracle"), ARIES) == "Z" and unique_tier(entry("Festive Miracle"), GENERIC) == "B"
    angling = entry("Angling and Scheming")
    assert unique_tier(angling, styled("front-runner")) == "S" and unique_tier(angling, styled("late-surger")) == "Z"


def test_scoring_uses_the_unique_tiers():
    assert green_score("Angling and Scheming", "front-runner") > 50
    assert green_score("Sky-High Teio Step", "front-runner") == 0
    assert green_score("KEEP IT REAL.") == 0                                   # rated never-take
    assert green_score("Now We're Cruisin'!") == 30.0                           # not listed: the 0.3 default


def test_unique_skills_appear_on_the_board_in_their_tier():
    fr = checklists("front-runner")["pisces-cup"]["tiers"]
    assert "Angling and Scheming" in fr["S"] and "Sky-High Teio Step" in fr["Z"]
    assert "Sky-High Teio Step" in checklists("pace-chaser")["pisces-cup"]["tiers"]["A"]
    assert "Festive Miracle" in checklists(None)["pisces-cup"]["tiers"]["Z"]


def test_an_explicit_style_or_event_tier_beats_the_derived_one():
    p = Parent("t", [SparkBlock("self", [Spark("green", "Sky-High Teio Step", 2)])], style="pace-chaser",
               context_weights={"pisces-cup": {"Sky-High Teio Step": 1.0}})
    assert score_all(p)["events"][0]["categories"]["green"] == 100.0
