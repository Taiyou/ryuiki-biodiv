# AGENTS.md

> **2026-12-01 方針変更：このリポジトリでは新しい開発をしません。**
> 本家 [yu23ki14/ryuiki-opendata#37](https://github.com/yu23ki14/ryuiki-opendata/issues/37) の返事により、生物データの決まりごとは本家の手引きと `pkgs/catalog-factory` に、小さな PR で直接足すことになりました。下書きの束での受け渡し、`bio_` の extras、Python の検査（`pkgs/bio-rules`）は使いません。
> - 分類群・記録の性質・期間・位置の細かさ・希少種の扱いは、extras ではなく説明（`notes`）に書く（手引きで求める）
> - `mesh-overlap` は本家の `tag_watersheds` に足す
> - GBIF の出現記録は本家の #32 に一本化する（このリポジトリの #6 は閉じた）
>
> ここにある文書（`docs/`、`sources/sources.yaml`）は調査の記録として残します。

Guidance for coding agents (Claude Code, Codex, ...) working in this repository.

> `CLAUDE.md` in each directory is a one-line `@AGENTS.md` import. **Edit `AGENTS.md`, never `CLAUDE.md`.**

## What this repository is

The biodiversity layer for 流域オープンデータカタログ ([ryuiki-opendata](https://github.com/yu23ki14/ryuiki-opendata)), built **separately now and merged into ryuiki-opendata later**. It owns only what is specific to biodiversity data: taxon tags, mesh-based watershed tags, biodiversity rules (sensitive species, per-record licences) and a source registry. Watershed IDs, KUKAN writes and the remote MCP stay in ryuiki-opendata.

Read before working:

- `docs/integration-contract.md` — **the rules that keep this mergeable. They override anything else here.**
- `docs/proposal.md` — what we build and why.
- `docs/issues.md` — the first issues with acceptance criteria.

When a request conflicts with the integration contract, stop and ask. When a decision changes the contract, update `docs/integration-contract.md` (and `upstream.json` if relevant) in the same PR.

## Hard rules (from the integration contract)

- Never compute or invent watershed IDs. Use only the ryuiki-opendata release pinned in `upstream.json`. Never parse ID strings.
- New extras keys must start with `bio_`. Upstream keys (`watershed_ids`, `source_url`, `credit`, ...) keep the meaning defined in ryuiki-opendata's `docs/catalog-factory-plan.md`.
- Dataset names start with `ws-bio-` and match `^[a-z0-9._-]+$` (≤ 100 chars).
- Do not write to KUKAN, build an MCP server, or handle API tokens. Output draft bundles to `out/bundles/<name>/` (gitignored), shaped by `pkgs/bio-rules/src/bio_rules/draft-bundle.schema.json`, each with at least one process record in `process/`.
- Never make a location more precise than the source, and never reconstruct a location a source withheld (e.g. by joining sources). Sensitive-species handling is checked by `pkgs/bio-rules`.
- Use a source for derived data only when `sources/sources.yaml` has `human_approved: true` for it. Only humans set that flag, decide licences, or publish anything.

## Workflow

1. Branch per issue from a fresh `origin/main`.
2. Before coding, write 3–7 acceptance criteria a machine or a quick check can decide (see `docs/issues.md`). If only a human can decide something (licence, sensitive-species policy, thresholds), ask once, up front, with all open questions together.
3. Implement → `pnpm verify` → fix. `scripts/verify.sh` is the Definition of Done. Fix root causes; never delete, skip or weaken a test or check to get green.
4. Open a PR using `.github/PULL_REQUEST_TEMPLATE.md`, including the **data/licence impact** line (or "なし").
5. Do not merge, publish data, or make licence decisions — hand those to a human in a PR comment.

Escalate instead of looping when the same check fails 3 times for different reasons, a fix needs a spec or licence decision, or the change grows beyond the issue.

## Data and licences

- Code: MPL-2.0. Data we produce: CC BY 4.0, crediting every source with URL and licence in its metadata.
- `data/raw/<source>/<version>/` — input data. Gitignored, never committed.
- `out/` — bundles and other build outputs. Gitignored.
- `sources/sources.yaml` — one entry per source: licence, distribution (`derived` / `link-only` / `excluded`), and `human_approved`. Add a source there before using it.
- Tests never touch the network: record API responses as fixtures.

## Layout

pnpm workspace (`pnpm-workspace.yaml` → `pkgs/*`), shaped so packages can move into ryuiki-opendata's `pkgs/` unchanged. Python packages (uv) still have a `package.json` whose scripts call `uv run ...`, plus `pyproject.toml` and a committed `uv.lock`.

```
pnpm bio-rules verify    # → pkgs/bio-rules: ruff + pytest
pnpm verify              # = scripts/verify.sh: every package's verify script
```

Per-package guides (add each new package here):

- `pkgs/bio-rules/AGENTS.md` — Python validator for draft bundles: JSON Schema + biodiversity rules (names, extras, licences, sensitive species, process records)

## Adding a workspace package

In the PR that adds it: `package.json` (name `@ryuiki-bio/<name>`, with a `verify` script), `AGENTS.md`, `CLAUDE.md` containing only `@AGENTS.md`, a root alias in `package.json`, and a line in the list above.

Keep rules as data (JSON Schema, YAML) and the logic thin: ryuiki-opendata's factory server is TypeScript, so rule logic will be ported at merge time.
