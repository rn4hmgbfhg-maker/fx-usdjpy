# -*- coding: utf-8 -*-
"""運用ボードの画面部品（2027-01-01 全面改修・落合さん依頼「見やすく、使いやすい、実績を踏まえて」）

dashboard_web.py から呼ぶ表示専用の部品。売買判定・数量・損益の計算はここではしない
（値は dashboard_web.py／track_record.py／risk.py が出したものを並べるだけ）。

  TOKENS / UI_CSS … 配色と追加の見た目（デジタル庁デザインシステムの色・Noto Sans JP・14px以上）
  gauge / tile    … 建玉の位置を1本の物差しで見せるタイル
  rec_line        … 「実績 14回中2勝」の1行（今日の発注・タイルで共用）
  record_card     … 成績タブの先頭「実績の点検」
  UI_JS           … タブ切り替え・鮮度表示・値のコピー・済み印
"""
import html

# 既存の変数名のまま値だけを差し替える（JS が書き出す HTML・スキャル欄の CSS もこの変数を使うため）
_LIGHT = """
  color-scheme: light;
  --ground:#F2F2F2; --panel:#FFFFFF; --raised:#F2F2F2; --chipbg:#F2F2F2;
  --line:#CCCCCC; --line-strong:#767676;
  --ink:#1A1A1A; --sub:#4D4D4D;
  --navy:#0017C1; --gold:#806300;
  --act:#FFD43D; --act-ink:#1A1A1A; --act-bg:#FBF5E0;
  --buy:#AC3E00; --buy-bg:#FFEEE2; --sell:#006173; --sell-bg:#E9F7F9;
  --up:#115A36; --down:#CE0000; --up-bg:#C2E5D1; --down-bg:#FFDADA;
  --info-bg:#E8F1FE; --info-ink:#00118F;
  --warn-bg:#FBF5E0; --warn-ink:#604B00; --warn-line:#B78F00;
  --alert-bg:#FDEEEE; --alert-ink:#A90000; --alert-line:#FF7171;
  --btn:#0017C1; --btn-ink:#FFFFFF; --focus:#0017C1;
  --pair-uj:#0017C1; --pair-eu:#115A36; --pair-ej:#8B3200; --pair-gj:#5109AD;"""
_DARK = """
  color-scheme: dark;
  --ground:#1A1A1A; --panel:#333333; --raised:#4D4D4D; --chipbg:#4D4D4D;
  --line:#666666; --line-strong:#B3B3B3;
  --ink:#F2F2F2; --sub:#E6E6E6;
  --navy:#C5D7FB; --gold:#FFE380;
  --act:#FFD43D; --act-ink:#1A1A1A; --act-bg:#4D4D4D;
  --buy:#FFC199; --buy-bg:#541E00; --sell:#99F2FF; --sell-bg:#003741;
  --up:#9BD4B5; --down:#FFBBBB; --up-bg:#0C472A; --down-bg:#850000;
  --info-bg:#000060; --info-ink:#D9E6FF;
  --warn-bg:#604B00; --warn-ink:#FFF0B3; --warn-line:#D2A400;
  --alert-bg:#620000; --alert-ink:#FFDADA; --alert-line:#FF7171;
  --btn:#C5D7FB; --btn-ink:#000060; --focus:#C5D7FB;
  --pair-uj:#C5D7FB; --pair-eu:#9BD4B5; --pair-ej:#FFC199; --pair-gj:#DDC2FF;"""

TOKENS = (
    "/* ===== トークン（デジタル庁デザインシステムの色。暗い値は :not([data-theme=\"light\"]) で守る） ===== */\n"
    ":root {" + _LIGHT + """
  --f-ui:"Noto Sans JP",-apple-system,BlinkMacSystemFont,"Hiragino Sans","Yu Gothic UI",Meiryo,sans-serif;
  --f-num:"Noto Sans JP",-apple-system,BlinkMacSystemFont,"Hiragino Sans","Yu Gothic UI",Meiryo,sans-serif;
  --f-slip:"Noto Sans Mono","Noto Sans JP","Osaka-Mono","MS Gothic",ui-monospace,Menlo,monospace;
  --fs-cap:.875rem; --fs-note:.875rem; --fs-body:1rem; --fs-lead:1.125rem;
  --fs-h2:1.5rem; --fs-xl:1.5rem; --fs-key:1.5rem; --fs-hero:2rem;
  --lh-body:1.7; --lh-tight:1.5;
  --s1:4px; --s2:8px; --s3:12px; --s4:16px; --s5:24px; --s6:40px; --s7:64px;
  --r1:4px; --r2:8px; --r3:12px;
}
@media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) {""" + _DARK + """
} }
:root[data-theme="dark"] {""" + _DARK + """
}
""")

UI_CSS = """
/* ===== 2027-01-01 画面の作り直し ===== */
body{font-feature-settings:"tnum" 1}
h1,h2,h3,h4{font-weight:700}
.wrap{max-width:1120px}
header.top h1{font-size:1.25rem;font-weight:700}
.inst-l{letter-spacing:0}
.inst-row{gap:0;background:var(--panel);border:1px solid var(--line);border-radius:var(--r3);overflow:hidden;grid-template-columns:repeat(5,minmax(0,1fr))}
.inst{border:0;border-radius:0;box-shadow:-1px 0 0 var(--line),0 -1px 0 var(--line);padding:var(--s3) var(--s4)}
header.top .rate,header.top .inst.sub .rate,header.top .inst.eq .eqv{font-size:1.5rem;font-weight:700;line-height:1.4;letter-spacing:0}
@media (max-width:900px){.inst-row{grid-template-columns:repeat(2,minmax(0,1fr))} .inst.eq{grid-column:1/-1}}
@media (max-width:559px){header.top .rate,header.top .inst.sub .rate,header.top .inst.eq .eqv{font-size:1.25rem} .inst{padding:var(--s2) var(--s3)}}
.abtn.live{background:var(--down);color:var(--panel);min-height:44px}
.abtn{min-height:44px;border-radius:var(--r2)}
.dlv .pill,.dlv-l{font-weight:400}
#fresh{margin:0}

/* タブ */
nav.jump{gap:0;margin-bottom:var(--s5);padding-top:0;padding-bottom:0;border-bottom:1px solid var(--line-strong)}
nav.jump a{min-height:52px;padding:0 var(--s4);border:0;border-bottom:4px solid transparent;border-radius:0;background:none;color:var(--sub);font-size:1rem;font-weight:700}
nav.jump a:hover{color:var(--navy);text-decoration:underline;text-underline-offset:4px}
nav.jump a[aria-current]{color:var(--navy);border-bottom-color:var(--navy)}
nav.jump .cnt{font-weight:700}
.tabbed .grid > [data-t]:not(.on){display:none}
.tabbed .grid > h2.grp{display:none}
.tabbed #inbox:not(.on){display:none}
.tabbed .grid:not(:has(> .on:not(h2))){display:none}
/* AI分析の材料を集める間だけ、全タブを開いた状態にする（boardText） */
.reading .grid > [data-t]:not(.on),.reading .grid > h2.grp{display:block}
.reading .grid{display:grid}

/* 今日の発注 */
.verdict{margin:0;font-size:1.5rem;font-weight:700;line-height:1.5}
.verdict small{display:block;font-size:1rem;font-weight:400;color:var(--sub)}
.today.has-act{box-shadow:none;border:2px solid var(--ink)}
.todo-h{margin:var(--s4) 0 0;font-size:1rem;font-weight:700}
.todo-row,.todo-row.act{grid-template-columns:5.5rem minmax(0,1fr) auto;grid-template-areas:"pair sys st" "what what what" "px px px" "rec rec rec";gap:var(--s1) var(--s3);padding:var(--s4) 0}
.todo-row .rec{grid-area:rec}
.todo-row > .done-b{grid-area:st;justify-self:end}
.todo-row.act{border:0;margin-top:var(--s2);padding:var(--s4);background:var(--act-bg);border-radius:var(--r2)}
.todo-row.act:first-child{padding-top:var(--s4)}
.todo-row.act.fin{background:var(--chipbg)}
.todo-row.act.fin .todo-what,.todo-row.act.fin .todo-px{text-decoration:line-through;color:var(--sub)}
.todo-sys{font-size:1rem}
.todo-what{font-size:1rem}
.todo-px{gap:var(--s2) var(--s4);align-items:center}
.todo-px .cp{display:inline-flex;align-items:center;gap:var(--s2);min-height:44px;padding:0 var(--s3);border:1px solid var(--line-strong);border-radius:var(--r2);background:var(--panel);color:var(--ink);font-family:inherit;font-size:1.25rem;font-weight:700;cursor:pointer}
.todo-px .cp::after{content:"コピー";font-size:.875rem;font-weight:400;color:var(--navy)}
.todo-px .cp.ok::after{content:"コピー済";color:var(--up)}
@media (min-width:900px){.todo-row:not(.act){grid-template-columns:5.5rem 12rem minmax(0,1fr) auto;grid-template-areas:"pair sys what px" ". . rec px"} .todo-row:not(.act) .todo-what{font-size:1rem;color:var(--ink)} .todo-row:not(.act) > .state{display:none}}
.waits{margin:0;color:var(--sub)}
.grid > .orderbox.half pre.order{font-size:.875rem;white-space:pre-wrap;overflow-wrap:anywhere}
pre.order{font-size:.875rem;border-left-width:1px}

/* 実績の1行と評価の札 */
.rec{display:flex;flex-wrap:wrap;align-items:center;gap:var(--s1) var(--s2);font-size:.875rem;color:var(--sub)}
.jd{display:inline-flex;align-items:center;padding:0 var(--s2);border:1px solid;border-radius:var(--r1);font-size:.875rem;font-weight:700;white-space:nowrap}
.jd.bad{background:var(--alert-bg);color:var(--alert-ink)} .jd.watch{background:var(--warn-bg);color:var(--warn-ink)}
.jd.good{background:var(--up-bg);color:var(--up)} .jd.few{background:var(--panel);color:var(--sub);border-style:dashed}

/* 建玉のタイル */
.tile.need{box-shadow:none;border:2px solid var(--ink)}
.tile.side-buy,.tile.side-sell{border-left-width:1px;border-left-color:var(--line)}
.tile-h h3{font-size:1.25rem}
.tile-top{display:flex;flex-wrap:wrap;align-items:flex-end;justify-content:space-between;gap:var(--s2) var(--s4)}
.tile-top .l{display:grid;gap:var(--s1)}
.tile-top .pnl{font-size:1.75rem;font-weight:700;line-height:1.3;text-align:right}
.tile-top .pnl small{display:block;font-size:.875rem;font-weight:400;color:var(--sub)}
.tile .action{font-size:1rem;font-weight:700} .tile .action::before{display:none}
.g{display:grid;gap:var(--s2)}
.g-t{position:relative;height:16px;margin:var(--s2) 8px;border-radius:var(--r1);background:var(--chipbg)}
.g-t i{position:absolute;top:0;bottom:0}
.g-t .risk{background:var(--down-bg)} .g-t .room{background:var(--up-bg)} .g-t .gain{background:var(--up)} .g-t .loss{background:var(--down)}
.g-t b{position:absolute;top:-4px;bottom:-4px;width:4px;margin-left:-2px;background:var(--ink)}
.g-t b.now{width:16px;height:16px;top:0;bottom:auto;margin-left:-8px;border:4px solid var(--panel);border-radius:50%;box-shadow:0 0 0 2px var(--ink)}
.g-v{display:grid;grid-template-columns:repeat(auto-fit,minmax(5.5rem,1fr));gap:var(--s2)}
.g-v span{display:grid;font-size:.875rem;color:var(--sub)}
.g-v b{font-size:1.125rem;color:var(--ink)}
.g-v .now b{text-decoration:underline;text-decoration-thickness:2px;text-underline-offset:4px}
.brief{margin:0;font-size:1rem}
small{font-size:.875rem !important}
.fbox.guide.uj,.fbox.guide.eu,.fbox.guide.ej,.fbox.guide.gj{border-left:1px solid var(--line)}
@media (max-width:559px){.todo-row.act{grid-template-areas:"pair pair st" "sys sys sys" "what what what" "px px px" "rec rec rec"} header.top h1 small{display:none}}
.tile.ej,.tile.gj{grid-column:1/-1}
.tile:not(.side-buy):not(.side-sell){align-self:start}
footer{max-width:none}
.kpi .v small{font-size:.875rem}
details.more{padding-top:var(--s2);border-top:1px solid var(--line)}
details.more > summary{min-height:44px;display:flex;align-items:center;font-size:1rem}
details.more > * + *{margin-top:var(--s2)}
.tile .chips{border-top:0}
.fbox.guide{border-style:solid;border-color:var(--line)}
.exit,.fbox.key,.card h4,h4.fh{border-left:0;padding-left:0}
.exit{padding:var(--s2) var(--s3);border-radius:var(--r2)} .fbox.key{padding:var(--s3)}
.card h4,h4.fh{font-size:1.125rem}

/* 実績の点検 */
.find{margin:0;font-size:1.5rem;font-weight:700;line-height:1.5}
.rec-g{display:grid;grid-template-columns:minmax(0,1fr);gap:var(--s5)}
@media (min-width:900px){.rec-g{grid-template-columns:minmax(0,5fr) minmax(0,7fr)}}
.mon{list-style:none;margin:0;padding:0;display:grid;gap:var(--s2)}
.mon li{display:grid;grid-template-columns:4.5rem minmax(0,1fr) 8.5rem;align-items:center;gap:var(--s2)}
.mon .b{height:20px;background:var(--chipbg);border-radius:var(--r1);overflow:hidden}
.mon .b i{display:block;height:100%}
.mon .b i.up{background:var(--up)} .mon .b i.down{background:var(--down)}
.mon .v{text-align:right;font-weight:700} .mon .v small{display:block;font-weight:400;color:var(--sub);font-size:.875rem;line-height:1.4}
.both{display:grid;grid-template-columns:minmax(0,1fr);gap:var(--s4)}
@media (min-width:720px){.both{grid-template-columns:repeat(2,minmax(0,1fr))}}
.both ul{margin:var(--s2) 0 0;padding-left:1.25em}.both li + li{margin-top:var(--s2)}
table.cmp{font-size:1rem} table.cmp th{font-size:.875rem;white-space:normal;vertical-align:bottom;background:var(--info-bg);color:var(--ink)}
table.cmp td b{font-weight:700} table.cmp td small{display:block;color:var(--sub);font-size:.875rem;white-space:normal}
@media (max-width:719px){table.cmp thead{display:none} table.cmp tr{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));padding:var(--s3);border-bottom:1px solid var(--line)} table.cmp td{border:0;padding:var(--s1) 0;text-align:left;white-space:normal} table.cmp td:first-child{grid-column:1/-1} table.cmp td::before{content:attr(data-l);display:block;font-size:.875rem;color:var(--sub)} table.cmp td:first-child::before{display:none}}
.sysbar li{grid-template-columns:5.5rem minmax(0,1fr) auto}
.bar{border-radius:var(--r1)} .bar i.up,.bar i.down{border-radius:0}
.ib-pin{min-width:32px;min-height:32px;padding:0;border:0;background:none;color:var(--sub);vertical-align:middle;display:inline-grid;place-items:center}
.ib-pin svg{width:18px;height:18px}
.ib-pin:hover{color:var(--navy)}
.ib-chips button,.ib-tpl button,.sc-tabs button{min-height:40px;font-weight:400}
.sc-tabs button[aria-pressed="true"],.ib-chips button[aria-pressed="true"]{font-weight:700}
.sc-sig{border-left-width:1px}
.ticket .t-head{border-left-width:0}
.sc-svg .ax,.sc-svg .pt,.sc-eq .ax,.sc-eq .lb{font-size:14px}
svg.spark{height:200px}
"""


def yen(v):
    return f"{v:+,.0f}円".replace("-", "−")


def rec_line(row):
    """「実績 14回中2勝 −59,363円」＋評価の札。row は track_record.build()["行"] の1件。"""
    if not row:
        return ""
    lv = row["実績"]
    if not lv["件数"]:
        txt = "実績 決済なし"
    else:
        txt = f'実績 {lv["件数"]}回中{lv["勝ち"]}勝 {yen(lv["合計"])}'
    return (f'<span class="rec"><span class="jd {row["種類"]}">{html.escape(row["評価"])}</span>'
            f'{txt}</span>')


def gauge(pos, entry, now, stop, tp=None, dec=3):
    """建玉の位置。左が安い・右が高い。逆指値〜建値〜いま〜利確を1本の線に置く。"""
    if not pos or entry in (None, "") or now in (None, ""):
        return ""
    e, n = float(entry), float(now)
    s = float(stop) if stop else None
    t = float(tp) if tp else None
    pts = [x for x in (e, n, s, t) if x is not None]
    lo, hi = min(pts), max(pts)
    if hi <= lo:
        return ""

    def x(v):
        return (v - lo) / (hi - lo) * 100

    def seg(a, b, cls):
        a, b = sorted((a, b))
        return f'<i class="{cls}" style="left:{x(a):.1f}%;width:{x(b) - x(a):.1f}%"></i>'
    bars = ""
    if s is not None and (e - s) * pos > 0:
        bars += seg(s, e, "risk")
    if t is not None and (t - n) * pos > 0:
        bars += seg(n, t, "room")
    bars += seg(e, n, "gain" if (n - e) * pos >= 0 else "loss")
    marks = "".join(f'<b style="left:{x(v):.1f}%"></b>' for v in (s, e, t) if v is not None)
    marks += f'<b class="now" style="left:{x(n):.1f}%"></b>'
    vals = [(s, "逆指値", ""), (e, "建値", ""), (n, "いま ●", "now"), (t, "利確", "")]
    cells = "".join(f'<span class="{c}">{k}<b>{v:.{dec}f}</b></span>'
                    for v, k, c in sorted((y for y in vals if y[0] is not None), key=lambda y: y[0]))
    return f'<div class="g"><div class="g-t" aria-hidden="true">{bars}{marks}</div><div class="g-v">{cells}</div></div>'


def tile(cls, name, badges, params, act_cls, act, pos_html, pnl, gauge_html, brief, more, rec):
    """システム1つ分のタイル。ふだん見る数字だけを表に出し、残りは「詳しい数字」に畳む。"""
    pnl_html = ""
    if pnl is not None:
        pnl_html = (f'<div class="pnl {"up" if pnl >= 0 else "down"}"><small>含み損益</small>'
                    f'{yen(pnl)}</div>')
    brief_html = f'<p class="brief">{brief}</p>' if brief else ""
    return (f'<article class="{cls}"><div class="tile-h"><h3>{html.escape(name)}</h3>{badges}</div>'
            f'<div class="tile-top"><div class="l">{pos_html}<span class="action {act_cls}">{html.escape(act)}</span></div>'
            f'{pnl_html}</div>{gauge_html}{brief_html}{rec_line(rec)}'
            f'<details class="more" data-ai><summary>詳しい数字</summary><p class="params">{params}</p>{more}</details></article>')


def _pct(v):
    return "—" if v is None else f"{v:.0%}"


def _pf(v, none="—"):
    return none if v is None else f"{v:.2f}"


def record_card(tr, unreal=None):
    """成績タブの先頭「実績の点検」。数字はすべて track_record.build() の値。"""
    al = tr["全体"]
    if not al["件数"]:
        return ""
    months = tr["月"]
    bad_m = sum(1 for _, v, _n in months if v < 0)
    tail = ("どの月も赤字です。" if bad_m == len(months) else
            f"{len(months)}か月のうち{bad_m}か月が赤字です。" if bad_m else "赤字の月はありません。")
    mx = max(abs(v) for _, v, _n in months) or 1
    mon = "".join(
        f'<li><span>{m.replace("-", "/")}</span><span class="b"><i class="{"up" if v >= 0 else "down"}" '
        f'style="width:{abs(v) / mx * 100:.0f}%"></i></span>'
        f'<span class="v">{yen(v)}<small>{n}回</small></span></li>' for m, v, n in months)
    rows = ""
    yet = [r["システム"] for r in tr["行"] if not r["実績"]["件数"]]
    for r in tr["行"]:
        lv, ve = r["実績"], r["検証"] or {}
        if not lv["件数"]:
            continue
        sp = ve.get("同期間") or {}
        rows += (
            f'<tr><td><b>{html.escape(r["システム"])}</b> <span class="jd {r["種類"]}">{r["評価"]}</span>'
            f'<small>{html.escape(r["理由"])}</small></td>'
            f'<td class="n" data-l="実績の損益"><b class="{"up" if lv["合計"] >= 0 else "down"}">{yen(lv["合計"]) if lv["件数"] else "—"}</b>'
            f'<small>{lv["件数"]}回・{lv["勝ち"]}勝</small></td>'
            f'<td class="n" data-l="勝率 実績／検証">{_pct(lv["勝率"])}／{_pct(ve.get("勝率"))}</td>'
            f'<td class="n" data-l="PF 実績"><b>{_pf(lv["PF"]) if lv["件数"] else "—"}</b></td>'
            f'<td class="n" data-l="PF 同じ期間の検証">{_pf(sp.get("PF")) if sp.get("件数") else "—"}</td>'
            f'<td class="n" data-l="PF 長期の検証">{_pf(ve.get("PF"))}</td></tr>')
    # 文章は数字の条件がそろった時だけ出す（当てはまらなくなったら自動で消える）
    say, but = [], []
    same = [r for r in tr["行"] if ((r["検証"] or {}).get("同期間") or {}).get("件数")]
    lose = [r for r in same if (r["検証"]["同期間"]["PF"] or 9) < 1]
    if same and len(lose) == len(same) and al["合計"] < 0:
        say.append(f'同じ期間の値動きに同じ設定を当てはめた検証でも、{len(same)}つすべてでPFが1を下回ります。'
                   '転記や運用の間違いより、いまの相場と手法が合っていないことが主な原因と読めます【これは推測です】。')
    day = [r for r in tr["行"] if r["システム"] in ("長期トレンド", "短期スイング")]
    dsum = sum(r["実績"]["合計"] for r in day)
    if al["合計"] < 0 and dsum / al["合計"] > 0.5:
        say.append(f'損失の{dsum / al["合計"]:.0%}は、日足の長期トレンドと短期スイングの2つです'
                   f'（{sum(r["実績"]["件数"] for r in day)}回中{sum(r["実績"]["勝ち"] for r in day)}勝）。')
    w = tr["理由別"]
    if all(k in w for k in ("tp", "stop", "signal")):
        say.append(f'利確まで届いた{w["tp"]["件数"]}回で{yen(w["tp"]["合計"])}。逆指値の{w["stop"]["件数"]}回で'
                   f'{yen(w["stop"]["合計"])}、反対シグナルの{w["signal"]["件数"]}回で{yen(w["signal"]["合計"])}です。')
    main4 = [r for r in tr["行"] if r["検証"] and r["検証"].get("同期間")]
    if main4 and all((r["検証"]["PF"] or 0) > 1 for r in main4):
        but.append("長期の検証では" + "、".join(f'{r["システム"]}{r["検証"]["PF"]:.2f}' for r in main4)
                   + "と、どれもPFは1を超えています。一時的な不調の可能性も残ります。")
    if day and sum(r["実績"]["件数"] for r in day) < 40:
        but.append("日足の2つは決済の回数がまだ少なく、数回の大きな勝ちで結果が変わる設計です。")
    if unreal:
        but.append(f'決済前の建玉に、ドル円だけで{yen(unreal)}の含み損益があります（上の合計には入っていません）。')
    li = "".join(f"<li>{s}</li>" for s in say)
    bi = "".join(f"<li>{s}</li>" for s in but)
    return (
        '<section class="card span2" id="record"><div class="card-head"><h3>実績の点検</h3>'
        f'<span class="params">{tr["開始"].replace("-", "/")} から {tr["最終"].replace("-", "/")} までに決済した全取引</span></div>'
        f'<p class="find">{len(months)}か月・{al["件数"]}回の決済で{yen(al["合計"])}。{tail}</p>'
        f'<div class="rec-g"><div><h4>月ごとの損益</h4><ul class="mon">{mon}</ul></div>'
        f'<div class="both"><div><h4>数字から言えること</h4><ul>{li}</ul></div>'
        f'<div><h4>反対の見方</h4><ul>{bi}</ul></div></div></div>'
        '<h4>検証どおりに動いているか</h4>'
        '<div class="tablewrap"><table class="cmp"><thead><tr><th>システム</th><th class="n">実績の損益</th>'
        '<th class="n">勝率<br>実績／検証</th><th class="n">PF<br>実績</th><th class="n">PF<br>同じ期間の検証</th>'
        f'<th class="n">PF<br>長期の検証</th></tr></thead><tbody>{rows}</tbody></table></div>'
        + (f'<p class="waits">まだ決済がないシステム: {html.escape("、".join(yet))}</p>' if yet else "") +
                '<p class="note">PF＝利益の合計÷損失の合計。1を超えると黒字です。検証は、いま動いている設定を過去の値動きに当てはめた結果で、'
        '将来の成績を保証しません。評価の札は点検の目安で、売買の判定や数量には使っていません。</p></section>')


UI_JS = r"""
<script>
// 2027-01-01 画面の作り直し: タブ・鮮度・値のコピー・済み印（表示だけ。売買判定には関わらない）
(function () {
  var root = document.querySelector(".wrap"), grid = document.querySelector(".grid"), nav = document.querySelector("nav.jump");
  if (!root || !grid || !nav) return;
  var $ = function (i) { return document.getElementById(i); };
  // ── タブ: .grid 直下の並びを見出し（h2.grp）ごとに分ける
  var cur = "today", of = { today: "today", inbox: "inbox" };
  Array.prototype.forEach.call(grid.children, function (el) {
    if (el.matches("h2.grp")) cur = el.id;
    el.dataset.t = cur; if (el.id) of[el.id] = cur;
  });
  var links = nav.querySelectorAll("a[href^='#']");
  function show(tab, keep) {
    if (!nav.querySelector('a[href="#' + tab + '"]')) tab = "today";
    Array.prototype.forEach.call(grid.children, function (el) { el.classList.toggle("on", el.dataset.t === tab); });
    $("inbox").classList.toggle("on", tab === "inbox");
    links.forEach(function (a) {
      if (a.getAttribute("href") === "#" + tab) { a.setAttribute("aria-current", "page"); a.scrollIntoView({ block: "nearest", inline: "nearest" }); }
      else a.removeAttribute("aria-current");
    });
    if (tab === "g-tools" && window.__fxSc) window.__fxSc.draw();   // 隠れている間は幅0で描かれるため描き直す
    if (!keep) { var y = nav.getBoundingClientRect().top + window.scrollY - 1; if (window.scrollY > y) window.scrollTo(0, y); }
  }
  root.classList.add("tabbed");
  window.__fxTab = show;
  root.addEventListener("click", function (ev) {
    var a = ev.target.closest("a[href^='#']"); if (!a) return;
    var id = a.getAttribute("href").slice(1); if (!of[id]) return;
    ev.preventDefault(); show(of[id]);
    try { history.replaceState(null, "", "#" + id); } catch (e) {}
    if (id !== of[id]) $(id).scrollIntoView();
  });
  show(of[location.hash.slice(1)] || "today", true);

  // ── 鮮度: 作成時刻からの経過。自動の再公開が止まっても、古い数字で発注しないように知らせる
  function fresh() {
    var m = /(\d{4})-(\d\d)-(\d\d) (\d\d):(\d\d)/.exec(document.querySelector(".upd").textContent); if (!m) return;
    var h = (Date.now() - Date.UTC(+m[1], m[2] - 1, +m[3], m[4] - 9, +m[5])) / 36e5;
    var j = new Date(Date.now() + 9 * 36e5), d = j.getUTCDay(), hr = j.getUTCHours();
    var open = d >= 2 && d <= 5 || d === 1 && hr >= 6 || d === 6 && hr < 6;
    var ago = h < 1 ? Math.max(0, Math.round(h * 60)) + "分前" : h < 48 ? Math.round(h) + "時間前" : Math.round(h / 24) + "日前";
    $("ago").textContent = "（" + ago + "）";
    var box = $("fresh"), old = h > (open ? 3 : 60);
    box.hidden = !old;
    if (old) box.textContent = "このボードは" + ago + "に作ったものです。指示書・建玉・成績は今と違う可能性があります。発注の前に、最新の配信メールと照らし合わせてください。";
  }
  fresh(); setInterval(fresh, 60000);

  // ── 値のコピー（MATRIX TRADER への転記用）
  root.addEventListener("click", function (ev) {
    var b = ev.target.closest(".cp"); if (!b) return;
    var v = b.textContent.trim();
    function ok() { b.classList.add("ok"); setTimeout(function () { b.classList.remove("ok"); }, 2000); }
    try { navigator.clipboard.writeText(v).then(ok, sel); } catch (e) { sel(); }
    function sel() { var r = document.createRange(); r.selectNodeContents(b); var s = getSelection(); s.removeAllRanges(); s.addRange(r); }
  });

  // ── 済み印: 保存先は todo_done/<指示書の日付>。どの端末で開いても同じ状態になる
  var rows = Array.prototype.slice.call(document.querySelectorAll("#today .todo-row.act")), ref = null, done = {};
  var day = $("today").dataset.day || "none";
  function key(r) { return r.querySelector(".todo-sys").textContent + "|" + r.querySelector(".todo-what").textContent.slice(0, 60); }
  function paint() {
    var left = 0;
    rows.forEach(function (r) {
      var f = !!done[key(r)]; r.classList.toggle("fin", f); if (!f) left++;
      r.querySelector(".done-b").textContent = f ? "済み（戻す）" : "済みにする";
    });
    var v = $("vd-n"); if (v) v.textContent = left ? "今日の作業は " + left + "件です" : "今日の作業は終わりました";
    var c = $("nav-n"); if (c) { c.textContent = left; c.hidden = !left; }
  }
  rows.forEach(function (r) {
    var b = document.createElement("button"); b.type = "button"; b.className = "abtn ghost done-b";
    var st = r.querySelector(".state"); if (st) st.hidden = true;
    r.appendChild(b);
    b.onclick = function () {
      var k = key(r); if (done[k]) delete done[k]; else done[k] = new Date().toISOString();
      paint();
      var note = $("vd-s");
      if (!ref) { if (note) note.textContent = "この画面では済み印を保存できません（claude.ai で開くと保存されます）。"; return; }
      ref.set({ day: day, items: JSON.parse(JSON.stringify(done)), at: new Date().toISOString() }).catch(function (e) {
        if (note) note.textContent = "済み印を保存できませんでした（" + (e && e.code || "不明") + "）。"; });
    };
  });
  if (rows.length) paint();
  if (rows.length && window.claude && claude.use) claude.use("db").then(function (db) {
    if (!db) return; ref = db.doc("todo_done/" + day);
    ref.onSnapshot(function (s) { var d = s && (typeof s.data === "function" ? s.data() : s.data); done = JSON.parse(JSON.stringify((d && d.items) || {})); paint(); }, function () {});
  }, function () {});
})();
</script>
"""
