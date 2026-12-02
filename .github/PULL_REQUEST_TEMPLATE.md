## What and why

<!-- One or two sentences: what this changes for someone using the plugin, and why. Link the issue if there is one. -->

## How it was tested

<!-- `make check`, new or changed tests, and anything tried in Claude Code (`claude --plugin-dir plugins/fabrication`).
Never test by sending a real print. -->

## Checklist

- [ ] The title is a [Conventional Commit](https://www.conventionalcommits.org/)
- [ ] `make check` passes locally
- [ ] A skill's `description` still says what it does and when to use it, and its body stays within 200 lines
- [ ] Numbers in skills come from real prints or measurements, or say they're estimates
- [ ] The README, `docs/` and `AGENTS.md` still match: tables, counts and badges for skills and servers
- [ ] A new or moved server pin is in `docs/servers.md` and `NOTICE`, with its license checked at the source
- [ ] If people should get this, the version is bumped in `plugin.json` and both places in `marketplace.json`
- [ ] Nothing weakens a person's confirmation of a print, and nothing private is committed (printer names, camera
      frames, paths)
