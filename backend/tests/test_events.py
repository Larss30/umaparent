from app.scoring.config import load_profiles, load_styles, load_uniques, norm
from app.scoring.engine import apply_style, checklists, score_all, unique_tier
from app.scoring.models import Parent, Spark, SparkBlock

P = load_profiles()
U = {norm(u["name"]): u for u in load_uniques()}
ORDER = ["pisces-cup", "aries-cup", "cm25-mile", "loh1", "loh2"]
#            course     meters category  direction spurt start
EXPECT = {"pisces-cup": ("Nakayama", 2000, "medium", "right", "corner"), "aries-cup": ("Kyoto", 3200, "long", "right", None),
          "cm25-mile": ("Tokyo", 1600, "mile", "left", "straight"), "loh1": ("Tokyo", 2400, "medium", "left", "straight"),
          "loh2": ("Nakayama", 1200, "sprint", "right", "straight")}


def tier(unique, event, style="front-runner"):
    return unique_tier(U[norm(unique)], apply_style(P[event], load_styles()[style]))


def test_the_five_upcoming_events_have_the_researched_conditions():
    for ident, (course, meters, category, direction, spurt) in EXPECT.items():
        race = P[ident]["race"]
        assert (race["course"], race["distance_m"], race["category"], race["direction"], race.get("spurt_start")) == \
               (course, meters, category, direction, spurt), ident
        assert race["surface"] == "turf" and P[ident]["status"] == "researched-draft"


def test_events_come_out_in_schedule_order():
    out = score_all(Parent("t", [SparkBlock("self")]))
    assert [e["profile"] for e in out["events"]] == ORDER
    assert list(checklists()) == ["generic"] + ORDER


def test_champions_meetings_fix_the_weather_but_league_of_heroes_leaves_it_random():
    for ident in ("pisces-cup", "aries-cup"):
        assert {"season", "weather", "ground"} <= set(P[ident]["race"])
    for ident in ("loh1", "loh2"):
        assert not {"weather", "ground"} & set(P[ident]["race"])
    assert "Sunny Days \u25cb" in checklists()["loh1"]["tiers"]["D"]


def test_stat_priorities_follow_the_distance():
    blue = lambda ident: {t: set(v) for t, v in P[ident]["blue_tiers"].items()}  # noqa: E731
    assert "Stamina" in blue("aries-cup")["S"]                      # 3200 m is a stamina race
    assert blue("cm25-mile")["S"] == {"Speed", "Power"} and "Stamina" not in blue("cm25-mile")["S"]
    assert "Stamina" in blue("loh2")["C"]                           # a sprint needs very little


def test_corner_uniques_drop_on_the_straight_spurt_tracks_and_straight_ones_rise():
    assert tier("Angling and Scheming", "pisces-cup") == "S"
    assert tier("Angling and Scheming", "cm25-mile") == "C"         # corner skill, straight track: two tiers down
    assert tier("Victoria por plancha \u2606", "cm25-mile") == "S"
    assert tier("Victoria por plancha \u2606", "pisces-cup") == "C"


def test_pisces_cup_favours_the_corner_uniques_for_late_surgers_and_end_closers():
    for style in ("late-surger", "end-closer"):
        assert tier("Moving Past, and Beyond", "pisces-cup", style) == "S" and tier("Let's Pump Some Iron!", "pisces-cup", style) == "S"
    assert tier("Moving Past, and Beyond", "pisces-cup", "front-runner") == "Z"
    assert tier("Triumphant Pulse", "pisces-cup", "front-runner") == "A"       # works for every style on this track


def test_every_event_scores_and_wrong_direction_skills_are_zeroed():
    sparks = [Spark("white", "Left-Handed \u25cb", 2, "skill"), Spark("white", "Right-Handed \u25cb", 2, "skill")]
    out = score_all(Parent("t", [SparkBlock("self", sparks)]))
    by = {e["profile"]: {b["name"] for b in e["blocked"]} for e in out["events"]}
    assert by["cm25-mile"] == {"Right-Handed \u25cb"} and by["loh2"] == {"Left-Handed \u25cb"} and by["aries-cup"] == {"Left-Handed \u25cb"}
