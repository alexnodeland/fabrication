# Security policy

## Supported versions

The plugin is pre-release (0.x). Fixes are made on `main` and ship in its next version, which people get with
`claude plugin marketplace update fabrication` and `claude plugin update fabrication@fabrication`. Only the latest
version gets fixes.

## Reporting a vulnerability

Please don't open a public issue. Report it privately through GitHub's
[private vulnerability reporting](https://github.com/alexnodeland/fabrication/security/advisories/new).

Include what you can of:

- the part affected: a skill, a server's launcher, the print guard, a helper script, a manifest; and the plugin's
  version (`claude plugin list` shows it) or a commit;
- what the problem is, and what it lets someone do;
- how to reproduce it, without starting a real print to show it.

You can expect an acknowledgement within a week. Once a fix is out, an advisory will credit you, unless you'd rather
it didn't.

## What counts

**Starting a print without a person's go.** The plugin's promise is that every print needs the person's explicit go
for that print, and their word that the bed is clear ([printing safely](docs/printing-safely.md)). Any way for an
agent, a skill, a file it reads, or a crafted project to send a print without the person approving it in Claude
Code's prompt, or in bambu-studio-mcp's own dialog from the shell, is a vulnerability. So is anything the plugin adds
that turns those confirmations off: an option, an environment variable, a launcher change.

**Getting past the print guard.** `guard-print.sh` matches the text of a shell command, as a backstop behind Claude
Code's prompt, and lets through input it can't read. A command form it misses that skips a confirmation
(`send --yes` or the server's confirmation settings, in some other spelling) is worth reporting.

**The launchers.** A launcher that runs something other than what it declares (another package with a similar name,
an unpinned version where a pin is promised, a path built from an option that runs another program) is a
vulnerability. The `blender` launcher runs Blender Lab's server from a pinned commit precisely because an unrelated
package on PyPI has the same name.

**The helper scripts.** `project_presets.py` rewrites a 3MF that may come from someone else. A file that makes it write
outside its target, or lose the target's other contents, is a vulnerability, as is any way for a preset or a 3MF to
make `bambu_presets.py` or `project_presets.py` run code.

**Secrets and private captures.** The `fabrication-doctor` skill lists the names of MCP servers in your own config and
never their values, which can hold tokens. A skill or script that reads, logs or sends such values, or anything that
puts a camera frame, a printer's name or serial number, or a local path into a place it's shared from, is in scope.

## Out of scope

The servers the plugin launches are other projects ([NOTICE](NOTICE)): bambu-studio-mcp, freecad-mcp, Blender Lab's
MCP server and CADCraft. A vulnerability in one of them belongs with that project. Tell us as well when the plugin's
configuration makes one worse, or when a pin needs to move for a fix.

FreeCAD, Blender and Bambu Studio, and the printer's own firmware, are their makers' to fix.
