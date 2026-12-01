# 統合の約束事（ryuiki-opendata との接点）

> **2026-12-01 方針変更：このリポジトリでは新しい開発をしません。**
> 本家 [yu23ki14/ryuiki-opendata#37](https://github.com/yu23ki14/ryuiki-opendata/issues/37) の返事により、生物データの決まりごとは本家の手引きと `pkgs/catalog-factory` に、小さな PR で直接足すことになりました。下書きの束での受け渡し、`bio_` の extras、Python の検査（`pkgs/bio-rules`）は使いません。
> - 分類群・記録の性質・期間・位置の細かさ・希少種の扱いは、extras ではなく説明（`notes`）に書く（手引きで求める）
> - `mesh-overlap` は本家の `tag_watersheds` に足す
> - GBIF の出現記録は本家の #32 に一本化する（このリポジトリの #6 は閉じた）
>
> ここにある文書（`docs/`、`sources/sources.yaml`）は調査の記録として残します。

このリポジトリは、後で [ryuiki-opendata](https://github.com/yu23ki14/ryuiki-opendata) に統合する。統合のときに作り直しが起きないように、次の約束を守る。**約束を変えるときは、このファイルと `upstream.json` を同じPRで直す。**

基準にした ryuiki-opendata の版：`upstream.json` の `commit`（2026-12-01 18:01 のコミット）。その時点の `docs/proposal.md`・`docs/catalog-factory-plan.md`・`AGENTS.md` を読んで決めた。

## 1. 流域IDは自分で作らない

- 流域ポリゴンと流域IDは、ryuiki-opendata が出す版だけを使う。`upstream.json` の `release_tag` で版を固定する
- 版を上げるときは、`upstream.json` の `release_tag`・`sha256`・`watershed_id_version` を同じPRで直す
- v0 の流域IDは暫定（`id_status: provisional`）。ryuiki-opendata と同じく、v0 から v1 への対応表や永続URIは作らない。本番のKUKANには書かない
- 流域IDの文字列を解析しない（親子は `parent_id` や祖先の一覧で引く）。ryuiki-opendata の watershed-api の注意と同じ

## 2. extras の項目

### ryuiki-opendata の項目（意味を変えずにそのまま使う）

`watershed_ids`、`watershed_id_version`、`watershed_tagging`、`clip_geometry`、`source_url`、`source_license`、`credit`、`derived_from`、`retrieved_at`、`factory`

- 意味は ryuiki-opendata の `docs/catalog-factory-plan.md`「extrasの項目」に従う。ここで再定義しない
- `watershed_ids` と `watershed_id_version` は、統合後はサーバー（`tag_watersheds`）が入れる。統合前は、このリポジトリのタグ付けツールが同じ形で入れる
- `factory` は、統合前は `ryuiki-biodiv/<version>` にする（統合後は ryuiki-opendata のサーバーが入れる）

### `watershed_tagging` に足す値

ryuiki-opendata の値は `clip`・`point`・`admin-overlap`。次を足す（統合の準備フェーズで ryuiki-opendata に提案する）。

| 値             | 意味                                   | 追加で必要な項目   |
| -------------- | -------------------------------------- | ------------------ |
| `mesh-overlap` | 地域メッシュが流域にかかる。値は按分しない | `bio_mesh_datum`   |

### このリポジトリで足す項目（すべて `bio_` で始める）

**`bio_` 以外の新しいキーは作らない。** 統合時に衝突しないようにするため。

| キー                     | 値                                                                                                           | 必須                         |
| ------------------------ | ------------------------------------------------------------------------------------------------------------ | ---------------------------- |
| `bio_distribution`       | `derived`（派生データを登録）／`link-only`（メタデータだけ）                                                 | 必須                         |
| `bio_taxon_keys`         | 含まれる分類群の、界〜科のGBIF分類ID（文字列）の配列。祖先を含める                                           | 必須                         |
| `bio_taxon_backbone`     | 分類IDの体系と版（例：`gbif-backbone@<版>`）                                                                 | 必須                         |
| `bio_basis_of_record`    | Darwin Core の `basisOfRecord` の語彙の配列（`HUMAN_OBSERVATION`、`PRESERVED_SPECIMEN`、`MATERIAL_SAMPLE` など） | 必須                         |
| `bio_sampling_protocol`  | 調査方法の配列（自由記述。例：`eDNA metabarcoding (MiFish)`）                                                | 不明なら `unknown`           |
| `bio_event_date_range`   | 記録の期間（ISO 8601の期間。例：`2000-01-01/2025-12-31`）                                                    | 必須                         |
| `bio_location_precision` | `point`／`mesh-1km`／`mesh-10km`／`site`／`admin`／`none`                                                    | 必須                         |
| `bio_sensitive_handling` | `none-found`（希少種なし）／`removed`（除いた）／`generalized`（粗くした）／`withheld-by-source`（元データが伏せている） | 必須                         |
| `bio_record_licenses`    | 記録ごとにライセンスが違う出典で、使った記録のライセンスの配列（例：`CC0_1_0`、`CC_BY_4_0`）                  | 記録ごとに違う出典では必須   |
| `bio_mesh_datum`         | `JGD2011`／`JGD2000`／`Tokyo`（日本測地系）                                                                  | `mesh-overlap` のとき必須    |
| `bio_source_id`          | 出典台帳（`sources/sources.yaml`）の `id`                                                                    | 必須                         |

機械で読める定義は `pkgs/bio-rules/src/bio_rules/draft-bundle.schema.json`。

## 3. データセットの名前

- ryuiki-opendata の規則（`ws-` で始まる、`^[a-z0-9._-]+$`、100文字まで）を満たし、さらに `ws-bio-` で始める
- 例：`ws-bio-gbif-sagami-fishes`。同じものを取り直すときは同じ名前を使う

## 4. KUKANには書かない（統合まで）

- KUKANへの書き込み、MCPサーバー、APIトークンの扱いは**作らない**。ryuiki-opendata の #31・#33 に任せる
- 代わりに下書きの束（`out/bundles/<name>/`、gitignore）を作る。形は `pkgs/bio-rules/src/bio_rules/draft-bundle.schema.json`
- 処理の記録（`process/` のスクリプトか手順のMarkdown）を必ず1つ以上入れる（ryuiki-opendata と同じ決まり）
- 派生データの上限も ryuiki-opendata に合わせる：ファイル100MBまで、GeoJSONは32MBまで

## 5. 置き場所とパッケージ

ryuiki-opendata の `pkgs/` にそのまま移せる形にする。

- pnpm workspace（`pkgs/*`）。Pythonのパッケージも `package.json` を持ち、スクリプトは `uv run ...` を呼ぶ
- 各パッケージに `AGENTS.md` と、`@AGENTS.md` だけを書いた `CLAUDE.md` を置く
- パッケージ名は `@ryuiki-bio/<name>`。統合時に `@ryuiki/bio-<name>` に名前を変える
- 決まりごとは、できるだけデータ（JSON Schema・YAML）に書く。ryuiki-opendata の登録サーバーはTypeScriptなので、統合時にロジックを移植する量を減らすため
- 元データは `data/raw/<source>/<version>/`（gitignore）。ryuiki-opendata と同じ

## 6. ライセンス

- コード：MPL-2.0。作るデータ：CC BY 4.0。ryuiki-opendata と同じ
- 出典の扱い（派生データ／リンクだけ／使わない）は、出典台帳で人が決める（`human_approved: true` になるまで、その出典の派生データは作らない）
- 流域ポリゴンで切り出したときは、`credit` に J-FlwDir と国土地理院 基盤地図情報も書く

## 統合のときのチェックリスト

- [ ] `upstream.json` の版と、ryuiki-opendata の最新の流域IDの版が合っている
- [ ] `bio_` の項目と `mesh-overlap` が ryuiki-opendata の手引きと `validate_draft` に入った（提案のPRが通った）
- [ ] パッケージを `pkgs/` に移し、名前を `@ryuiki/bio-*` に変え、ryuiki-opendata の `AGENTS.md` の一覧に足した
- [ ] 検査（`bio-rules`）の決まりごとを `validate_draft` に移植し、同じ例（`pkgs/bio-rules/tests/fixtures/`）で同じ結果になる
- [ ] 手元の下書きの束を、ryuiki-opendata のMCPで検証用のKUKANに登録できた
