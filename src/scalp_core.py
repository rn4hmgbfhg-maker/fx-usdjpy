"""FXスキャル専用ボードの「決まり」（2026-12-31 固定）と、固定後の成績の記録。

2026-12-31 落合さん「過去の実績からして最適化と、瞬時にポジションを選べる見やすさと、的確に1つの投資を見極められる仕様に刷新」。
11ペアの過去を順に再現して分かったこと:
  ・15分足で216通りから毎日選び直す旧方式は、翌日の成績が390回で1回平均 -0.215R（PF 0.65）。前半で良い条件が後半も良いという関係はほぼ無い（相関0.06）
  ・1時間足RSIの行き過ぎの戻りを、4時間足EMA200の向きと同じ側だけで取り、コストの軽いときに限ると、9ペア・約3年・同時に1つで525回・1回平均 +0.026R（PF 1.05）。95%の幅は0をまたぐ＝「ほぼ±0」
条件をいじり直すと過去への当てはめになるので、ここで固定し、以後は成績を記録するだけにする（変えるときは落合さんに成績を見せてから）。
ボード（claude.ai アーティファクト）の CORE と同じ式。発注はしない。
"""
import json
import os

import numpy as np
import pandas as pd

RULE = {"sl_k": 1.5, "tp_k": 2.0, "rr_min": 1.2, "hold": 24, "cap": 0.12, "lo": 30, "hi": 70, "age": 8,
        "skip_jst": [16, 17, 18, 19], "warm": 300}
FROZEN = pd.Timestamp("2026-12-31T05:00:00Z")
SKIP_PAIRS = ("CADJPY", "EURGBP")   # コストが重く、3年の検証に入れていないペア


def market_open(ix):
    """ニューヨーク時間の金曜17時〜日曜17時を除く"""
    ny = ix.tz_convert("America/New_York")
    return ~(((ny.dayofweek == 4) & (ny.hour >= 17)) | (ny.dayofweek == 5) | ((ny.dayofweek == 6) & (ny.hour < 17)))


def frame(h1, pip, cost):
    """1時間足（index=足の始まりUTC）に RSI・ATR・4時間足の向き・合図・決まりを満たすか を付ける"""
    df = h1[["Open", "High", "Low", "Close"]].dropna()
    df = df[~df.index.duplicated()].sort_index()
    df = df[market_open(df.index)].copy()
    c, d = df["Close"], df["Close"].diff()
    up = d.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / 14, adjust=False).mean()
    df["rsi"] = 100 - 100 / (1 + up / dn.replace(0, np.nan))
    tr = pd.concat([df["High"] - df["Low"], (df["High"] - c.shift()).abs(), (df["Low"] - c.shift()).abs()], axis=1).max(axis=1)
    df["atr"] = tr.rolling(14).mean() / pip
    e = c.groupby(df.index.floor("4h")).last().ewm(span=200, adjust=False).mean()
    t = np.sign(e.diff(4)).fillna(0)
    t.index = t.index + pd.Timedelta(hours=4)
    df["trend"] = t.reindex(df.index, method="ffill").fillna(0).astype(int)
    sig = np.where(df["rsi"] < RULE["lo"], 1, np.where(df["rsi"] > RULE["hi"], -1, 0))
    age = np.zeros(len(df), int)
    for i in range(1, len(df)):
        age[i] = age[i - 1] + 1 if sig[i] != 0 and sig[i] == sig[i - 1] else 0
    df["sig"], df["age"], df["cr"] = sig, age, cost / df["atr"]
    hour = (df.index.hour + 9) % 24
    df["ok"] = ((sig != 0) & (df["trend"].values == sig) & (df["cr"].values <= RULE["cap"])
                & ~np.isin(hour, RULE["skip_jst"]) & (age <= RULE["age"]) & (np.arange(len(df)) >= RULE["warm"]))
    return df


def trades(code, df, pip, cost, since=None):
    """合図の足ごとに、次の足の始値で入った結果（重なりは one() で1つに絞る）"""
    o, h, l, c, atr = (df[k].values for k in ("Open", "High", "Low", "Close", "atr"))
    n, out = len(df), []
    for i in np.where(df["ok"].values)[0]:
        if i + 1 >= n or (since is not None and df.index[i] < since):
            continue
        d, sl = int(df["sig"].values[i]), RULE["sl_k"] * atr[i]
        tp = max(RULE["tp_k"] * atr[i], RULE["rr_min"] * (sl + cost) + cost)
        e = o[i + 1]
        st, tk, end = e - d * sl * pip, e + d * tp * pip, min(i + RULE["hold"], n - 1)
        res, pnl, j = None, None, end
        for j in range(i + 1, end + 1):
            if (l[j] <= st) if d > 0 else (h[j] >= st):
                res, pnl = "損切り", -sl
                break
            if (h[j] >= tk) if d > 0 else (l[j] <= tk):
                res, pnl = "利確", tp
                break
        if res is None:
            res, pnl = ("時間切れ" if end == i + RULE["hold"] else "保有中"), (c[end] - e) * d / pip
        out.append({"code": code, "t": df.index[i], "x": df.index[j], "d": d, "entry": float(e), "res": res,
                    "pips": float(pnl - cost), "R": float((pnl - cost) / (sl + cost)), "cr": float(cost / atr[i])})
    return out


def one(rows):
    """同時に持つのは1つだけ。同じ足で重なったらコストの軽いほう"""
    keep, busy = [], pd.Timestamp("2000-01-01", tz="UTC")
    for r in sorted(rows, key=lambda r: (r["t"], r["cr"])):
        if r["t"] >= busy:
            keep.append(r)
            busy = pd.Timestamp("2100-01-01", tz="UTC") if r["res"] == "保有中" else r["x"] + pd.Timedelta(hours=1)
    return keep


def stats(rows):
    done = [r for r in rows if r["res"] != "保有中"]
    if not done:
        return {"n": 0}
    R = np.array([r["R"] for r in done])
    gl = -R[R < 0].sum()
    return {"n": len(R), "win": round(float((R > 0).mean()), 3), "R": round(float(R.mean()), 3), "R_sum": round(float(R.sum()), 2),
            "pips": round(float(sum(r["pips"] for r in done)), 1), "pf": round(float(R[R > 0].sum() / gl), 2) if gl > 0 else None}


def run(base, now, fetch, pairs):
    """1日1回（終値研究と同じ回）。Yahoo の1時間足（約2年）で、直近2年の成績と、固定後の本番の記録を計算して保存する"""
    allt, per, errs = [], {}, []
    for code, name, sym, pip, cost, _note in pairs:
        if code in SKIP_PAIRS:
            continue
        try:
            t = trades(code, frame(fetch(sym, "60m", "730d"), pip, cost), pip, cost)
            allt += t
            per[code] = {"pair": name, **stats(one(t))}
        except Exception as e:  # noqa: BLE001
            errs.append(f"{name}: {e}")
    if not allt:
        raise RuntimeError("1時間足を1ペアも読めませんでした " + "; ".join(errs))
    live = one([r for r in allt if r["t"] >= FROZEN])
    names = {p[0]: p[1] for p in pairs}
    j = lambda t: t.tz_convert("Asia/Tokyo").strftime("%Y-%m-%d %H:%M")   # noqa: E731
    out = {"at": now.tz_convert("Asia/Tokyo").strftime("%Y-%m-%d %H:%M"), "frozen": j(FROZEN), "rule": RULE,
           "two_years": stats(one(allt)), "pairs": per, "live": stats(live), "errors": errs,
           "live_trades": [{**{k: r[k] for k in ("code", "d", "entry", "res")}, "pair": names[r["code"]],
                            "signal": j(r["t"] + pd.Timedelta(hours=1)), "end": j(r["x"] + pd.Timedelta(hours=1)),
                            "pips": round(r["pips"], 1), "R": round(r["R"], 2)} for r in live]}
    json.dump(out, open(os.path.join(base, "results", "scalp_board", "core_rule.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return out


def note_md(o):
    def line(x, label):
        return f"- {label}: まだ記録なし" if not x.get("n") else (
            f"- {label}: {x['n']}回・勝率{round(x['win'] * 100)}%・1回平均 {x['R']:+.3f}R・合計 {x['R_sum']:+.1f}R（{x['pips']:+.1f} pips）・PF {x['pf']}")
    L = ["", "## ⑤ ボードの答えに使っている決まり（1時間足・2026-12-31 固定）", "",
         line(o["live"], "固定後の本番の記録（紙の上・同時に1つ）"), line(o["two_years"], "直近2年の再現")]
    for r in o["live_trades"][-5:]:
        L.append(f"  - {r['signal']} {r['pair']} {'ロング' if r['d'] > 0 else 'ショート'} → {r['res']}（{r['pips']:+.1f} pips・{r['R']:+.2f}R）")
    L.append("- 100回ほどたまるまで、条件は変えない。15分足の「採用」（②）はボードの答えには使っていない")
    if o["errors"]:
        L.append("- 読めなかったペア: " + "、".join(o["errors"]))
    return "\n".join(L) + "\n"
