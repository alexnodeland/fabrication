# Contributing

Ideas, fixes and new bins are welcome: open an issue or a pull request.

| Change | How |
|--------|-----|
| A new bin or size | Build it from a project's `build.py`, keep its checks passing, and follow [STANDARDS.md](STANDARDS.md). A new standard (a size we use, a fit) is a dated line there |
| A fit that's off | Say which file, the printer and material, and what happened: too tight, too loose, by how much |
| Code | `make check` must pass: ruff, shellcheck, and every build with its checks |

Keep every number next to its reason, in a comment or the project's README, and print a small coupon before trusting
a new fit. Contributions are MIT licensed, like the rest.
