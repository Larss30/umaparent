# UmaParent (unofficial fan tool)

Scores Umamusume parents from inspiration sparks, per Champions Meeting / League of Heroes,
with affinity from G1 wins. Screenshot upload + manual entry share one editable review form.

## Run locally
    cp .env.example .env      # set a real password
    docker compose up --build
    curl localhost:8000/health
    curl localhost:8000/health/db
    open http://localhost:8000  (the web UI)

## Test / lint
    cd backend && pip install -r requirements-dev.txt && ruff check . && pytest
    (the page script is also run by tests/ui_smoke.js when Node is installed)

## Web UI features
Searchable skill fields (datalist over data/skills.json), per-event tiered checklists with
parent/grandparent presence icons, one tier board for skills, stats, aptitudes and green sparks (renamable tiers), tabs per parent/grandparent, white sparks in Skills/Races/Scenario columns, gold highlights,
JSON import/export, and a Skill tiers board (custom weights, stored in the browser, sent as
`custom_weights` when scoring).

## Screenshot reader
`POST /api/read-screenshots` takes 1-8 Inspiration-tab screenshots in scroll order and returns a parent
in the same JSON shape as import/export, with `check: true` on sparks it was unsure about. It runs on the
server with OpenCV and Tesseract (no AI service, no per-image cost). Rows are found by their round icon,
colour gives the spark type, stars are counted by gold pixels, and names are matched to data/skills.json.
Screenshots are read in memory and not stored. Code: backend/app/vision/.

## G1 wins and race affinity
Each Uma block has a G1 wins picker (Junior / Classic / Senior tabs, data in data/races.yaml). Wins can be saved
by name in the browser and loaded into any block later. Race affinity = shared unique G1 wins between the parent
and each grandparent, 3 points each (data/affinity.yaml, community-sourced), added to the affinity number you enter.

## Skill research (Nov 2026)
Style lists in data/styles and the Pisces Cup (CM23) event layer were rebuilt from umareference (CM skill ranks and CM guide),
uma.guide (CM guides, race mechanics), game8 and games.gg. CM ranks map to tiers: essential S, ◎ A, ◯ B, situational C,
take-only-with-spare-SP D, never-take Z. Sources disagree in places (for example Groundwork), so treat the lists as drafts.

## Skill data
`data/skills_source.json` is the game's own skill list (ids, types, owners, style/distance/surface tags) and is the source
of truth. `python -m app.skilldb` (run from backend/) regenerates `data/skills.json`; a test fails if they drift apart.
Green sparks carry their trainee (`owner`, `character`, `outfit`), and the page and screenshot reader use it to fill the
character name. `data/uniques.yaml` rates each unique skill (rank, usable styles, spurt type, per-event overrides).

## Events
Five upcoming events are profiled in data/profiles (researched Nov 2026): CM23 Pisces Cup (Nakayama 2000), CM24 Aries Cup
(Kyoto 3200), CM25 MILE (Tokyo 1600), League of Heroes #1 (Tokyo 2400) and #2 (Nakayama 1200). League of Heroes is a team
event with random weather and ground, so those profiles leave them unset. `race.spurt_start` (corner or straight) drives the
unique-skill tiers; CM24 leaves it unset because the sources disagree.

## Updating the skill list after a game update
1. Replace `data/skills_source.json` with the new export (same format: a list of objects with skill_id, skill_name,
   skill_type, character_owner, race_distance, running_style, surface).
2. Regenerate the database (no app needed; the container mounts data read-only, so run it like this):
       docker run --rm -v "%cd%:/work" -w /work/backend python:3.12-slim sh -c "pip install -q PyYAML==6.0.* && python -m app.skilldb"
3. Read the summary it prints: what was added, removed, renamed or changed, which unique skills are not rated yet, and
   any PROBLEM line (a skill that your style, event or uniques files name but the new list no longer has; fix or remove it).
4. Run the tests, commit, then `docker compose restart api`.
Race and scenario sparks live in `data/skills_extra.json` and unique-skill ratings in `data/uniques.yaml`; both are manual.

## Roadmap
1. Scaffold, Docker Compose, CI  (done)
2. Scoring engine, YAML profiles, rank ladder  <- you are here
3. Frontend, anonymous sessions, login, saved parents
4. Affinity + G1 race-slot picker
5. Screenshot pipeline (classify, parse, dedupe, merge)
6. Deploy behind Cloudflare (Turnstile, rate limits), monitoring, backups

## Planned data model
users, parents (owner, character, outfit, stats, aptitudes),
styles live in data/styles/*.yaml (parent.style picks one)
spark_blocks (parent_id, role = self | grandparent_1 | grandparent_2, character),
sparks (block_id, type = blue|pink|green|white, name, stars),
g1_wins (parent_id, race, year_class, half_month).
