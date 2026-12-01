"""Is this Claude Code session's bambu-studio MCP server older than the newest bambu-studio-mcp?

    python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/bambu_studio_mcp_update.py"            # report
    python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/bambu_studio_mcp_update.py" --prepare  # and fetch the new version

Run it from a Claude Code session (through its shell tool): it looks only at that session's server, the
process its `claude` process started. `/reload-plugins` doesn't restart a server that is running, and a server
started through npx keeps the version it started with, even after npx's cache holds a newer one.

A server from npx is outdated when it started before the newest version on npm was published, or when the
version npx installed for it is older. A server from a local build (the plugin's bambu_studio_mcp_dir option)
is outdated when the build changed after it started.

Only the person can restart the server: in Claude Code, /mcp, then plugin:fabrication:bambu-studio, then
Reconnect. Nothing run inside a session can (checked 2026-12-01: stopping the server's process only takes the
bambu_* tools away until the person reconnects, and asking for its tools again doesn't bring it back), so this
never stops it. --prepare has npx fetch the new version first, so the reconnect starts it at once (right after
a release npm's CDN can answer "no matching version" for a minute or so; it retries). After the reconnect,
run this again: it should say "current".

Exit status: 0 current, 1 outdated or a failure, 2 no server to look at.
Standard library only.
"""

import argparse
import datetime
import json
import os
import re
import subprocess
import sys
import time
from typing import NoReturn

PACKAGE = "bambu-studio-mcp"
PS_LINE = re.compile(r"^\s*(\d+)\s+(\d+)\s+(\w{3} \w{3}\s+\d+ \d\d:\d\d:\d\d \d{4})\s+(.*)$")
CLAUDE = re.compile(r"(^|/)claude(\s|$)")
NPX_SERVER = re.compile(r"\b(?:npm exec|npx)\b.*?\b(" + PACKAGE + r"@\S+)\s+serve\b")
LOCAL_SERVER = re.compile(r"^\S*node\s+(\S+)/dist/bin\.js\s+serve\b")
NPX_BIN = re.compile(r"(\S+/_npx/[0-9a-f]+)/node_modules/\.bin/" + PACKAGE + r"\b")


def die(msg: str, code: int = 1) -> NoReturn:
    print("bambu_studio_mcp_update: " + msg, file=sys.stderr)
    sys.exit(code)


def processes():
    """{pid: {"ppid", "start" (epoch seconds), "command"}} for every process, from ps."""
    env = {**os.environ, "LC_ALL": "C"}
    out = subprocess.run(["ps", "-Ao", "pid=,ppid=,lstart=,command="], capture_output=True, text=True, check=True,
                         env=env).stdout
    procs = {}
    for line in out.splitlines():
        m = PS_LINE.match(line)
        if m:
            start = time.mktime(time.strptime(" ".join(m.group(3).split()), "%a %b %d %H:%M:%S %Y"))
            procs[int(m.group(1))] = {"ppid": int(m.group(2)), "start": start, "command": m.group(4)}
    return procs


def session(procs, pid):
    """The nearest ancestor of pid that is a Claude Code process, or None."""
    seen = set()
    while pid in procs and pid not in seen:
        seen.add(pid)
        if CLAUDE.search(procs[pid]["command"]):
            return pid
        pid = procs[pid]["ppid"]
    return None


def descendants(procs, pid):
    kids = [p for p, d in procs.items() if d["ppid"] == pid]
    out = list(kids)
    for k in kids:
        out += descendants(procs, k)
    return out


def servers(procs, claude):
    """The bambu-studio-mcp servers the Claude Code process started, as dicts."""
    found = []
    for pid, d in procs.items():
        if d["ppid"] != claude:
            continue
        m = NPX_SERVER.search(d["command"])
        if m:
            found.append({"pid": pid, "kind": "npx", "spec": m.group(1), "start": d["start"],
                          "tree": descendants(procs, pid)})
            continue
        m = LOCAL_SERVER.match(d["command"])
        if m and package_name(m.group(1)) == PACKAGE:
            found.append({"pid": pid, "kind": "local", "dir": m.group(1), "start": d["start"],
                          "tree": descendants(procs, pid)})
    return found


def package_name(folder):
    try:
        with open(os.path.join(folder, "package.json"), encoding="utf-8") as f:
            return json.load(f).get("name")
    except (OSError, ValueError):
        return None


def installed_version(procs, server):
    """The version npx installed for this server, read from its npx folder (None if not found)."""
    for pid in server["tree"]:
        m = NPX_BIN.search(procs[pid]["command"])
        if m:
            path = os.path.join(m.group(1), "node_modules", PACKAGE, "package.json")
            try:
                with open(path, encoding="utf-8") as f:
                    return json.load(f).get("version")
            except (OSError, ValueError):
                return None
    return None


def newest():
    """(version, publish time as epoch seconds) of the package's latest dist-tag on npm."""
    try:
        out = subprocess.run(["npm", "view", PACKAGE, "dist-tags.latest", "time", "--json"], capture_output=True,
                             text=True, check=True, timeout=60).stdout
        d = json.loads(out)
        version = d["dist-tags.latest"]
        published = datetime.datetime.fromisoformat(d["time"][version].replace("Z", "+00:00")).timestamp()
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError) as e:
        die("cannot read %s from npm (%s); offline?" % (PACKAGE, e))
    return version, published


def build_time(folder):
    """The newest modification time of the build and the JXA scripts in a local checkout."""
    latest = 0.0
    for sub in ("dist", "jxa"):
        for root, _, names in os.walk(os.path.join(folder, sub)):
            for n in names:
                if n.endswith(".js"):
                    latest = max(latest, os.path.getmtime(os.path.join(root, n)))
    return latest


def stamp(t):
    return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(t))


def judge(procs, server, latest=None):
    """(outdated, reason) for one server."""
    if server["kind"] == "local":
        built = build_time(server["dir"])
        if built > server["start"]:
            return True, "the build at %s changed at %s, after the server started" % (server["dir"], stamp(built))
        return False, "the build at %s hasn't changed since it started" % server["dir"]
    assert latest is not None, "npm's newest version is read for every npx server"
    version, published = latest
    have = installed_version(procs, server)
    if have is not None and have != version:
        return True, "it runs %s; npm's newest is %s" % (have, version)
    if server["start"] < published:
        return True, "it started before %s was published (%s)" % (version, stamp(published))
    return False, "it runs %s, npm's newest" % version


def warm(spec, version, tries=12, wait=15):
    """Have npx install the new version before the old server stops, so the next start finds it."""
    r = None
    for i in range(tries):
        r = subprocess.run(["npx", "-y", spec, "--version"], capture_output=True, text=True, check=False, timeout=180)
        if r.returncode == 0 and r.stdout.strip() == version:
            return
        if i + 1 < tries:
            time.sleep(wait)
    last = (r.stdout or r.stderr).strip()[-200:] if r is not None else "none"
    die("npx did not get %s %s in %d tries (last answer: %s)" % (PACKAGE, version, tries, last))


def main(argv=None):
    ap = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    ap.add_argument("--prepare", action="store_true", help="have npx fetch the new version")
    a = ap.parse_args(argv)

    procs = processes()
    claude = session(procs, os.getpid())
    if claude is None:
        die("not run from a Claude Code session: run it through Claude Code's shell tool", 2)
    found = servers(procs, claude)
    if not found:
        die("this Claude Code session (pid %d) runs no bambu-studio server: the person starts it with /mcp, "
            "plugin:fabrication:bambu-studio, Reconnect (or /reload-plugins)" % claude, 2)

    latest = newest() if any(s["kind"] == "npx" for s in found) else None
    outdated = []
    for s in found:
        old, why = judge(procs, s, latest)
        label = s["spec"] if s["kind"] == "npx" else "local build"
        print("server %d (%s), running since %s: %s, %s" % (s["pid"], label, stamp(s["start"]),
                                                          "OUTDATED" if old else "current", why))
        if old:
            outdated.append(s)
    if not outdated:
        return 0
    if a.prepare:
        for s in outdated:
            if s["kind"] == "npx":
                assert latest is not None
                print("fetching %s %s through npx ..." % (PACKAGE, latest[0]))
                warm(s["spec"], latest[0])
                print("npx has %s %s" % (PACKAGE, latest[0]))
    elif any(s["kind"] == "npx" for s in outdated):
        print("run again with --prepare to have npx fetch the new version first")
    print("to restart it, the person runs /mcp in Claude Code, picks plugin:fabrication:bambu-studio, then Reconnect")
    return 1

if __name__ == "__main__":
    sys.exit(main())
