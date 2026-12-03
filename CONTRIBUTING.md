# Contributing to make

Thanks for helping. This guide is for working on the repository: the fabrication plugin (how to set up, how to check
your work, the rules for skills and servers) and the models, and how a change lands and ships. Using the plugin is in
the [README](README.md) and [`docs/`](docs/README.md).

## What to expect

fabrication is an early, personal project, built while designing and printing real parts. Issues are welcome: bugs,
skills that gave wrong advice, steps that didn't work on your machine. Pull requests are welcome too, kept small and
to one change. Reviews happen when the maintainer has time, and a change that touches printing gets the slowest,
closest look.

Some things won't be merged:

- anything that weakens a person's confirmation of a print, or lets an agent skip it;
- numbers nobody has printed or measured, presented as facts;
- anything private: printer names and serial numbers, camera frames, paths from a real machine.

For a security problem, read [SECURITY.md](SECURITY.md) instead of opening an issue.

## Set up

You need:

- **Python 3**, for the skills check, the helper scripts and the tests (standard library only; `measure_model.py`'s
  plots and contact sheet need matplotlib and Pillow, and their tests skip without them);
- **[uv](https://docs.astral.sh/uv/)**, which runs the pinned ruff (without uv, `make` uses the `ruff` on your PATH);
- **ShellCheck** and **shfmt**, for the shell scripts;
- **actionlint**, for the GitHub workflow;
- **Node.js** 20 or later, whose `npx` runs the pinned markdownlint-cli2, and which runs the supervisor's tests;
- **the `claude` CLI**, for `claude plugin validate`.

On macOS, Homebrew has all of them: `brew install uv shellcheck shfmt actionlint node`, and
[Claude Code](https://code.claude.com/docs/en/overview) for `claude`.

```sh
git clone https://github.com/alexnodeland/make.git
cd fabrication
make check
```

To run the fast checks on every commit, install the git hooks with [prek](https://github.com/j178/prek) (or
pre-commit, which reads the same file): `prek install`. They check whitespace, JSON and YAML, private keys and leaked
secrets, the commit message, the skills, and ShellCheck.

To try a change in Claude Code, load your working copy into a session:

```sh
claude --plugin-dir plugins/fabrication
```

## Check your work

`make check` runs every target below, in this order. CI runs the same `make check` in its one job, **Check**, on every
pull request and every push to `main`.

| Target | What it proves | CI job |
|---|---|---|
| `make validate` | Claude Code accepts the marketplace and every plugin under `plugins/` (`claude plugin validate`) | Check |
| `make skills` | Every skill and both manifests follow the rules below (`scripts/check_skills.py`) | Check |
| `make shell` | Every shell script passes ShellCheck, and is formatted as shfmt `-i 2 -ci` formats it | Check |
| `make python` | Every Python file passes ruff, pinned at 0.17.6, with the repository's `ruff.toml` | Check |
| `make workflows` | The GitHub workflow passes actionlint | Check |
| `make markdown` | Every Markdown file passes markdownlint-cli2 0.18.1, with `.markdownlint-cli2.jsonc` | Check |
| `make test` | The unit tests pass: the print guard, the launchers, the supervisor, the manifests, the helper scripts | Check |
| `make check` | All of the above | Check |

`make help` lists every target. Markdown is linted with markdownlint's defaults, except line length, inline HTML and a
first-line heading, and with repeated headings allowed except among siblings. So give every fenced code block a language (`text` when nothing else fits), put blank lines around headings,
lists, tables and fences, and link to headings that exist.

## The rules for a skill

`scripts/check_skills.py` enforces these, for every `plugins/<plugin>/skills/<skill>/SKILL.md`:

- **Frontmatter** in YAML, with a `name` equal to the folder's name, which is kebab-case.
- **A `description`** of 20 to 1,024 characters. It says what the skill does and when to use it, with the phrases
  people really say: that's how Claude Code picks it.
- **A body**, of at most **200 lines**. Longer material goes in the skill's `references/`.
- **Every file it names exists**: each `references/`, `templates/` or `scripts/` path it mentions, in its own folder or
  the plugin's.
- **Every skill it names exists**, when it names one in backticks as "the `name` skill".
- **Versions match**: each plugin's `version` in its `plugin.json` equals its entry in `.claude-plugin/marketplace.json`.

And these, which no script can check:

- **Real numbers from real prints**, with where each came from. An estimate says it's an estimate.
- **Name sibling skills in backticks**, where the work moves on to them.
- **Run the plugin's scripts as `python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/<name>.py"`.** One that needs a package
  runs as `uv run --no-project --with <package>==<version> python -I ...`, never through `uvx`; one that runs inside
  Blender, as `blender -b --python-exit-code 1 -P ...`.
- **Printing needs a person.** No skill, script or hook sends a print without the person's go for that print and
  their word that the bed is clear.
- **Nothing private.** Captures of a real machine stay in `local/`, which is gitignored.

### Adding a skill

1. Make `plugins/fabrication/skills/<name>/SKILL.md`, with `references/` and `templates/` if it needs them.
2. Run `make skills`.
3. Update the places that list or count the skills, in the same pull request:
   - the README's skills table, and its "skills" badge;
   - [`docs/skills.md`](docs/skills.md): its stage table and an entry for the skill;
   - [`plugins/fabrication/README.md`](plugins/fabrication/README.md) and [`AGENTS.md`](AGENTS.md), where they give the
     count.
4. Bump the version, so people get it (see [releasing](#releasing)).

### Changing a skill

Keep its `description` true: it decides when the skill starts. If what the skill produces or uses changes, update its
entry in [`docs/skills.md`](docs/skills.md) too.

## Adding or changing a server

A server is an entry in `plugins/fabrication/.mcp.json` and a launcher in `plugins/fabrication/scripts/`.

1. **Write the launcher**, `run-<name>-mcp.sh`: Bash, `set -euo pipefail`, executable, with a shebang. Find what it
   needs, say on stderr what's missing, and `exec` the server. `run-bambu-studio-mcp.sh` `exec`s `mcp-supervisor.mjs`
   with the server's command instead, so the server can be restarted in place.
2. **Pin it**: a version for a package, a commit for a source. Never run a package by a name it shares with an
   unrelated one.
3. **Never use `uvx`**: use `uv tool run`. A version manager's `uvx` shim can run plain uv, which rejects uvx's
   arguments. A test fails on any server started through `uvx`.
4. **Options** go in `plugin.json`'s `userConfig`, and reach the launcher as environment variables in `.mcp.json`
   (`"${user_config.<option>}"`). A blank option must mean a sensible default.
5. **Test the launcher** in `tests/test_plugin_scripts.py`: what it runs, how it finds things, what it says when they're
   missing.
6. **Teach the doctor**: a check in the `fabrication-doctor` skill.
7. **Document it**: the README's servers table and "MCP servers" badge; [`docs/servers.md`](docs/servers.md);
   [`docs/getting-started.md`](docs/getting-started.md) for what it needs; [`NOTICE`](NOTICE), with its source and
   its license, checked at the source; and the count in `plugins/fabrication/README.md` and `AGENTS.md`.

Moving a pin is the same change, smaller: the launcher, its test, `docs/servers.md`, NOTICE if the license changed,
and a release.

The print guard, `plugins/fabrication/hooks/scripts/guard-print.sh`, is never weakened. A change to it comes with tests
for what it must refuse and what it must let through.

## Adding or changing a model

Models live in `models/<family>/`, each built by a script that checks it ([AGENTS.md](AGENTS.md) has the rules, and
the `add-a-part` skill in [`.claude/`](.claude/) the steps).

| Change | How |
|--------|-----|
| A new model or size | Build it from its family's script, keep its checks passing, and follow [STANDARDS.md](STANDARDS.md). A new standard (a size we use, a fit) is a dated line there. Give it an entry in [`site/catalog.toml`](site/catalog.toml) |
| A fit that's off | Say which model, the printer and material, and what happened: too tight, too loose, by how much |
| Its files | `make models` (FreeCAD) and `make renders` (Blender), then `make models-publish`: the STL, STEP and 3MF files go up as a release's assets, and the lock that pins them goes in your commit |

Keep every number next to its reason, in a comment or the model's README, and print a small coupon before trusting a
new fit. Only what we may share: a model that started from someone else's file comes in rebuilt from scratch, or when
its licence allows sharing a remix, credited in [NOTICE](NOTICE).

## How a change lands

1. Branch from `main`, and keep the branch to one change.
2. Write commits as [Conventional Commits](https://www.conventionalcommits.org): `feat`, `fix`, `docs`, `refactor`,
   `test`, `ci`, `chore`, `perf`, `build` or `revert`, then a short summary of what changes for the person using the
   plugin. A scope is optional: `docs(print-a-plate): ...`. The commit-msg hook checks the form.
3. Run `make check`.
4. Open a pull request. The template asks what changed, why, how you tested it, and for a short checklist.
5. CI's **Check** job must pass. The maintainer reviews and merges.

## Releasing

A plugin release is a version bump on `main`, with no tag. The model files have releases of their own
(`models-YYYYMMDD-N`), made by `make models-publish`; they never change the plugin's version.

Claude Code decides whether an installed plugin needs updating by its version, so a change reaches people only with a
new version number. Bump it in the same commit as a change people should get, or in a release commit after a few.

1. Bump the version in all three places, to the same number, in one commit:
   - `plugins/fabrication/.claude-plugin/plugin.json`: `version`;
   - `.claude-plugin/marketplace.json`: the plugin's entry, `plugins[0].version`;
   - `.claude-plugin/marketplace.json`: the marketplace's own `version`.

   The skills check fails when the first two differ; keep the third with them.
2. On its own, commit it as `chore: release the plugin as X.Y.Z`. Either way it goes through a pull request like any
   other change.
3. Once it's on `main`, people get it with:

   ```sh
   claude plugin marketplace update fabrication
   claude plugin update fabrication@fabrication
   ```

   and then a new session, or `/reload-plugins` in a running one. A server that's already running keeps its version
   until they reconnect it in `/mcp`. That includes the bambu-studio server's supervisor: a release that changes the
   launcher or the supervisor reaches a running session only with a reconnect.

The README's version badge reads `plugin.json` on `main`, so it follows by itself. The skills and servers badges are
counts: update them by hand.

## Code of conduct

This project follows the [code of conduct](CODE_OF_CONDUCT.md). By taking part, you agree to uphold it.

## License

By contributing, you agree that your contributions are licensed under the [MIT License](LICENSE).
