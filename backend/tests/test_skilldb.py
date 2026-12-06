from app.scoring.config import data_dir, load_skills
from app.skilldb import diff, problems


def test_diff_reports_added_removed_renamed_and_changed_skills():
    old = [{"id": 1, "name": "A", "type": "skill"}, {"id": 2, "name": "B", "type": "skill"},
           {"id": 3, "name": "C", "type": "skill"}, {"id": None, "name": "Race X", "type": "race"}]
    new = [{"id": 1, "name": "A", "type": "skill", "requires": [{"style": ["pace-chaser"]}]}, {"id": 2, "name": "B2", "type": "skill"},
           {"id": 4, "name": "D", "type": "skill"}, {"id": None, "name": "Race X", "type": "race"}]
    assert diff(old, new) == {"added": ["D"], "removed": ["C"], "renamed": ["B -> B2"], "changed": ["A"]}


def test_diff_of_identical_lists_is_empty():
    assert not any(diff(load_skills(), load_skills()).values())


def test_problems_finds_skills_our_files_name_that_an_update_removed():
    skills = load_skills()
    trimmed = [e for e in skills if e["name"] != "Nimble Navigator"]
    missing = problems(trimmed, data_dir())["missing"]
    assert any(m.startswith("Nimble Navigator (in ") and "styles/" in m for m in missing)
    assert problems(skills, data_dir())["missing"] == []


def test_problems_lists_new_unique_skills_that_are_not_rated_yet():
    extra = load_skills() + [{"id": 1, "name": "Brand New Unique", "type": "unique"}]
    assert "Brand New Unique" in problems(extra, data_dir())["unrated_uniques"]
