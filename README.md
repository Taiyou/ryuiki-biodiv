# 流域生物多様性カタログ（ryuiki-biodiv）

> **2026-12-01 方針変更：このリポジトリでは新しい開発をしません。**
> 本家 [yu23ki14/ryuiki-opendata#37](https://github.com/yu23ki14/ryuiki-opendata/issues/37) の返事により、生物データの決まりごとは本家の手引きと `pkgs/catalog-factory` に、小さな PR で直接足すことになりました。下書きの束での受け渡し、`bio_` の extras、Python の検査（`pkgs/bio-rules`）は使いません。
> - 分類群・記録の性質・期間・位置の細かさ・希少種の扱いは、extras ではなく説明（`notes`）に書く（手引きで求める）
> - `mesh-overlap` は本家の `tag_watersheds` に足す
> - GBIF の出現記録は本家の #32 に一本化する（このリポジトリの #6 は閉じた）
>
> ここにある文書（`docs/`、`sources/sources.yaml`）は調査の記録として残します。

生物の出現記録・環境DNA・植生などの生物多様性データを、**「どの流域の、どの分類群のデータか」で引けるようにする**ためのリポジトリです。

[流域オープンデータカタログ（ryuiki-opendata）](https://github.com/yu23ki14/ryuiki-opendata) と**後で統合する前提で、別リポジトリとして先に作ります**。流域ID・カタログ（KUKAN）・登録の流れは ryuiki-opendata のものをそのまま使い、このリポジトリは生物多様性に固有の部分だけを受け持ちます。

| 受け持つもの（このリポジトリ）                                   | 受け持たないもの（ryuiki-opendata を使う）     |
| ---------------------------------------------------------------- | ---------------------------------------------- |
| 分類群タグ（GBIFの分類ID＋祖先）の計算                           | 流域ポリゴンと流域IDの計算                     |
| 生物データ固有の決まりごと（希少種の位置、記録ごとのライセンス） | KUKANへの書き込み（下書き・アップロード）      |
| 地域メッシュから流域タグを付ける方法                             | 流域IDの解決（名前・位置から引く）             |
| 出典台帳（生物多様性の出典とライセンスの扱い）                   | 公開（人がKUKANの画面で行う）                  |

- 企画：[docs/proposal.md](docs/proposal.md)
- **統合の約束事（最初に読む）**：[docs/integration-contract.md](docs/integration-contract.md)
- 最初のissue案：[docs/issues.md](docs/issues.md)

## 開発の始め方

必要なもの：Node 22以上、pnpm 10、[uv](https://docs.astral.sh/uv/)

```bash
pnpm install
pnpm verify          # = scripts/verify.sh（各パッケージの verify を実行）
```

Claude Code で開発するときのルールは [AGENTS.md](AGENTS.md) にあります。

## ライセンス

- コード：[Mozilla Public License 2.0](LICENSE)（ryuiki-opendata と同じ）
- 作成するデータ：CC BY 4.0（予定）。使ったすべての出典をクレジットする
