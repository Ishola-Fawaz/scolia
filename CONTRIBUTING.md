# Contributing to Scolia

1. Pick an issue, or open one describing the change and how you'll know it works.
2. Branch from `main`.
3. Follow [ARCHITECTURE.md](docs/ARCHITECTURE.md) for structure and [DESIGN_SYSTEM.md](docs/DESIGN_SYSTEM.md) for interface and wording.
4. Run the checks in the [README](README.md#checks).
5. Open a pull request. CI must pass and someone else must review it.

## Rules that matter most

- Check permissions on the server for every protected action.
- Never return private account data, such as email addresses, from public endpoints.
- Change the database only through Alembic migrations.
- Put interface text in `frontend/src/lib/en.json`, not in components.
- Use design tokens, not raw colours or sizes.
- Never commit secrets. If one leaks, rotate it; deleting the commit is not enough.
- Record significant technical decisions in `docs/adr/`.
