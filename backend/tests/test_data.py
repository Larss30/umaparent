import os
import shutil
import tempfile
from pathlib import Path

import pytest

from app.scoring import config
from app.scoring.config import load_profiles, load_skills, load_styles, norm


def test_skill_names_are_unique_and_typed():
    skills = load_skills()
    names = [norm(s["name"]) for s in skills]
    assert len(names) == len(set(names))
    assert {s["type"] for s in skills} <= {"skill", "unique", "race", "scenario"}


def test_every_checklist_skill_exists_in_the_database():
    known = {norm(s["name"]) for s in load_skills()}
    lists = [s["tiers"] for s in load_styles().values()]
    lists += [p.get("tiers") or {} for p in load_profiles().values()]
    missing = {n for tiers in lists for names in tiers.values() for n in names if norm(n) not in known}
    assert not missing, f"not in data/skills.json: {sorted(missing)}"


def test_two_files_with_the_same_profile_or_style_id_are_rejected_clearly():
    tmp, old = Path(tempfile.mkdtemp()), os.environ.get("DATA_DIR")
    try:
        shutil.copytree(config.data_dir(), tmp / "data")
        os.environ["DATA_DIR"] = str(tmp / "data")
        shutil.copy(tmp / "data" / "profiles" / "cm25-mile.yaml", tmp / "data" / "profiles" / "stale-copy.yaml")
        shutil.copy(tmp / "data" / "styles" / "pace-chaser.yaml", tmp / "data" / "styles" / "stale-copy.yaml")
        config.load_profiles.cache_clear()
        with pytest.raises(ValueError, match="stale-copy.yaml"):
            config.load_profiles()
        config.load_styles.cache_clear()
        with pytest.raises(ValueError, match="stale-copy.yaml"):
            config.load_styles()
    finally:
        if old is None:
            os.environ.pop("DATA_DIR", None)
        else:
            os.environ["DATA_DIR"] = old
        config.load_profiles.cache_clear()
        config.load_styles.cache_clear()
        shutil.rmtree(tmp, ignore_errors=True)
