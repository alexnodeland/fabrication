"""The model files the website offers, kept out of git: published as a GitHub release's assets and pinned by
site/models.lock.json.

Builds make them (FreeCAD for the models, Blender for the website's 3D models) on a machine that has those. Git
doesn't hold them, so cloning this repository, which is also a Claude Code plugin marketplace, stays light. The
website's build fetches exactly the pinned files and checks their hashes.

    python3 -I scripts/models_release.py files     # the files the website needs, and whether each is here
    python3 -I scripts/models_release.py check     # the files here are the pinned ones (make check runs this)
    python3 -I scripts/models_release.py publish   # after building: scrub, upload them as a new release, pin it
    python3 -I scripts/models_release.py fetch     # download the pinned files into place and verify them (CI)

Publish needs the GitHub CLI, signed in, and the commit it tags pushed. Fetch needs only curl: the release is public.
"""

import datetime
import hashlib
import json
import pathlib
import subprocess
import sys

import tomllib

ROOT = pathlib.Path(__file__).resolve().parent.parent
LOCK = ROOT / "site" / "models.lock.json"
sys.path.insert(0, str(ROOT / "site"))
import build  # noqa: E402  (site/build.py: the catalog says which files the website offers)


def needed():
    """Repository paths of every file the website needs that a build makes: the downloads (STL, STEP, 3MF) and the
    3D models its viewer loads (site/glb)."""
    cat = build.Catalog()
    paths = set(cat.files())
    for m in cat.models:
        for v in m["variants"]:
            paths.add("site/" + v["glb"])
    return sorted(paths)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def load():
    return json.loads(LOCK.read_text(encoding="utf-8")) if LOCK.exists() else {"release": None, "files": {}}


def asset_names(paths):
    """A release's assets are one flat folder: each file goes up under its own name, which must be unique."""
    names = {}
    for p in paths:
        name = pathlib.PurePosixPath(p).name
        if name in names:
            sys.exit("two files would share the asset name %s: %s and %s" % (name, names[name], p))
        names[name] = p
    return {p: n for n, p in names.items()}


def cmd_files():
    for p in needed():
        print(("here    " if (ROOT / p).is_file() else "MISSING ") + p)


def cmd_check():
    lock = load()
    gone = sorted(p for p in lock["files"] if not (ROOT / p).is_file())
    if gone:  # the catalog reads these, so say so before building it
        sys.exit("not here: %s ... (make models-fetch, or make models)" % ", ".join(gone[:5]))
    bad = []
    want = set(needed())
    if set(lock["files"]) != want:
        bad.append("the lock pins %d files, the website needs %d: missing %s, extra %s" % (
            len(lock["files"]), len(want), sorted(want - set(lock["files"]))[:5], sorted(set(lock["files"]) - want)[:5]))
    for p, e in sorted(lock["files"].items()):
        f = ROOT / p
        if not f.is_file():
            bad.append("not here: %s (make models, or fetch)" % p)
        elif sha256(f) != e["sha256"]:
            bad.append("changed since %s: %s (publish the new build)" % (lock["release"], p))
    if bad:
        print("\n".join(bad), file=sys.stderr)
        sys.exit(1)
    print("models: %d files, as pinned by %s" % (len(lock["files"]), lock["release"]))


def cmd_publish():
    paths = needed()
    missing = [p for p in paths if not (ROOT / p).is_file()]
    if missing:
        sys.exit("build these first: %s" % ", ".join(missing))
    subprocess.run([str(ROOT / "scripts" / "scrub.sh"), *paths], cwd=ROOT, check=True)  # public: no home folders
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    pushed = subprocess.run(["git", "branch", "-r", "--contains", head], cwd=ROOT, capture_output=True, text=True,
                            check=False).stdout
    if not pushed.strip():
        sys.exit("push %s first: the release's tag points at it" % head[:7])
    day = datetime.date.today().strftime("%Y%m%d")
    tags = subprocess.run(["gh", "release", "list", "--limit", "200", "--json", "tagName", "--jq", ".[].tagName"],
                          cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
    n = 1 + sum(t.startswith("models-%s-" % day) for t in tags)
    tag = "models-%s-%d" % (day, n)
    names = asset_names(paths)
    notes = ("The model files the website at %s offers, built from %s. They are build outputs, kept out of git; "
             "site/models.lock.json pins this release." % (build.Catalog().site["url"], head[:7]))
    subprocess.run(["gh", "release", "create", tag, "--target", head, "--title", "Models %s" % tag[7:],
                    "--notes", notes, "--latest=false"], cwd=ROOT, check=True)
    upload = []
    for p in paths:
        link = ROOT / "local" / "release" / names[p]  # upload each file under its asset name
        link.parent.mkdir(parents=True, exist_ok=True)
        link.unlink(missing_ok=True)
        link.symlink_to(ROOT / p)
        upload.append(str(link))
    for i in range(0, len(upload), 20):
        subprocess.run(["gh", "release", "upload", tag, *upload[i:i + 20]], cwd=ROOT, check=True)
    lock = {"release": tag, "commit": head,
            "files": {p: {"asset": names[p], "sha256": sha256(ROOT / p), "size": (ROOT / p).stat().st_size}
                      for p in paths}}
    LOCK.write_text(json.dumps(lock, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print("published %s: %d files; commit site/models.lock.json" % (tag, len(paths)))


def cmd_fetch():
    """Only the lock and the catalog's [site] table: the catalog's models read the very files being fetched."""
    lock = load()
    with open(ROOT / "site" / "catalog.toml", "rb") as f:
        repo = tomllib.load(f)["site"]["repo"]
    for p, e in sorted(lock["files"].items()):
        f = ROOT / p
        if f.is_file() and sha256(f) == e["sha256"]:
            continue
        f.parent.mkdir(parents=True, exist_ok=True)
        url = "https://github.com/%s/releases/download/%s/%s" % (repo, lock["release"], e["asset"])
        subprocess.run(["curl", "-fsSL", "--retry", "3", "-o", str(f), url], check=True)
        if sha256(f) != e["sha256"]:
            sys.exit("%s: the download doesn't match the lock" % p)
    print("fetched %s: %d files" % (lock["release"], len(lock["files"])))


if __name__ == "__main__":
    commands = {"files": cmd_files, "check": cmd_check, "publish": cmd_publish, "fetch": cmd_fetch}
    if len(sys.argv) != 2 or sys.argv[1] not in commands:
        sys.exit(__doc__)
    commands[sys.argv[1]]()
