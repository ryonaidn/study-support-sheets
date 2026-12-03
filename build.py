#!/usr/bin/env python3
"""受験勉強サポート 参考資料・頻出まとめ＋ドリル Web版ビルダー

- 参考資料11点：~/workspace/study-support-brother/reference/ のJSONから生成。
- ドリル一式：subject-drills/ と eng-drills/ のJSONから、
  答え・解説を「答えを見る」トグルで開閉できるページを生成する。
- 毎日の問題シート：daily-*.json を自動検出してページ化する
  （subject-drills/ と eng-drills/ の両方を探す）。

再生成は `python3 build.py`。印刷用PDFは print-pdfs/ から pdf/ へ
コピーし、補助リンクとして置く。
"""
import html
import json
import re
import shutil
import sys
from pathlib import Path

# 【統合済みのため停止中】
# このサイト（study-support-sheets）はアプリ版サイト
# https://ryonaidn.github.io/study-support-app/ へ統合され、トップは転送ページに
# 差し替え済みです。再生成すると転送ページが上書きされてしまうため、通常は
# ここで停止します。どうしても再生成する場合のみ --force-rebuild を付けてください。
if "--force-rebuild" not in sys.argv:
    raise SystemExit(
        "このサイトは study-support-app へ統合済みのため build.py は停止しています。"
        "再生成する場合は `python3 build.py --force-rebuild` を使ってください。"
    )

HERE = Path(__file__).resolve().parent
BRO = Path.home() / "workspace/study-support-brother"
REF_DIR = BRO / "reference"
PDF_DIR = BRO / "print-pdfs"
SUBJ_DIR = BRO / "subject-drills"
ENG_DIR = BRO / "eng-drills"

# (jsonファイル名, ページslug, グループ, アクセント色クラス)
SHEETS = [
    ("ref-math-formulas.json",   "math-formulas",   "general", "c-math"),
    ("ref-chem-formulas.json",   "chem-formulas",   "general", "c-chem"),
    ("ref-jpn-idioms.json",      "jpn-idioms",      "general", "c-jpn"),
    ("ref-eng-expressions.json", "eng-expressions", "general", "c-eng"),
    ("ref-eng-grammar.json",     "eng-grammar",     "general", "c-eng"),
    ("ref-kindai-math-freq.json", "kindai-math", "kindai", "c-math"),
    ("ref-kindai-eng-freq.json",  "kindai-eng",  "kindai", "c-eng"),
    ("ref-kindai-chem-freq.json", "kindai-chem", "kindai", "c-chem"),
    ("ref-oit-math-freq.json", "oit-math", "oit", "c-math"),
    ("ref-oit-eng-freq.json",  "oit-eng",  "oit", "c-eng"),
    ("ref-oit-chem-freq.json", "oit-chem", "oit", "c-chem"),
]

# --- ドリル定義 -------------------------------------------------------------
# items形式 {items:[{topic, question, choices, answer, explanation}]}
# (ファイルパス(～/study-support-brother/起点), slug, タイトル, 色)
ITEM_DRILLS = [
    ("subject-drills/math-basic-drills.json",    "drill-math-basic",     "数学 基本ドリル",       "c-math"),
    ("subject-drills/math-drills.json",          "drill-math-standard",  "数学 標準ドリル",       "c-math"),
    ("subject-drills/math-advanced-drills.json", "drill-math-advanced",  "数学 応用ドリル",       "c-math"),
    ("subject-drills/math3c-basic-drills.json",  "drill-math3c-basic",   "数学III・C 基本ドリル", "c-math"),
    ("subject-drills/math3c-advanced-drills.json", "drill-math3c-advanced", "数学III・C 応用ドリル", "c-math"),
    ("subject-drills/chem-drills.json",          "drill-chem-standard",  "化学 標準ドリル",       "c-chem"),
    ("subject-drills/chem-advanced-drills.json", "drill-chem-advanced",  "化学 応用ドリル",       "c-chem"),
    ("subject-drills/jpn-drills.json",           "drill-jpn",            "国語ドリル",             "c-jpn"),
    ("eng-drills/eng-basic-grammar.json",        "drill-eng-basic-grammar", "英語 基本文法ドリル", "c-eng"),
]

# 穴埋め {drills:[{source, sentence, choices, answer, reason}]}
CLOZE_DRILLS = [
    ("eng-drills/cloze-drills.json",            "drill-eng-cloze-koubo",        "英語 穴埋めドリル（近大 2026 公募）"),
    ("eng-drills/cloze-drills-kindai-ippan.json", "drill-eng-cloze-kindai-ippan", "英語 穴埋めドリル（近大 一般）"),
    ("eng-drills/cloze-drills-kindai-2009.json", "drill-eng-cloze-kindai-2009", "英語 穴埋めドリル（近大 2009 一般）"),
    ("eng-drills/cloze-drills-kindai-2010.json", "drill-eng-cloze-kindai-2010", "英語 穴埋めドリル（近大 2010 一般）"),
    ("eng-drills/cloze-drills-kindai-2011.json", "drill-eng-cloze-kindai-2011", "英語 穴埋めドリル（近大 2011 一般）"),
    ("eng-drills/cloze-drills-kindai-2012.json", "drill-eng-cloze-kindai-2012", "英語 穴埋めドリル（近大 2012 一般）"),
    ("eng-drills/cloze-drills-kindai-2013.json", "drill-eng-cloze-kindai-2013", "英語 穴埋めドリル（近大 2013 一般）"),
    ("eng-drills/cloze-drills-kindai-2014.json", "drill-eng-cloze-kindai-2014", "英語 穴埋めドリル（近大 2014 一般）"),
    ("eng-drills/cloze-drills-kindai-2019.json", "drill-eng-cloze-kindai-2019", "英語 穴埋めドリル（近大 2019 一般）"),
    ("eng-drills/cloze-drills-kindai-2020.json", "drill-eng-cloze-kindai-2020", "英語 穴埋めドリル（近大 2020 一般）"),
]
# 大工大の穴埋めは年度ごとに分割（cloze-drills-oit.json を source の年度で分ける）
CLOZE_OIT_FILE = "eng-drills/cloze-drills-oit.json"

# 並べ替え {drills:[{source, words, answer, unused, hint, translation, before/seq/after}]}
ORDER_DRILLS = [
    ("eng-drills/order-drills.json",            "drill-eng-order-koubo",        "英語 並べ替えドリル（近大 2026 公募）"),
    ("eng-drills/order-drills-kindai-ippan.json", "drill-eng-order-kindai-ippan", "英語 並べ替えドリル（近大 一般）"),
    ("eng-drills/order-drills-kindai-2009.json", "drill-eng-order-kindai-2009", "英語 並べ替えドリル（近大 2009 一般）"),
    ("eng-drills/order-drills-kindai-2010.json", "drill-eng-order-kindai-2010", "英語 並べ替えドリル（近大 2010 一般）"),
    ("eng-drills/order-drills-kindai-2011.json", "drill-eng-order-kindai-2011", "英語 並べ替えドリル（近大 2011 一般）"),
    ("eng-drills/order-drills-kindai-2012.json", "drill-eng-order-kindai-2012", "英語 並べ替えドリル（近大 2012 一般）"),
    ("eng-drills/order-drills-kindai-2013.json", "drill-eng-order-kindai-2013", "英語 並べ替えドリル（近大 2013 一般）"),
    ("eng-drills/order-drills-kindai-2014.json", "drill-eng-order-kindai-2014", "英語 並べ替えドリル（近大 2014 一般）"),
    ("eng-drills/order-drills-kindai-2019.json", "drill-eng-order-kindai-2019", "英語 並べ替えドリル（近大 2019 一般）"),
    ("eng-drills/order-drills-kindai-2020.json", "drill-eng-order-kindai-2020", "英語 並べ替えドリル（近大 2020 一般）"),
    ("eng-drills/order-drills-ippan.json",      "drill-eng-order-oit-ippan",    "英語 並べ替えドリル（大工大 一般）"),
    ("eng-drills/order-drills-backyears.json",  "drill-eng-order-oit-backyears", "英語 並べ替えドリル（大工大 公募・過去年度）"),
]

# 長文 {drills:[{source, passage, sentence(設問), choices, answer, explanation}]}
READING_DRILLS = [
    ("eng-drills/reading-drills-kindai-2009.json", "drill-eng-reading-kindai-2009", "英語 長文ドリル（近大 2009 一般）"),
    ("eng-drills/reading-drills-kindai-2010.json", "drill-eng-reading-kindai-2010", "英語 長文ドリル（近大 2010 一般）"),
    ("eng-drills/reading-drills-kindai-2011.json", "drill-eng-reading-kindai-2011", "英語 長文ドリル（近大 2011 一般）"),
    ("eng-drills/reading-drills-kindai-2012.json", "drill-eng-reading-kindai-2012", "英語 長文ドリル（近大 2012 一般）"),
    ("eng-drills/reading-drills-kindai-2013.json", "drill-eng-reading-kindai-2013", "英語 長文ドリル（近大 2013 一般）"),
    ("eng-drills/reading-drills-kindai-2014.json", "drill-eng-reading-kindai-2014", "英語 長文ドリル（近大 2014 一般）"),
    ("eng-drills/reading-drills-kindai-2019.json", "drill-eng-reading-kindai-2019", "英語 長文ドリル（近大 2019 一般）"),
    ("eng-drills/reading-drills-kindai-2020.json", "drill-eng-reading-kindai-2020", "英語 長文ドリル（近大 2020 一般）"),
    ("eng-drills/reading-drills-kindai-2024.json", "drill-eng-reading-kindai-2024", "英語 長文ドリル（近大 2024 一般）"),
]
# 大工大の長文は年度ごとに分割
READING_OIT_FILE = "eng-drills/reading-drills-oit.json"

CSS = """\
:root{
  --bg:#fdf6ec; --card:#ffffff; --ink:#33302b; --muted:#7a7264;
  --math:#e2543e; --chem:#1f9d74; --eng:#3b6fe0; --jpn:#9b4dca;
  --line:#f0e3cd; --accent:#ff9f1c;
}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--ink);
  font-family:"Hiragino Maru Gothic ProN","Hiragino Sans","Noto Sans JP",
  "Yu Gothic",sans-serif;line-height:1.75}
.wrap{max-width:860px;margin:0 auto;padding:20px 16px 48px}
header.site{padding:28px 0 6px;text-align:center}
header.site h1{font-size:1.7rem;margin:0 0 6px;letter-spacing:.02em}
header.site p{color:var(--muted);margin:0;font-size:.95rem}
h2.group{font-size:1.25rem;margin:30px 0 12px;padding:8px 14px;
  background:#fff;border:2px solid var(--line);border-radius:14px}
.cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:12px}
a.card{display:block;background:var(--card);border:2px solid var(--line);
  border-radius:16px;padding:16px;text-decoration:none;color:var(--ink);
  border-top:8px solid var(--accent)}
a.card:hover{transform:translateY(-2px);box-shadow:0 6px 16px rgba(0,0,0,.08)}
a.card .t{font-weight:700;font-size:1.08rem}
a.card .m{color:var(--muted);font-size:.85rem;margin-top:4px}
a.card.c-math{border-top-color:var(--math)} a.card.c-chem{border-top-color:var(--chem)}
a.card.c-eng{border-top-color:var(--eng)}  a.card.c-jpn{border-top-color:var(--jpn)}
/* 資料ページ */
.backlink{display:inline-block;margin:18px 0 4px;color:var(--eng);
  text-decoration:none;font-weight:700}
h1.sheet{font-size:1.55rem;margin:6px 0 4px}
.sheet-meta{color:var(--muted);font-size:.9rem;margin-bottom:8px}
section.blk{background:var(--card);border:2px solid var(--line);
  border-radius:16px;padding:6px 18px 14px;margin:16px 0}
section.blk h2{font-size:1.15rem;margin:14px 0 8px;padding-bottom:6px;
  border-bottom:3px dotted var(--line)}
.item{padding:9px 0;border-bottom:1px dashed var(--line)}
.item:last-child{border-bottom:none}
.item .term{font-weight:700}
.item .body{margin-top:2px}
.item .ex{color:var(--muted);font-size:.92rem}
.pdf-link{margin:22px 0 0;font-size:.92rem}
.pdf-link a{color:var(--eng)}
.app-link{display:block;margin:18px 0 4px;background:#fff8ec;border:2px solid var(--accent);
  border-radius:16px;padding:12px 16px;text-align:center;color:var(--ink);
  text-decoration:none;font-weight:700}
.app-link:hover{border-color:var(--eng)}
.app-link .sub{display:block;font-weight:400;color:var(--muted);font-size:.85rem;margin-top:2px}
footer.site{margin-top:36px;text-align:center;color:var(--muted);font-size:.82rem}
/* ドリルページ */
.drill-tools{margin:10px 0 2px}
.drill-tools button{background:var(--card);border:2px solid var(--line);
  border-radius:999px;padding:4px 14px;font-size:.88rem;cursor:pointer;
  color:var(--ink);margin-right:8px;font-family:inherit}
.drill-tools button:hover{border-color:var(--accent)}
.q{padding:12px 0;border-bottom:1px dashed var(--line)}
.q:last-child{border-bottom:none}
.q-no{display:inline-block;background:var(--accent);color:#fff;font-weight:700;
  border-radius:8px;padding:0 9px;font-size:.85rem;margin-bottom:4px}
.q .src{color:var(--muted);font-size:.82rem;margin-bottom:2px}
.q-text{margin:2px 0 6px;white-space:pre-wrap}
ol.choices{margin:4px 0 8px;padding-left:1.6em}
ol.choices li{margin:2px 0}
.words{margin:4px 0 8px}
.word{display:inline-block;background:#fdf6ec;border:1.5px solid var(--line);
  border-radius:8px;padding:1px 10px;margin:0 4px 6px 0;font-size:.95rem}
.passage{background:#fffdf7;border:1.5px solid var(--line);border-radius:12px;
  padding:10px 14px;margin:10px 0;white-space:pre-wrap;font-size:.96rem}
details.ans{margin:6px 0 2px}
details.ans summary{cursor:pointer;display:inline-block;background:var(--eng);
  color:#fff;border-radius:999px;padding:2px 14px;font-size:.88rem;font-weight:700}
details.ans .ans-body{margin-top:8px;background:#f4f8ff;border-radius:12px;
  padding:8px 12px}
details.ans .a-text{margin:2px 0}
details.ans .e-text{margin:2px 0;white-space:pre-wrap}
@media (max-width:560px){
  header.site h1{font-size:1.4rem}
  h1.sheet{font-size:1.3rem}
  .wrap{padding:14px 12px 40px}
}
@media print{
  body{background:#fff}
  .wrap{max-width:none;padding:0}
  .backlink,.pdf-link,.drill-tools,.app-link{display:none}
  section.blk{border:1px solid #bbb;break-inside:avoid-page}
  .item,.q{break-inside:avoid}
  a{color:var(--ink);text-decoration:none}
}
"""

PAGE_HEAD = """<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="robots" content="noindex, nofollow">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<link rel="stylesheet" href="style.css">
</head>
<body>
<div class="wrap">
"""

MUSE_APP_URL = ("https://muse.ai/s/shou-yan-mian-qiang-sapoto-jin-da-da-"
                "xjo6ytuxchxx3h/7JMlKk-O6ajJCZHeX6oYSN_2-d3DAm2Tn8CIya78Z5M")
APP_LINK = (f'<a class="app-link" href="{MUSE_APP_URL}">'
            "📱 Muse版アプリ（正本）はこちら"
            '<span class="sub">タブ切り替えで使えるフル機能版アプリ</span></a>')

PAGE_FOOT = """<footer class="site">受験勉強サポート（近大・大工大）参考資料</footer>
</div>
</body>
</html>
"""

DRILL_TOOLS = (
    '<div class="drill-tools">'
    '<button type="button" onclick="setAllAns(true)">全部の答えを開く</button>'
    '<button type="button" onclick="setAllAns(false)">全部閉じる</button>'
    "</div>"
    "<script>function setAllAns(o){"
    "document.querySelectorAll('details.ans').forEach(function(d){d.open=o;});}"
    "window.addEventListener('beforeprint',function(){setAllAns(true);});"
    "</script>"
)


def esc(text) -> str:
    if text is None:
        return ""
    return html.escape(str(text)).replace("\n", "<br>")


def load(rel: str):
    return json.loads((BRO / rel).read_text(encoding="utf-8"))


def choices_html(choices) -> str:
    if not choices:
        return ""
    lis = "".join(f"<li>{esc(c)}</li>" for c in choices)
    return f'<ol class="choices">{lis}</ol>'


def ans_html(answer, explanation=None, extra=()) -> str:
    """答えトグルの中身。extra は (ラベル, 本文) の追加行。"""
    parts = ['<details class="ans"><summary>答えを見る</summary><div class="ans-body">']
    parts.append(f'<p class="a-text"><strong>答え：</strong>{esc(answer)}</p>')
    for label, body in extra:
        if body:
            parts.append(f'<p class="e-text"><strong>{html.escape(label)}：</strong>{esc(body)}</p>')
    if explanation:
        parts.append(f'<p class="e-text"><strong>解説：</strong>{esc(explanation)}</p>')
    parts.append("</div></details>")
    return "".join(parts)


def write_page(slug: str, title: str, meta: str, body_parts, pdf_rel: str = None) -> dict:
    parts = [PAGE_HEAD.format(title=html.escape(title))]
    parts.append('<a class="backlink" href="index.html">← 一覧にもどる</a>')
    parts.append(f'<h1 class="sheet">{html.escape(title)}</h1>')
    parts.append(f'<p class="sheet-meta">{html.escape(meta)}</p>')
    parts.extend(body_parts)
    if pdf_rel:
        pdf_name = Path(pdf_rel).name
        if (PDF_DIR / pdf_name).exists():
            parts.append(
                f'<p class="pdf-link">印刷用PDF：<a href="pdf/{pdf_name}">'
                f"{html.escape(title)}.pdf</a>（印刷したいとき用）</p>"
            )
    parts.append(PAGE_FOOT)
    (HERE / f"{slug}.html").write_text("\n".join(parts), encoding="utf-8")
    return {"title": title, "slug": slug}


# --- 参考資料シート（従来どおり） -------------------------------------------

def build_sheet(json_name: str, slug: str, color: str) -> dict:
    data = json.loads((REF_DIR / json_name).read_text(encoding="utf-8"))
    n_items = sum(len(s["items"]) for s in data["sections"])
    parts = [PAGE_HEAD.format(title=html.escape(data["title"]))]
    parts.append('<a class="backlink" href="index.html">← 一覧にもどる</a>')
    parts.append(f'<h1 class="sheet">{html.escape(data["title"])}</h1>')
    parts.append(
        f'<p class="sheet-meta">{len(data["sections"])}単元 ・ 全{n_items}項目'
        "（ブラウザでそのまま読めます）</p>"
    )
    for sec in data["sections"]:
        parts.append('<section class="blk">')
        parts.append(f"<h2>{html.escape(sec['heading'])}</h2>")
        for it in sec["items"]:
            parts.append(
                '<div class="item">'
                f'<span class="term">{esc(it["term"])}</span>'
                f'<div class="body">{esc(it["body"])}</div>'
                "</div>"
            )
        parts.append("</section>")
    pdf_name = json_name.replace(".json", ".pdf")
    if (PDF_DIR / pdf_name).exists():
        parts.append(
            f'<p class="pdf-link">印刷用PDF：<a href="pdf/{pdf_name}">'
            f"{html.escape(data['title'])}.pdf</a>（印刷したいとき用）</p>"
        )
    parts.append(PAGE_FOOT)
    (HERE / f"{slug}.html").write_text("\n".join(parts), encoding="utf-8")
    return {"title": data["title"], "slug": slug, "color": color,
            "n_items": n_items, "n_sections": len(data["sections"]),
            "meta": f"{len(data['sections'])}単元 ・ 全{n_items}項目"}


# --- ドリル各種 --------------------------------------------------------------

def build_items_drill(rel: str, slug: str, title: str, color: str) -> dict:
    """{items:[{topic, question, choices, answer, explanation}]} を topic 別に描画。"""
    data = load(rel)
    items = data["items"]
    topics = []
    for it in items:
        t = it.get("topic") or "問題"
        if t not in topics:
            topics.append(t)
    body = [DRILL_TOOLS]
    no = 0
    for t in topics:
        body.append('<section class="blk">')
        body.append(f"<h2>{html.escape(t)}</h2>")
        for it in items:
            if (it.get("topic") or "問題") != t:
                continue
            no += 1
            body.append('<div class="q">')
            body.append(f'<span class="q-no">Q{no}</span>')
            body.append(f'<p class="q-text">{esc(it["question"])}</p>')
            body.append(choices_html(it.get("choices")))
            body.append(ans_html(it.get("answer"), it.get("explanation")))
            body.append("</div>")
        body.append("</section>")
    info = write_page(slug, title, f"全{len(items)}問（答え・解説つき）", body)
    info.update({"color": color, "meta": f"全{len(items)}問"})
    return info


def build_cloze_page(items, slug: str, title: str) -> dict:
    body = [DRILL_TOOLS, '<section class="blk">']
    for i, it in enumerate(items, 1):
        body.append('<div class="q">')
        body.append(f'<span class="q-no">Q{i}</span>')
        if it.get("source"):
            body.append(f'<div class="src">{esc(it["source"])}</div>')
        body.append(f'<p class="q-text">{esc(it["sentence"])}</p>')
        body.append(choices_html(it.get("choices")))
        body.append(ans_html(it.get("answer"), it.get("reason")))
        body.append("</div>")
    body.append("</section>")
    info = write_page(slug, title, f"全{len(items)}問（答え・解説つき）", body)
    info.update({"color": "c-eng", "meta": f"全{len(items)}問"})
    return info


def build_cloze_drill(rel: str, slug: str, title: str) -> dict:
    return build_cloze_page(load(rel)["drills"], slug, title)


def build_cloze_oit() -> list:
    """大工大 穴埋めを年度別ページに分割。"""
    drills = load(CLOZE_OIT_FILE)["drills"]
    by_year = {}
    for it in drills:
        m = re.search(r"(19|20)\d{2}", it.get("source", ""))
        year = m.group(0) if m else "その他"
        by_year.setdefault(year, []).append(it)
    infos = []
    for year in sorted(by_year):
        infos.append(build_cloze_page(
            by_year[year], f"drill-eng-cloze-oit-{year}",
            f"英語 穴埋めドリル（大工大 {year}）"))
    return infos


def build_order_drill(rel: str, slug: str, title: str) -> dict:
    drills = load(rel)["drills"]
    body = [DRILL_TOOLS, '<section class="blk">']
    for i, it in enumerate(drills, 1):
        body.append('<div class="q">')
        body.append(f'<span class="q-no">Q{i}</span>')
        if it.get("source"):
            body.append(f'<div class="src">{esc(it["source"])}</div>')
        before = (it.get("before") or "").strip()
        after = (it.get("after") or "").strip()
        if before or after:
            ctx = f"{before} ＿＿＿ {after}".strip()
            body.append(f'<p class="q-text">{esc(ctx)}</p>')
            body.append('<p class="q-text">次の語句を並べ替えて、空欄に入る文を完成させなさい。</p>')
        else:
            body.append('<p class="q-text">次の語句を正しい順に並べ替えて、文を完成させなさい。</p>')
        words = "".join(f'<span class="word">{esc(w)}</span>' for w in it.get("words", []))
        body.append(f'<div class="words">{words}</div>')
        extra = []
        if it.get("unused"):
            extra.append(("使わない語句", it["unused"]))
        if it.get("translation"):
            extra.append(("和訳", it["translation"]))
        if it.get("hint"):
            extra.append(("ヒント", it["hint"]))
        body.append(ans_html(it.get("answer"), None, extra))
        body.append("</div>")
    body.append("</section>")
    info = write_page(slug, title, f"全{len(drills)}問（答え・解説つき）", body)
    info.update({"color": "c-eng", "meta": f"全{len(drills)}問"})
    return info


def build_reading_page(items, slug: str, title: str) -> dict:
    """長文：同じ passage を共有する設問をまとめて、本文は1回だけ表示。"""
    body = [DRILL_TOOLS]
    # passage ごとにグループ化（出現順を維持）
    groups = []
    seen = {}
    for it in items:
        p = it["passage"]
        if p not in seen:
            seen[p] = []
            groups.append((p, seen[p]))
        seen[p].append(it)
    no = 0
    for passage, qs in groups:
        body.append('<section class="blk">')
        body.append(f'<div class="passage">{esc(passage)}</div>')
        for it in qs:
            no += 1
            body.append('<div class="q">')
            body.append(f'<span class="q-no">Q{no}</span>')
            if it.get("source"):
                body.append(f'<div class="src">{esc(it["source"])}</div>')
            body.append(f'<p class="q-text">{esc(it["sentence"])}</p>')
            body.append(choices_html(it.get("choices")))
            body.append(ans_html(it.get("answer"), it.get("explanation")))
            body.append("</div>")
        body.append("</section>")
    info = write_page(slug, title, f"全{len(items)}問（答え・解説つき）", body)
    info.update({"color": "c-eng", "meta": f"全{len(items)}問"})
    return info


def build_reading_drill(rel: str, slug: str, title: str) -> dict:
    return build_reading_page(load(rel)["drills"], slug, title)


def build_reading_oit() -> list:
    drills = load(READING_OIT_FILE)["drills"]
    by_year = {}
    for it in drills:
        m = re.search(r"(19|20)\d{2}", it.get("source", ""))
        year = m.group(0) if m else "その他"
        by_year.setdefault(year, []).append(it)
    return [build_reading_page(by_year[y], f"drill-eng-reading-oit-{y}",
                               f"英語 長文ドリル（大工大 {y}）")
            for y in sorted(by_year)]


def build_chem_cards() -> dict:
    cards = load("subject-drills/chem-cards.json")["cards"]
    body = ['<section class="blk">']
    for c in cards:
        body.append(
            '<div class="item">'
            f'<span class="term">{esc(c["front"])}</span>'
            f'<div class="body">{esc(c["back"])}</div>'
            "</div>"
        )
    body.append("</section>")
    info = write_page("drill-chem-cards", "化学 用語カード", f"全{len(cards)}枚", body)
    info.update({"color": "c-chem", "meta": f"全{len(cards)}枚"})
    return info


def build_vocab_cards() -> dict:
    """vocab-cards-tagged.json は base+extra+ippan の統合版（537枚・重複なし）。"""
    cards = load("eng-drills/vocab-cards-tagged.json")["cards"]
    tags = []
    for c in cards:
        t = c.get("tag") or "単語"
        if t not in tags:
            tags.append(t)
    body = []
    for t in tags:
        group = [c for c in cards if (c.get("tag") or "単語") == t]
        body.append('<section class="blk">')
        body.append(f"<h2>{html.escape(t)}（{len(group)}）</h2>")
        for c in group:
            ex = f'<br><span class="ex">{esc(c["example"])}</span>' if c.get("example") else ""
            body.append(
                '<div class="item">'
                f'<span class="term">{esc(c["en"])}</span>'
                f'<div class="body">{esc(c["ja"])}{ex}</div>'
                "</div>"
            )
        body.append("</section>")
    info = write_page("drill-eng-vocab", "英語 単語・熟語カード", f"全{len(cards)}枚", body)
    info.update({"color": "c-eng", "meta": f"全{len(cards)}枚"})
    return info


def build_grammar_points() -> dict:
    points = load("eng-drills/grammar-points.json")["points"]
    body = ['<section class="blk">']
    for p in points:
        ex = ""
        if p.get("example_en"):
            ex = (f'<br><span class="ex">例：{esc(p["example_en"])}'
                  f'（{esc(p.get("example_ja"))}）</span>')
        pit = ""
        if p.get("pitfall"):
            pit = f'<div class="body">⚠ 注意：{esc(p["pitfall"])}</div>'
        body.append(
            '<div class="item">'
            f'<span class="term">{esc(p["title"])}</span>'
            f'<div class="body">{esc(p["rule"])}{ex}</div>'
            f"{pit}</div>"
        )
    body.append("</section>")
    info = write_page("drill-eng-grammar-points", "英語 文法ワンポイント",
                      f"全{len(points)}項目", body)
    info.update({"color": "c-eng", "meta": f"全{len(points)}項目"})
    return info


DAILY_SUBJECTS = [
    ("math", "数学", "c-math"),
    ("eng", "英語", "c-eng"),
    ("chem", "化学", "c-chem"),
    ("jpn", "国語", "c-jpn"),
]


def build_daily_sheets() -> list:
    """daily-*.json を subject-drills/ と eng-drills/ から自動検出（新しい順）。"""
    found = []
    for d in (SUBJ_DIR, ENG_DIR):
        for path in sorted(d.glob("daily-*.json")):
            m = re.match(r"daily-(\d{4})-(\d{2})-(\d{2})-([a-z]+)", path.name)
            if not m:
                continue
            found.append((path, m))
    found.sort(key=lambda x: x[0].name, reverse=True)
    infos = []
    for path, m in found:
        y, mo, da, subj = m.groups()
        subj_ja, color = "問題", "c-math"
        for key, ja, col in DAILY_SUBJECTS:
            if subj.startswith(key):
                subj_ja, color = ja, col
                break
        data = json.loads(path.read_text(encoding="utf-8"))
        items = data["items"]
        topics = []
        for it in items:
            t = it.get("topic")
            if t and t not in topics:
                topics.append(t)
        topic_str = "・".join(topics) if topics else subj_ja
        slug = f"drill-daily-{y}-{mo}-{da}-{subj}"
        title = f"毎日の問題シート {int(y)}年{int(mo)}月{int(da)}日（{topic_str}）"
        # items形式として描画（build_items_drill と同じ流れを直接使う）
        body = [DRILL_TOOLS]
        no = 0
        for t in (topics or ["問題"]):
            body.append('<section class="blk">')
            body.append(f"<h2>{html.escape(t)}</h2>")
            for it in items:
                if topics and (it.get("topic") or "問題") != t:
                    continue
                no += 1
                body.append('<div class="q">')
                body.append(f'<span class="q-no">Q{no}</span>')
                body.append(f'<p class="q-text">{esc(it["question"])}</p>')
                body.append(choices_html(it.get("choices")))
                body.append(ans_html(it.get("answer"), it.get("explanation")))
                body.append("</div>")
            body.append("</section>")
        # 印刷用PDF（daily-YYYY-MM-DD-<subj>.pdf があればコピー対象として渡す）
        pdf_rel = None
        for cand in sorted(PDF_DIR.glob(f"daily-{y}-{mo}-{da}-*.pdf")):
            if "answer" not in cand.name:
                pdf_rel = str(cand)
                break
        info = write_page(slug, title, f"全{len(items)}問（答え・解説つき）", body,
                          pdf_rel=pdf_rel)
        info.update({"color": color, "meta": f"{int(mo)}/{int(da)} ・ 全{len(items)}問"})
        infos.append(info)
    return infos


# --- インデックス --------------------------------------------------------------

def build_index(sheet_infos: dict, drill_groups: list) -> None:
    def card(info):
        return (
            f'<a class="card {info["color"]}" href="{info["slug"]}.html">'
            f'<div class="t">{html.escape(info["title"])}</div>'
            f'<div class="m">{html.escape(info["meta"])}</div></a>'
        )

    parts = [PAGE_HEAD.format(title="受験勉強サポート 参考資料・頻出まとめ＋ドリル")]
    parts.append('<header class="site"><h1>📚 参考資料・頻出まとめ＋ドリル</h1>'
                 "<p>近畿大学・大阪工業大学の受験対策まとめとドリル。"
                 "ダウンロードなしで、そのままブラウザで読めます・解けます。</p></header>")
    parts.append(APP_LINK)
    parts.append('<h2 class="group">📖 まとめ集（公式・慣用句・表現・文法）</h2>')
    parts.append('<div class="cards">')
    parts += [card(sheet_infos[s]) for s in
              ("math-formulas", "chem-formulas", "jpn-idioms",
               "eng-expressions", "eng-grammar")]
    parts.append("</div>")
    parts.append('<h2 class="group">🎯 大学別 頻出まとめ（近大）</h2>')
    parts.append('<div class="cards">')
    parts += [card(sheet_infos[s]) for s in ("kindai-math", "kindai-eng", "kindai-chem")]
    parts.append("</div>")
    parts.append('<h2 class="group">🎯 大学別 頻出まとめ（大工大）</h2>')
    parts.append('<div class="cards">')
    parts += [card(sheet_infos[s]) for s in ("oit-math", "oit-eng", "oit-chem")]
    parts.append("</div>")
    for heading, infos in drill_groups:
        if not infos:
            continue
        parts.append(f'<h2 class="group">{html.escape(heading)}</h2>')
        parts.append('<div class="cards">')
        parts += [card(i) for i in infos]
        parts.append("</div>")
    parts.append(PAGE_FOOT)
    (HERE / "index.html").write_text("\n".join(parts), encoding="utf-8")


def main() -> None:
    (HERE / "style.css").write_text(CSS, encoding="utf-8")
    pdf_out = HERE / "pdf"
    pdf_out.mkdir(exist_ok=True)

    sheet_infos = {}
    for json_name, slug, _group, color in SHEETS:
        sheet_infos[slug] = build_sheet(json_name, slug, color)
        pdf_src = PDF_DIR / json_name.replace(".json", ".pdf")
        if pdf_src.exists():
            shutil.copy2(pdf_src, pdf_out / pdf_src.name)

    item_infos = {}
    for rel, slug, title, color in ITEM_DRILLS:
        item_infos[slug] = build_items_drill(rel, slug, title, color)

    chem_cards = build_chem_cards()
    vocab = build_vocab_cards()
    grammar_pts = build_grammar_points()

    cloze_infos = [build_cloze_drill(rel, slug, title)
                   for rel, slug, title in CLOZE_DRILLS]
    cloze_infos += build_cloze_oit()

    order_infos = [build_order_drill(rel, slug, title)
                   for rel, slug, title in ORDER_DRILLS]

    reading_infos = [build_reading_drill(rel, slug, title)
                     for rel, slug, title in READING_DRILLS]
    reading_infos += build_reading_oit()

    daily_infos = build_daily_sheets()
    # 毎日のシートの印刷用PDFも pdf/ へコピー
    for info in daily_infos:
        m = re.match(r"drill-daily-(\d{4}-\d{2}-\d{2})-", info["slug"])
        if m:
            for cand in sorted(PDF_DIR.glob(f"daily-{m.group(1)}-*.pdf")):
                if "answer" not in cand.name:
                    shutil.copy2(cand, pdf_out / cand.name)

    drill_groups = [
        ("✏️ ドリル：数学", [item_infos[s] for s in (
            "drill-math-basic", "drill-math-standard", "drill-math-advanced",
            "drill-math3c-basic", "drill-math3c-advanced")]),
        ("✏️ ドリル：化学・国語", [
            item_infos["drill-chem-standard"], item_infos["drill-chem-advanced"],
            chem_cards, item_infos["drill-jpn"]]),
        ("✏️ ドリル：英語 基礎・カード", [
            item_infos["drill-eng-basic-grammar"], grammar_pts, vocab]),
        ("✏️ ドリル：英語 穴埋め（会話・文法）", cloze_infos),
        ("✏️ ドリル：英語 並べ替え", order_infos),
        ("✏️ ドリル：英語 長文", reading_infos),
        ("📅 毎日の問題シート", daily_infos),
    ]
    build_index(sheet_infos, drill_groups)
    (HERE / ".nojekyll").write_text("", encoding="utf-8")
    n_drill_pages = (len(item_infos) + 3 + len(cloze_infos) + len(order_infos)
                     + len(reading_infos) + len(daily_infos))
    print(f"built: index + {len(sheet_infos)} sheets + {n_drill_pages} drill pages")


if __name__ == "__main__":
    main()
