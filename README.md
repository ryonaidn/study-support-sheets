# 受験勉強サポート 参考資料・頻出まとめ（Web版）

近畿大学・大阪工業大学の受験対策の参考資料11点を、ダウンロードなしでブラウザでそのまま読めるようにした静的サイト。GitHub Pagesで公開する。

- 一覧：index.html
- 資料ページ：数学 公式集／化学 公式・計算まとめ／慣用句集／英語 表現集／英語 文法まとめ／近大頻出まとめ（数学・英語・化学）／大工大頻出まとめ（数学・英語・化学）
- pdf/ ：印刷用PDF（補助）

## 再生成

元データは `~/workspace/study-support-brother/reference/*.json` と `print-pdfs/*.pdf`。

```sh
python3 build.py
```

でHTML・CSS・PDFコピーを再生成できる。
