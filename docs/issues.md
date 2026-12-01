# 最初のissue案

GitHubにissueとして立てる前のたたき台。各issueに、機械かすぐの確認で判定できる受け入れ基準を付けている（AGENTS.md「Write down done before coding」）。番号は立てた順に読み替える。

**人が先に決めること**は末尾にまとめた。決まっていないと進められないissueには【要判断】を付けている。

---

## #1 雛形と検査パッケージ（この雛形で済み）

- [x] `pnpm verify` が通る
- [x] `pkgs/bio-rules` が、`tests/fixtures/` の正しい束を通し、誤った束を落とす

## #2 流域ポリゴンを読む

`upstream.json` で固定した ryuiki-opendata の版から、流域IDのポリゴンを取り出す。切り出しとメッシュのタグ付けに使う。

- 取得先は次の順で試す：(a) リリースの `watersheds.parquet`（GeoParquet）、(b) `watersheds.pmtiles` をRange読み、(c) デプロイされていれば watershed-api の `geometry`
- リリースに parquet が付いているかは**未確認**（2026-12-01 の `release.json` には pmtiles だけが書かれている）。最初に確かめる

受け入れ基準：
- [ ] 相模川のレベル1の流域ポリゴンを取り出せ、面積が ryuiki-opendata の `watershed_ids.csv` の `area_km2` と ±2% 以内で合う
- [ ] テストはネットワークに触れない（小さな fixture を使う）
- [ ] 版が `upstream.json` と違うデータを読んだら止まる

## #3 分類群タグ（tag-taxa）

学名またはGBIFの分類IDの一覧から、`bio_taxon_keys`（界〜科と、その祖先）を計算する。

- GBIFの分類APIで照合する（pygbif でよい）。照合できなかった名前は一覧にして返す
- 使った分類体系の版を `bio_taxon_backbone` に返す。版の取り方は最初に調べる（**未確認**）

受け入れ基準：
- [ ] 記録しておいたAPI応答（fixture）で、属・種の入力から、界〜科のキーが重複なしで返る
- [ ] 照合できない名前・あいまいな一致（`matchType` が `FUZZY` など）は、タグにせず別に返す
- [ ] テストはネットワークに触れない

## #4 希少種リスト【要判断】

希少種の検査に使うリストを決めて読み込む。

- 候補：環境省レッドリスト。**配布形式とライセンスは未確認**。出典とライセンスは人が決める
- リスト自体はgitに入れず `data/raw/` に置く（再配布の可否が決まるまで）

受け入れ基準：
- [ ] リストを学名・GBIF分類IDで引ける形に読み込める
- [ ] `bio-rules` の希少種の検査が、このリストで動く（fixture のリストでテスト）

## #5 メッシュの流域タグ（mesh-overlap）

地域メッシュコード（1次〜3次、1/2）と測地系から、かかる流域IDを返す。

- 日本測地系のメッシュは世界測地系とずれる（約450m）。測地系を引数で必ず受け取り、変換してから重ねる
- メッシュコードの計算は既存のライブラリ（pyjpmesh・jismesh など）を使ってよい

受け入れ基準：
- [ ] 相模川の流域内にあることが分かっている3次メッシュが、相模川の流域IDとその祖先でタグ付けされる
- [ ] 同じメッシュコードでも、`Tokyo` と `JGD2011` で結果が変わる場合があることをテストで示す
- [ ] 測地系が渡されないと止まる

## #6 パイロット：相模川のGBIF出現記録の束【要判断：GBIFの出典の承認】

手順はエージェントが自分で考える（ryuiki-opendata の方針）。ここでは結果の条件だけを決める。

受け入れ基準：
- [ ] `out/bundles/ws-bio-gbif-sagami-*/` に束ができ、`bio-rules` の検査を通る
- [ ] CC BY-NC の記録を含まない（`bio_record_licenses` に NC がない）
- [ ] GBIFのダウンロードのDOIが `derived_from` に入っている
- [ ] 処理の記録（スクリプトか手順のMarkdown）が `process/` にある
- [ ] 希少種の扱いが `bio_sensitive_handling` に書かれている
- [ ] ryuiki-opendata の #32（同じ相模川のGBIF）と、件数・期間の違いをPRに書く

## #7 リンクだけの出典を登録する【要判断：各出典の扱い】

ANEMONE DB・河川環境データベース・モニタリングサイト1000を、メタデータだけ（`bio_distribution: link-only`）の束にする。

受け入れ基準：
- [ ] 3出典それぞれで、相模川にかかる束が検査を通る
- [ ] 派生データ（`resources/`）を含まない
- [ ] 流域タグの付け方（調査地点が公開されていれば `point`、メッシュなら `mesh-overlap`）が束ごとに書かれている

## #8 統合の準備

- [ ] ryuiki-opendata に、`bio_` の項目と `mesh-overlap` を手引きに足す提案（issueかPR）を出す
- [ ] `bio-rules` の決まりごとのうち、TypeScriptに移植が要る部分を一覧にする
- [ ] `docs/integration-contract.md` のチェックリストを、ryuiki-opendata の最新の状態で見直す

---

## 人が先に決めること

- リポジトリ名（雛形では `ryuiki-biodiv`）と、置く場所（個人・Code for Japan など）
- 希少種リストの出典とライセンス（#4）
- 出典台帳（`sources/sources.yaml`）の各出典の扱い。`human_approved` を `true` にするのは人だけ
- `bio_taxon_keys` に入れる階級（雛形では界〜科。種まで入れると件数が大きくなる）
- 希少種があったときの扱い（除く・粗くするのどちらを既定にするか、粗くするならどの細かさまで）
- 統合のときに ryuiki-opendata の作者と相談すること（`bio_` の項目、`mesh-overlap`、Pythonの検査をTypeScriptに移すか）
