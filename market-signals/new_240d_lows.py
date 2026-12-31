#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""每日「創240日新低的家數」：上市+上櫃普通股，當日官方收盤創 240 個交易日新低。

口徑（與既有 fetch_stock_stats 的 60 日新低相同，視窗改 240，並排除 KY／外國企業）：
  當日有官方收盤，且歷史收盤至少 240 筆，且 close_T <= min(前 239 筆收盤)。

此口徑最接近 Wade 公布數字（見 compute 時印出的對照）。日線低點會讓家數更高，
與 Wade 不符，故採用收盤而非盤中最低。

Usage:
  /workspace/market-signals/.venv/bin/python /workspace/market-signals/new_240d_lows.py
  /workspace/market-signals/.venv/bin/python /workspace/market-signals/new_240d_lows.py --date 2026-11-30 --history 80
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import date, timedelta
from pathlib import Path
from typing import Any, Optional

DIR = Path("/workspace/market-signals")
if str(DIR) not in sys.path:
    sys.path.insert(0, str(DIR))

import fetch  # noqa: E402
import ma_arrangement as ma  # noqa: E402

ST = Path("/workspace/intraday/state")
PUB = Path("/workspace/intraday/public")
OUT_MS = DIR / "out" / "new_240d_lows.json"
WINDOW = 240
# Wade 公布數字，僅供對照，不參與計算
WADE = {
    "2026-11-20": 946,
    "2026-11-23": 316,
    "2026-11-24": 19,
    "2026-11-25": 173,
    "2026-11-26": 44,
    "2026-11-27": 52,
}


def log(*a: Any) -> None:
    print("[new_240d_lows]", *a, file=sys.stderr, flush=True)


def _is_foreign(reg: Any) -> bool:
    s = (reg or "").strip()
    return bool(s) and not s.startswith("－") and s not in ("-", "無")


def load_universe() -> dict[str, set[str]]:
    """Domestic 普通股：官方公司名單，排除 KY／外國企業註冊。"""
    cached = fetch.cache_load_json(ma.LIST_CACHE) or {}
    twse = {c for c in (cached.get("twse") or []) if fetch.is_common_stock_code(c)}
    tpex = {c for c in (cached.get("tpex") or []) if fetch.is_common_stock_code(c)}
    twse_f = set(cached.get("twse_foreign") or [])
    tpex_f = set(cached.get("tpex_foreign") or [])
    if twse and tpex:
        return {"twse": twse - twse_f, "tpex": tpex - tpex_f, "foreign_n": twse_f | tpex_f}  # type: ignore

    log("loading official company lists")
    try:
        raw = fetch.load_company_lists()
        codes = raw.get("codes") or raw
        # load_company_lists 不帶回註冊地；再抓 t187 以排除外國企業
        twse = {c for c in (codes.get("twse") or set()) if fetch.is_common_stock_code(c)}
        tpex = {c for c in (codes.get("tpex") or set()) if fetch.is_common_stock_code(c)}
    except Exception as e:
        log(f"company lists failed: {e}")
        twse, tpex = set(), set()
    twse_f, tpex_f = set(), set()
    try:
        payload = fetch.get_json(f"{fetch.TWSE_OPENAPI}/t187ap03_L")
        if isinstance(payload, list):
            for r in payload:
                c = str(r.get("公司代號") or "").strip()
                if fetch.is_common_stock_code(c) and _is_foreign(r.get("外國企業註冊地國")):
                    twse_f.add(c)
    except Exception as e:
        log(f"t187 L foreign tag failed: {e}")
    try:
        payload = fetch.get_json(f"{fetch.TPEX_OPENAPI}/mopsfin_t187ap03_O")
        if isinstance(payload, list):
            for r in payload:
                c = str(r.get("SecuritiesCompanyCode") or r.get("公司代號") or "").strip()
                if fetch.is_common_stock_code(c) and _is_foreign(r.get("Registration") or r.get("外國企業註冊地國")):
                    tpex_f.add(c)
    except Exception as e:
        log(f"t187 O foreign tag failed: {e}")
    if twse and tpex:
        fetch.cache_save_json(
            ma.LIST_CACHE,
            {
                "as_of": fetch.today_tpe().isoformat(),
                "twse": sorted(twse),
                "tpex": sorted(tpex),
                "twse_foreign": sorted(twse_f),
                "tpex_foreign": sorted(tpex_f),
            },
        )
    if not twse or not tpex:
        log("falling back to 4-digit common codes in daily closes / prices")
    return {"twse": twse - twse_f, "tpex": tpex - tpex_f, "foreign_n": twse_f | tpex_f}  # type: ignore


def official_days() -> list[date]:
    days = []
    if ma.DAY_CACHE.exists():
        for p in sorted(ma.DAY_CACHE.glob("*.json")):
            try:
                days.append(date.fromisoformat(p.stem))
            except ValueError:
                continue
    return days


def upsert_latest_into_prices(cache: dict, trade: date) -> bool:
    day = ma.load_day(trade)
    if not day:
        return False
    fetch.upsert_prices(cache, "twse", day.get("twse") or {}, trade)
    fetch.upsert_prices(cache, "tpex", {c: v for c, v in (day.get("tpex") or {}).items() if not str(c).startswith("_")}, trade)
    return True


def count_day(
    as_of: date,
    cache: dict,
    univ: dict[str, set[str]],
    official: Optional[dict[str, dict[str, float]]],
) -> dict[str, int]:
    tw = tp = cov_tw = cov_tp = 0
    for mkt, key in (("twse", "twse"), ("tpex", "tpex")):
        n = cov = 0
        off = (official or {}).get(mkt) or {}
        for c in univ.get(mkt, set()):
            series = [(d, v) for d, v in cache.get((mkt, c), []) if d <= as_of]
            if c in off:
                px = float(off[c])
                if series and series[-1][0] == as_of:
                    series = series[:-1] + [(as_of, px)]
                else:
                    series = series + [(as_of, px)]
            if not series or series[-1][0] != as_of:
                continue
            if len(series) < WINDOW:
                continue
            cov += 1
            last = series[-1][1]
            prior_min = min(v for _, v in series[-WINDOW:-1])
            if last <= prior_min:
                n += 1
        if mkt == "twse":
            tw, cov_tw = n, cov
        else:
            tp, cov_tp = n, cov
    return {"all": tw + tp, "twse": tw, "tpex": tp, "coverage": cov_tw + cov_tp, "coverage_twse": cov_tw, "coverage_tpex": cov_tp}


def compute(trade: Optional[date] = None, history: int = 80, no_fetch: bool = False) -> dict[str, Any]:
    today = fetch.today_tpe()
    if trade is None:
        if no_fetch:
            days = official_days()
            trade = days[-1] if days else today
        else:
            trade = ma.discover_trade_date(None, no_fetch=False)
    if not no_fetch and ma.load_day(trade) is None:
        try:
            data = ma.fetch_official_day(trade)
            data["tpex"] = {c: v for c, v in data["tpex"].items() if not str(c).startswith("_")}
            ma.save_day(trade, data)
            log(f"official closes {trade.isoformat()} twse={len(data['twse'])} tpex={len(data['tpex'])}")
        except Exception as e:
            if ma.is_blocked(e):
                raise RuntimeError(f"blocked fetching official closes for {trade.isoformat()}: {e}") from e
            log(f"no official closes for {trade.isoformat()}: {e}")

    univ = load_universe()
    cache = fetch.load_price_cache()
    if upsert_latest_into_prices(cache, trade):
        try:
            fetch.save_price_cache(cache)
        except Exception as e:
            log(f"prices.json save failed: {e}")

    # 若名單為空，用當日官方收盤的四碼普通股
    last_off = ma.load_day(trade)
    if not univ["twse"] or not univ["tpex"]:
        fb = last_off or {"twse": {}, "tpex": {}}
        if not univ["twse"]:
            univ["twse"] = {c for c in fb.get("twse") or {} if fetch.is_common_stock_code(c)}
        if not univ["tpex"]:
            univ["tpex"] = {c for c in fb.get("tpex") or {} if fetch.is_common_stock_code(c)}

    days = [d for d in official_days() if d <= trade]
    if trade not in days:
        days.append(trade)
        days.sort()
    want = days[-history:] if history else days
    # 需要至少 240 日歷史，只對「有日檔或已在 prices 的交易日」計數
    hist: list[dict[str, Any]] = []
    for d in want:
        official = ma.load_day(d)
        rec = count_day(d, cache, univ, official)
        rec["date"] = d.isoformat()
        hist.append(rec)
        log(f"{d.isoformat()} all={rec['all']} twse={rec['twse']} tpex={rec['tpex']} cov={rec['coverage']}")

    doc: dict[str, Any] = {
        "as_of": trade.isoformat(),
        "window": WINDOW,
        "definition": "close",
        "note": (
            "當日官方收盤 ≤ 近240個交易日（含當日）最低收盤，即不大於前239日最低收盤。"
            "樣本為上市+上櫃普通股（t187ap03 公司名單），排除 KY／外國企業註冊；"
            "需有至少240筆收盤且當日有官方收盤。盤後更新。與既有60日新低算法相同，僅視窗改240。"
        ),
        "universe": {"twse": len(univ["twse"]), "tpex": len(univ["tpex"]), "all": len(univ["twse"]) + len(univ["tpex"])},
        "history": hist,
    }
    return doc


def save(doc: dict[str, Any]) -> list[Path]:
    blob = json.dumps(doc, ensure_ascii=False, separators=(",", ":"))
    written = []
    for p in (ST / "new_240d_lows.json", PUB / "new_240d_lows.json", OUT_MS):
        try:
            p.parent.mkdir(parents=True, exist_ok=True)
            tmp = p.with_suffix(p.suffix + ".tmp")
            tmp.write_text(blob, encoding="utf-8")
            tmp.replace(p)
            written.append(p)
        except Exception as e:
            log(f"save fail {p}: {e}")
    return written


def summarize(doc: dict[str, Any]) -> None:
    hist = doc.get("history") or []
    print(f"as_of={doc.get('as_of')} points={len(hist)} universe={doc.get('universe')}")
    print(f"{'date':12} {'ours':>6} {'twse':>5} {'tpex':>5} {'cov':>5}  wade  diff")
    for h in hist:
        ds = h["date"]
        if ds in WADE or ds >= "2026-11-20":
            w = WADE.get(ds)
            diff = "" if w is None else f"{h['all']-w:+d}"
            print(f"{ds:12} {h['all']:6d} {h['twse']:5d} {h['tpex']:5d} {h['coverage']:5d}  {w or '-':>4}  {diff}")


def main(argv: Optional[list[str]] = None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--date", help="YYYY-MM-DD, default last official / today")
    p.add_argument("--history", type=int, default=80, help="trading days to emit (default 80)")
    p.add_argument("--no-fetch", action="store_true")
    a = p.parse_args(argv)
    trade = date.fromisoformat(a.date) if a.date else None
    doc = compute(trade=trade, history=a.history, no_fetch=a.no_fetch)
    paths = save(doc)
    summarize(doc)
    log("wrote", *paths)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
