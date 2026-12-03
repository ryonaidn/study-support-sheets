# 【統合済み】受験勉強サポート 参考資料・頻出まとめ＋ドリル（Web版）

> **このサイトはアプリ版サイトへ統合されました。**
> 本線は https://ryonaidn.github.io/study-support-app/ （リポジトリ `ryonaidn/study-support-app`）です。
> このリポジトリのトップページ（index.html）はアプリ版への転送ページに差し替え済みで、下層ページは旧URL対策として残してあります。
> コンテンツの更新はアプリ版側で行ってください。`build.py` は転送ページを上書きしないよう停止措置済みです（再生成は `--force-rebuild` のときだけ可能）。

# 受験勉強サポート 参考資料・頻出まとめ＋ドリル（Web版）

近畿大学・大阪工業大学の受験対策の参考資料11点と、勉強ドリル一式を、ダウンロードなしでブラウザでそのまま読める・解けるようにした静的サイト。GitHub Pagesで公開している。

- 一覧：index.html
- 資料ページ：数学 公式集／化学 公式・計算まとめ／慣用句集／英語 表現集／英語 文法まとめ／近大頻出まとめ（数学・英語・化学）／大工大頻出まとめ（数学・英語・化学）
- ドリルページ（drill-*.html）：数学（基本・標準・応用・III-C）／化学（標準・応用・用語カード）／国語／英語（基本文法・文法ワンポイント・単語熟語カード・穴埋め・並べ替え・長文）／毎日の問題シート。答えと解説は「答えを見る」トグルで開閉できる。
- pdf/ ：印刷用PDF（補助）

## 再生成

元データは `~/workspace/study-support-brother/` 配下：
- 参考資料：`reference/*.json` と `print-pdfs/*.pdf`
- ドリル：`subject-drills/*.json`、`eng-drills/*.json`（毎日の問題シート `daily-*.json` は自動検出）

```sh
python3 build.py
```

でHTML・CSS・PDFコピーを再生成できる。

## 備考

- `eng-drills/parts-oit/` は `cloze-drills-oit.json` と同一データ（年度別分割版）のため、サイトでは cloze-drills-oit 側のみ使用。
- `eng-enhanced/`（過去問のやさしい解説）は問題文を含まないため、単独ページ化の対象外。
- `eng-drills/vocab-cards-tagged.json` は vocab-cards／vocab-cards-extra／vocab-cards-ippan の統合版（重複なし）のため、これのみ使用。
