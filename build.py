#!/usr/bin/env python3
"""受験勉強サポート 参考資料・頻出まとめ Web版ビルダー

~/workspace/study-support-brother/reference/ のJSON（11点）から
静的サイト一式をこのフォルダに生成する。再生成は `python3 build.py`。
印刷用PDFは print-pdfs/ から pdf/ へコピーし、補助リンクとして置く。
"""
import html
import json
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
REF_DIR = Path.home() / "workspace/study-support-brother/reference"
PDF_DIR = Path.home() / "workspace/study-support-brother/print-pdfs"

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
.pdf-link{margin:22px 0 0;font-size:.92rem}
.pdf-link a{color:var(--eng)}
footer.site{margin-top:36px;text-align:center;color:var(--muted);font-size:.82rem}
@media (max-width:560px){
  header.site h1{font-size:1.4rem}
  h1.sheet{font-size:1.3rem}
  .wrap{padding:14px 12px 40px}
}
@media print{
  body{background:#fff}
  .wrap{max-width:none;padding:0}
  .backlink,.pdf-link{display:none}
  section.blk{border:1px solid #bbb;break-inside:avoid-page}
  .item{break-inside:avoid}
  a{color:var(--ink);text-decoration:none}
}
"""

PAGE_HEAD = """<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<link rel="stylesheet" href="style.css">
</head>
<body>
<div class="wrap">
"""

PAGE_FOOT = """<footer class="site">受験勉強サポート（近大・大工大）参考資料</footer>
</div>
</body>
</html>
"""


def esc(text: str) -> str:
    return html.escape(text).replace("\n", "<br>")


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
            "n_items": n_items, "n_sections": len(data["sections"])}


def build_index(infos: dict) -> None:
    def card(info):
        return (
            f'<a class="card {info["color"]}" href="{info["slug"]}.html">'
            f'<div class="t">{html.escape(info["title"])}</div>'
            f'<div class="m">{info["n_sections"]}単元 ・ 全{info["n_items"]}項目</div></a>'
        )

    parts = [PAGE_HEAD.format(title="受験勉強サポート 参考資料・頻出まとめ")]
    parts.append('<header class="site"><h1>📚 参考資料・頻出まとめ</h1>'
                 "<p>近畿大学・大阪工業大学の受験対策まとめ。"
                 "ダウンロードなしで、そのままブラウザで読めます。</p></header>")
    parts.append('<h2 class="group">📖 まとめ集（公式・慣用句・表現・文法）</h2>')
    parts.append('<div class="cards">')
    parts += [card(infos[s]) for s in
              ("math-formulas", "chem-formulas", "jpn-idioms",
               "eng-expressions", "eng-grammar")]
    parts.append("</div>")
    parts.append('<h2 class="group">🎯 大学別 頻出まとめ（近大）</h2>')
    parts.append('<div class="cards">')
    parts += [card(infos[s]) for s in ("kindai-math", "kindai-eng", "kindai-chem")]
    parts.append("</div>")
    parts.append('<h2 class="group">🎯 大学別 頻出まとめ（大工大）</h2>')
    parts.append('<div class="cards">')
    parts += [card(infos[s]) for s in ("oit-math", "oit-eng", "oit-chem")]
    parts.append("</div>")
    parts.append(PAGE_FOOT)
    (HERE / "index.html").write_text("\n".join(parts), encoding="utf-8")


def main() -> None:
    (HERE / "style.css").write_text(CSS, encoding="utf-8")
    pdf_out = HERE / "pdf"
    pdf_out.mkdir(exist_ok=True)
    infos = {}
    for json_name, slug, _group, color in SHEETS:
        infos[slug] = build_sheet(json_name, slug, color)
        pdf_src = PDF_DIR / json_name.replace(".json", ".pdf")
        if pdf_src.exists():
            shutil.copy2(pdf_src, pdf_out / pdf_src.name)
    build_index(infos)
    (HERE / ".nojekyll").write_text("", encoding="utf-8")
    print(f"built: index + {len(infos)} sheets")


if __name__ == "__main__":
    main()
