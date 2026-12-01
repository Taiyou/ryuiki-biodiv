# pkgs/bio-rules

Validates draft bundles (`out/bundles/<name>/`) against the JSON Schema and the biodiversity rules in `docs/integration-contract.md` and `docs/proposal.md`. Read-only: it never fixes a bundle, fetches data or writes anywhere.

## Stack

Python 3.12–3.13 + uv. `jsonschema` (Draft 2020-12) and `pyyaml`. Lint/format: ruff. Tests: pytest. Run through the root alias; `package.json` scripts call `uv run`.

## Commands (from the repo root)

```
pnpm bio-rules verify                       # ruff check + format check + pytest
pnpm bio-rules validate <bundle> [...]      # JSON report on stdout; exit 1 if any error
pnpm bio-rules validate <bundle> --sensitive data/raw/<list>/<version>/list.csv
```

`validate` passes `--registry ../../sources/sources.yaml --upstream ../../upstream.json`; bundle paths are relative to `pkgs/bio-rules/` when run through pnpm, so pass absolute paths.

## Layout

- `src/bio_rules/draft-bundle.schema.json` — the shape of `metadata.json` (the integration contract in machine form). Upstream extras keys are enumerated; new keys must match `^bio_`.
- `src/bio_rules/rules.yaml` — policy values (size limits, allowed per-record licences, fine precisions, sensitive uncertainty threshold, Darwin Core column names). **Changing a value is a policy change**: say so in the PR's data/licence line.
- `src/bio_rules/validate.py` — `validate_bundle()` → `Report` of `Issue(code, message, level)`. Checks run in order: schema (stops on failure) → source registry → pinned watershed ID version → credit → resource files → per-record licences and sensitive species.
- `tests/fixtures/` — `derived-ok` and `link-only-ok` bundles with synthetic records (taxon keys 9000001–9000003 do not exist), a test registry where `gbif` is approved, and a sensitive list.

## Invariants

- Every error has a stable `code`. Tests assert codes, not messages. These fixture + mutation cases are the reference for the TypeScript port into ryuiki-opendata's `validate_draft`: keep codes stable, add a case for every new rule.
- Rules live in `rules.yaml` / the schema; keep `validate.py` thin.
- `none-found` at a fine precision requires a sensitive list (`sensitive_unchecked`): a bundle cannot claim no sensitive species without checking.
- A sensitive record may remain only with `coordinateUncertaintyInMeters` ≥ `sensitive_min_uncertainty_m`, and then `bio_sensitive_handling` must not be `none-found`.
- The real registry test fails if a source is `human_approved` without `license_status: confirmed`.
- Tests never touch the network.
