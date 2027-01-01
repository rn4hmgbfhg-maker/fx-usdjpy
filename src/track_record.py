# -*- coding: utf-8 -*-
"""実績の点検 — 「検証どおりに動いているか」を全システムで同じ物差しで出す（2027-01-01 新設）

落合さん指示「今までの実績を踏まえて、完成度を高めた更新」。表示専用で、売買判定・数量には使わない。

1. 実績      … perf.load_all()（決済済みの全取引。6つのファイルを合算）
2. 検証      … いま config.json で動いている設定そのものを、手元の過去データに当てはめた結果。
               従来デイトレ2系統のタイルは research_*_log.csv の最終行（＝その日いちばん成績の良かった
               別の候補）を「検証」として出しており、動いている設定の数字ではなかった。
3. 同じ期間  … 2 と同じ計算を、実績が始まった日以降の取引だけで集計したもの。
               ここも負けていれば「相場と手法が合っていない」、ここは勝っていて実績だけ負けていれば
               「検証と運用の条件が違う」ことを疑う。

デイトレ2系統の検証は数秒かかるため results/live_check.json に保存し、設定か日付が変わった時だけ計算する。
"""
import json
import math
import os
import sys
from datetime import date

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import perf  # noqa: E402
from backtest import Backtester  # noqa: E402

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(BASE_DIR, "results", "live_check.json")
MIN_N = 20            # これ未満は「記録不足」を基本にする
ODD = 0.10            # 検証の勝率が正しいとしたとき、これより起きにくい負け方なら見直し候補
OK_PF, WATCH_PF = 1.10, 0.90


def _stats(pnl):
    """損益の列 → 件数・勝ち・勝率・PF・合計。負けが無いとき PF は None。"""
    v = [float(x) for x in pnl]
    win = sum(x for x in v if x > 0)
    loss = -sum(x for x in v if x <= 0)
    n = len(v)
    k = sum(1 for x in v if x > 0)
    return {"件数": n, "勝ち": k, "勝率": (k / n if n else None),
            "PF": (win / loss if loss > 0 else None), "合計": sum(v)}


def tail_prob(k, n, p):
    """勝率 p の手法が n 回中 k 回以下しか勝たない確率（二項分布）。"""
    if not n or p is None or not 0 < p < 1:
        return None
    return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k + 1))


def _from_trades(tr, since):
    """Backtester の trades → 全期間と「実績開始日以降」の成績。期末の仮決済（eod）は数えない。"""
    if not len(tr):
        return None
    t = tr[tr["reason"] != "eod"]
    out = _stats(t["pnl"])
    same = t[t["exit_date"].astype(str).str[:10] >= since] if since else t.iloc[0:0]
    out["同期間"] = _stats(same["pnl"])
    return out


def _daily(px, scfg, capital, since):
    from strategies import donchian                          # noqa: PLC0415
    bt = Backtester(px, initial_capital=capital, risk_per_trade=float(scfg["リスク率"]),
                    max_leverage=float(scfg["レバ上限"]), atr_stop_mult=float(scfg["ATRストップ係数"]))
    return _from_trades(bt.run(donchian(px, n=int(scfg["エントリー期間"]),
                                        exit_n=int(scfg["イグジット期間"])))["trades"], since)


def _intraday(dcfg, capital, since):
    import research_intraday as ri                            # noqa: PLC0415
    import tech_filters                                       # noqa: PLC0415
    from data_fetch_intraday import load_merged               # noqa: PLC0415
    from strategies_intraday import align_trend, donchian_mtf  # noqa: PLC0415
    tf = int(dcfg["時間足"])
    dfe, df4 = ri.build_dfs(load_merged(fetch=False), tf)["全"]
    trend = align_trend(dfe, df4, int(dcfg["4Hフィルタ期間"])) if dcfg.get("4Hフィルタ期間") else None
    confirm = tech_filters.entry_mask(dfe, dcfg["確認フィルタ"]) if dcfg.get("確認フィルタ") else None
    sig = donchian_mtf(dfe, int(dcfg["エントリー期間"]), int(dcfg["イグジット期間"]), trend, confirm)
    bt = Backtester(dfe, initial_capital=capital, risk_per_trade=float(dcfg["リスク率"]),
                    max_leverage=float(dcfg["レバ上限"]), atr_stop_mult=float(dcfg["ATRストップ係数"]),
                    tp_atr_mult=float(dcfg.get("利確ATR係数") or 0) or None)
    return _from_trades(bt.run(sig)["trades"], since)


def _intraday15(dcfg, capital, since):
    import research_15m as r15                                # noqa: PLC0415
    import strategies_15m as s15                              # noqa: PLC0415
    import tech_filters                                       # noqa: PLC0415
    from data_fetch_15m import load_15m                       # noqa: PLC0415
    spec = dcfg["パラメータ"]
    dfe = s15.to_tf(r15.build_df15(load_15m(fetch=False)), int(spec.get("時間足分", 15)))
    confirm = tech_filters.entry_mask(dfe, spec["確認フィルタ"]) if spec.get("確認フィルタ") else None
    bt = Backtester(dfe, initial_capital=capital, risk_per_trade=float(dcfg["リスク率"]),
                    max_leverage=float(dcfg["レバ上限"]), atr_stop_mult=float(dcfg["ATRストップ係数"]),
                    tp_atr_mult=float(dcfg.get("利確ATR係数") or 0) or None)
    return _from_trades(bt.run(s15.build_signal(dfe, spec, confirm))["trades"], since)


def _cached_intraday(cfg, capital, since):
    """デイトレ2系統の検証。設定・日付が同じなら保存済みの結果を使う。失敗は None（表示は「—」）。"""
    key = json.dumps([cfg.get("デイトレ"), cfg.get("デイトレ15分"), since, capital,
                      date.today().isoformat()], ensure_ascii=False, sort_keys=True)
    try:
        c = json.load(open(CACHE, encoding="utf-8"))
        if c.get("key") == key:
            return c["結果"]
    except (OSError, ValueError, KeyError):
        pass
    res, failed = {}, False
    for name, fn, ck in (("デイトレ複合時間軸", _intraday, "デイトレ"),
                         ("デイトレ15分", _intraday15, "デイトレ15分")):
        try:
            res[name] = fn(cfg[ck], capital, since.get(name)) if cfg.get(ck) else None
        except Exception as e:                               # noqa: BLE001
            print(f"検証の計算に失敗（{name}）: {type(e).__name__}: {e}")
            res[name], failed = None, True
    if not failed:
        try:
            with open(CACHE, "w", encoding="utf-8") as f:
                json.dump({"key": key, "更新": date.today().isoformat(), "結果": res}, f,
                          ensure_ascii=False, indent=1)
        except OSError:
            pass
    return res


def judge(live, ver):
    """実績と検証を比べた評価。戻り値 (語, 種類 good/watch/bad/few, 理由)。

    発注の可否を決めるものではなく「どれを点検すべきか」を示す。"""
    n, pf = live["件数"], live["PF"]
    prob = tail_prob(live["勝ち"], n, ver["勝率"]) if (ver and n) else None
    if prob is not None and n >= 8 and prob < ODD and (pf or 0) < 1:
        return "見直し候補", "bad", f"検証の勝率どおりなら、ここまで勝ちが少ない確率は{prob:.1%}"
    if n < MIN_N:
        return "記録不足", "few", f"判断の目安{MIN_N}回まで、あと{MIN_N - n}回"
    if pf is None or pf >= OK_PF:
        return "順調", "good", "実績のPFが1.10以上"
    if pf >= WATCH_PF:
        return "様子見", "watch", "利益と損失がほぼ同じ"
    return "見直し候補", "bad", f"{n}回で利益が損失の{pf:.0%}にとどまる"


def build(cfg, px_daily, trades=None):
    """ボード用のまとめ。"""
    t = perf.load_all() if trades is None else trades
    cap = float(cfg["口座資金_円"])
    t = t.assign(損益円=t["損益円"].astype(float))
    since = {n: str(g["建玉"].min())[:10] for n, g in t.groupby("システム")}
    ver = {}
    for name, s in cfg.get("システム", {}).items():
        if s.get("有効", True):
            ver[name] = _daily(px_daily, s, cap, since.get(name))
    ver.update(_cached_intraday(cfg, cap, since))
    for cur, code in (("ユーロドル", "eurusd"), ("ユーロ円", "eurjpy"), ("ポンド円", "gbpjpy")):
        try:
            with open(os.path.join(BASE_DIR, "results", f"research_{code}_latest.json"), encoding="utf-8") as f:
                sel = json.load(f).get("選定パラメータ") or {}
        except (OSError, ValueError):
            sel = {}
        for s_nm, s in ((cfg.get(cur) or {}).get("システム") or {}).items():
            c = sel.get(s_nm) or {}
            # 研究の選定値が、いま動いている設定と完全に同じ時だけ検証として使う（別の候補の数字を出さない）
            v = c.get("検証") or {} if {k: x for k, x in c.items() if k != "検証"} == s else {}
            if s.get("有効", True):
                ver[cur + s_nm] = ({"件数": v.get("取引数"), "勝率": v.get("勝率"),
                                   "PF": v.get("PF全"), "同期間": None} if v else None)
    rows = []
    for name in [n for n in perf.ORDER if n in ver] + [n for n in since if n not in ver]:
        live = _stats(t.loc[t["システム"] == name, "損益円"])
        word, kind, why = judge(live, ver.get(name))
        rows.append({"システム": name, "実績": live, "検証": ver.get(name),
                     "評価": word, "種類": kind, "理由": why, "開始": since.get(name)})
    month = t.assign(月=t["決済日"].str[:7]).groupby("月")["損益円"].agg(["sum", "count"])
    return {"行": rows, "全体": _stats(t["損益円"]),
            "月": [(m, float(r["sum"]), int(r["count"])) for m, r in month.iterrows()],
            "理由別": {k: _stats(g["損益円"]) for k, g in t.groupby("決済理由")},
            "開始": str(t["建玉"].min())[:10] if len(t) else None,
            "最終": str(t["決済日"].max()) if len(t) else None}


if __name__ == "__main__":
    _cfg = json.load(open(os.path.join(BASE_DIR, "config.json"), encoding="utf-8"))
    _px = pd.read_csv(os.path.join(BASE_DIR, "data", "usdjpy_daily.csv"))
    print(json.dumps(build(_cfg, _px), ensure_ascii=False, indent=1))
