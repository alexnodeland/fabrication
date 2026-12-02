"""Check every plugin's skills and manifests, beyond what `claude plugin validate` checks.

    python3 -I scripts/check_skills.py

For each plugins/<plugin>/skills/<skill>/SKILL.md:
- YAML frontmatter with `name` equal to the folder and a `description` of 20-1024 characters;
- a body, at most MAX_LINES lines (longer material belongs in the skill's references/);
- every relative file it links or names under references/, templates/ or scripts/ exists;
- every skill it names as "`x` skill" or "skill `x`" exists.

Every plugin's version matches its entry in the marketplace, and a marketplace of one plugin carries that
plugin's version as its own. Exits 1 on any problem, listing them all.
"""

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAX_LINES = 200
NAME = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


def frontmatter(text):
    if not text.startswith("---\n"):
        return None, text
    end = text.find("\n---\n", 4)
    if end < 0:
        return None, text
    fields = {}
    for line in text[4:end].splitlines():
        if ":" in line and not line.startswith((" ", "\t")):
            key, _, value = line.partition(":")
            fields[key.strip()] = value.strip().strip("\"'")
    return fields, text[end + 5 :]


def check_skill(skill_dir, all_skills, problems):
    rel = skill_dir.relative_to(ROOT)
    path = skill_dir / "SKILL.md"
    if not path.is_file():
        problems.append(f"{rel}: no SKILL.md")
        return
    fields, body = frontmatter(path.read_text())
    if fields is None:
        problems.append(f"{rel}/SKILL.md: no frontmatter")
        return
    if fields.get("name") != skill_dir.name:
        problems.append(f"{rel}/SKILL.md: name {fields.get('name')!r} is not the folder name {skill_dir.name!r}")
    if not NAME.match(skill_dir.name):
        problems.append(f"{rel}: the folder name is not kebab-case")
    description = fields.get("description", "")
    if not 20 <= len(description) <= 1024:
        problems.append(f"{rel}/SKILL.md: description is {len(description)} characters (20-1024)")
    lines = body.strip().splitlines()
    if not lines:
        problems.append(f"{rel}/SKILL.md: empty body")
    if len(lines) > MAX_LINES:
        problems.append(f"{rel}/SKILL.md: {len(lines)} lines (at most {MAX_LINES}; move detail to references/)")
    for ref in re.findall(r"(?<![\w/.-])((?:references|templates|scripts)/[\w./-]+)", body):
        ref = ref.rstrip(".,)")
        if not (skill_dir / ref).exists() and not (skill_dir.parent.parent / ref).exists():
            problems.append(f"{rel}/SKILL.md: refers to {ref}, which does not exist")
    for name in set(re.findall(r"`([a-z0-9]+(?:-[a-z0-9]+)+)`", body)):
        if name.endswith(("-skill",)) or name in all_skills:
            continue
        if re.search(rf"`{re.escape(name)}`\s+skill|skill\s+`{re.escape(name)}`", body) and name not in all_skills:
            problems.append(f"{rel}/SKILL.md: names the skill `{name}`, which does not exist")


def main():
    problems = []
    marketplace = json.loads((ROOT / ".claude-plugin" / "marketplace.json").read_text())
    listed = {p["name"]: p for p in marketplace["plugins"]}
    for plugin_dir in sorted((ROOT / "plugins").iterdir()):
        if not plugin_dir.is_dir():
            continue
        manifest = json.loads((plugin_dir / ".claude-plugin" / "plugin.json").read_text())
        entry = listed.get(manifest["name"])
        if entry is None:
            problems.append(f"{plugin_dir.name}: not listed in the marketplace")
        elif entry.get("version") != manifest.get("version"):
            problems.append(f"{plugin_dir.name}: version {manifest.get('version')} but the marketplace lists {entry.get('version')}")
        skills = sorted(d for d in (plugin_dir / "skills").iterdir() if d.is_dir()) if (plugin_dir / "skills").is_dir() else []
        names = {d.name for d in skills}
        for skill_dir in skills:
            check_skill(skill_dir, names, problems)
        print(f"{plugin_dir.name}: {len(skills)} skills")
    if len(listed) == 1 and marketplace.get("version") != next(iter(listed.values())).get("version"):
        problems.append(
            f"marketplace: version {marketplace.get('version')} but its one plugin is "
            f"{next(iter(listed.values())).get('version')}"
        )
    for p in problems:
        print(f"  ✘ {p}")
    print("skills: all good" if not problems else f"skills: {len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
