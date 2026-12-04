#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""11/6、11/20 參考點名單（Wade 11/30 文口徑，盤後官方 OHLC 自算）。

(a) 已收回11/6跌點：最新收盤 ≥ 11/5 收盤（大跌前一交易日收盤）。
(b) 近期未創11/6新低：11/7 起官方最低價 ≥ 11/6 官方最低價。
(c) 未跟大盤破底：11/20、11/25（指數新低日）當日最低價均 ≥ 11/6 最低價，且最新收盤 > 11/20 收盤。

樣本：上市+上櫃普通股（公司名單，含 KY）；名單已排除最新日官方成交值 < 3,000 萬。11/20收盤以上廣度仍採全樣本（未套用成交值過濾）。

Usage:
  /workspace/market-signals/.venv/bin/python /workspace/market-signals/ref_levels.py
  /workspace/market-signals/.venv/bin/python /workspace/market-signals/ref_levels.py --no-fetch
"""
from __future__ import annotations

import argparse
import json
import re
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
OUT_MS = DIR / "out" / "ref_levels.json"
OHLC_CACHE = DIR / "cache" / "daily_ohlc"
OBS = DIR / "observations.md"
LIST_CACHE = DIR / "cache" / "company_lists.json"
GROUPS_DIR = Path("/workspace/intraday/state")
D5 = date(2026, 11, 5)
D6 = date(2026, 11, 6)
D20 = date(2026, 11, 20)
D25 = date(2026, 11, 25)
BB_SINCE = date(2026, 11, 1)
MIN_TV = 30_000_000  # 當日成交值門檻（元）


def log(*a: Any) -> None:
    print("[ref_levels]", *a, file=sys.stderr, flush=True)


def is_common(code: str) -> bool:
    return bool(re.fullmatch(r"\d{4}", str(code))) and not str(code).startswith("00")


def load_universe() -> dict[str, list[str]]:
    cached = fetch.cache_load_json(LIST_CACHE) or {}
    twse = [c for c in (cached.get("twse") or []) if is_common(c)]
    tpex = [c for c in (cached.get("tpex") or []) if is_common(c)]
    if twse and tpex:
        return {"twse": twse, "tpex": tpex}
    log("company lists missing; falling back to 4-digit codes in OHLC")
    return {"twse": [], "tpex": []}


def load_names_industries() -> tuple[dict[tuple[str, str], str], dict[tuple[str, str], str]]:
    names: dict[tuple[str, str], str] = {}
    inds: dict[tuple[str, str], str] = {}
    files = sorted(GROUPS_DIR.glob("groups2_*.json"))
    if files:
        try:
            g = json.loads(files[-1].read_text())
            for k, v in g.items():
                pref, code = k.split("_", 1)
                m = "twse" if pref == "tse" else "tpex"
                if isinstance(v, list) and len(v) >= 2:
                    inds[(m, code)] = str(v[0])
                    names[(m, code)] = str(v[1])
        except Exception as e:
            log(f"groups2 failed: {e}")
    # t187 leftovers if present
    for path, m, ck, nk, ik in (
        (Path("/tmp/t187_L.json"), "twse", "公司代號", "公司簡稱", None),
        (Path("/tmp/t187_O.json"), "tpex", "SecuritiesCompanyCode", "CompanyAbbreviation", None),
    ):
        if not path.exists():
            continue
        try:
            for r in json.loads(path.read_text()):
                c = str(r.get(ck) or "").strip()
                n = str(r.get(nk) or r.get("公司簡稱") or "").strip()
                if c and n:
                    names.setdefault((m, c), n)
        except Exception:
            pass
    return names, inds


def load_themes() -> Any:
    try:
        sys.path.insert(0, "/workspace/intraday")
        import themes  # type: ignore

        return themes
    except Exception as e:
        log(f"themes import failed: {e}")
        return None


def parse_watch() -> dict[str, str]:
    """11/30 觀察類股 / 稍微觀察類股 → {code: 觀察|稍觀}."""
    out: dict[str, str] = {}
    if not OBS.exists():
        return out
    text = OBS.read_text(encoding="utf-8")
    m = re.search(r"## 2026-11-30.*?(?=\n## |\Z)", text, re.S)
    if not m:
        return out
    sec = m.group(0)

    def grab(label: str) -> str:
        mm = re.search(label + r"：([^\n]+)", sec)
        return mm.group(1) if mm else ""

    def codes(s: str) -> list[str]:
        return re.findall(r"(\d{4})", s)

    for c in codes(grab("觀察類股")):
        out[c] = "觀察"
    for c in codes(grab("稍微觀察類股")):
        out.setdefault(c, "稍觀")
    return out


def load_buybacks(trade: date, no_fetch: bool) -> dict[str, dict[str, Any]]:
    """Board-resolution buybacks with 決議日 >= 11/1, keyed by code (latest)."""
    rows: list[dict] = []
    # prefer the latest cached t35sc09 on or before trade
    files = sorted((DIR / "cache" / "buybacks").glob("t35sc09_*.json"))
    chosen = None
    for p in files:
        if p.name.endswith((".bak", ".tmp")):
            continue
        try:
            ds = p.stem.split("_", 1)[1]
            if ds <= trade.isoformat():
                chosen = p
        except Exception:
            continue
    if not no_fetch:
        try:
            doc = fetch.fetch_buybacks(trade)
            if isinstance(doc, dict) and doc.get("rows"):
                rows = list(doc["rows"])
        except Exception as e:
            log(f"fetch_buybacks failed: {e}")
    if not rows and chosen:
        try:
            raw = json.loads(chosen.read_text())
            rows = list(raw.get("rows") or [])
            log(f"buybacks from {chosen.name} n={len(rows)}")
        except Exception as e:
            log(f"buyback cache failed: {e}")
    by: dict[str, dict[str, Any]] = {}
    for r in rows:
        ds = str(r.get("date") or "")
        try:
            dd = date.fromisoformat(ds)
        except ValueError:
            continue
        if dd < BB_SINCE or dd > trade:
            continue
        code = str(r.get("code") or "").strip()
        if not code:
            continue
        prev = by.get(code)
        if not prev or ds >= prev["date"]:
            by[code] = {"date": ds, "name": r.get("name"), "market": r.get("market_zh")}
    return by


def parse_twse_ohlc(payload: dict) -> dict[str, dict[str, float]]:
    rows: dict[str, dict[str, float]] = {}
    for tbl in payload.get("tables") or []:
        fields = [str(f) for f in (tbl.get("fields") or [])]
        if "收盤價" not in fields and "收盤" not in fields:
            continue

        def ix(*names: str) -> Optional[int]:
            for n in names:
                if n in fields:
                    return fields.index(n)
            return None

        i_code = ix("證券代號", "代號") or 0
        i_o, i_h, i_l, i_c = ix("開盤價", "開盤"), ix("最高價", "最高"), ix("最低價", "最低"), ix("收盤價", "收盤")
        i_tv = ix("成交金額", "成交金額(元)")
        if i_tv is None:
            i_tv = next((i for i, f in enumerate(fields) if str(f).startswith("成交金額")), None)
        for row in tbl.get("data") or []:
            code = str(row[i_code]).strip()
            rec: dict[str, float] = {}
            for k, i in (("o", i_o), ("h", i_h), ("l", i_l), ("c", i_c), ("tv", i_tv)):
                if i is None:
                    continue
                v = fetch.parse_num(row[i])
                if v is not None:
                    rec[k] = v
            if rec:
                rows[code] = rec
    return rows


def parse_tpex_ohlc(payload: dict) -> dict[str, dict[str, float]]:
    rows: dict[str, dict[str, float]] = {}
    for tbl in payload.get("tables") or []:
        fields = tbl.get("fields") or []
        if "收盤" not in fields and "收盤價" not in fields:
            continue

        def ix(*names: str) -> Optional[int]:
            for n in names:
                if n in fields:
                    return fields.index(n)
            return None

        i_code = ix("代號", "證券代號") or 0
        i_o, i_h, i_l, i_c = ix("開盤", "開盤價"), ix("最高", "最高價"), ix("最低", "最低價"), ix("收盤", "收盤價")
        i_tv = ix("成交金額(元)", "成交金額")
        if i_tv is None:
            i_tv = next((i for i, f in enumerate(fields) if str(f).startswith("成交金額")), None)
        for row in tbl.get("data") or []:
            code = str(row[i_code]).strip()
            rec: dict[str, float] = {}
            for k, i in (("o", i_o), ("h", i_h), ("l", i_l), ("c", i_c), ("tv", i_tv)):
                if i is None:
                    continue
                v = fetch.parse_num(row[i])
                if v is not None:
                    rec[k] = v
            if rec:
                rows[code] = rec
    return rows


def _blob_has_tv(blob: dict) -> bool:
    for m in ("twse", "tpex"):
        recs = blob.get(m) or {}
        if any(isinstance(r, dict) and r.get("tv") is not None for r in recs.values()):
            return True
    return False


def ensure_ohlc_day(d: date, no_fetch: bool, need_tv: bool = False) -> Optional[dict]:
    path = OHLC_CACHE / f"{d.isoformat()}.json"
    if path.exists():
        try:
            blob = json.loads(path.read_text())
            if not need_tv or _blob_has_tv(blob):
                return blob
            log(f"ohlc {d} cache missing 成交值; refetch")
        except Exception:
            pass
    if no_fetch:
        return json.loads(path.read_text()) if path.exists() else None
    tw: dict = {}
    tp: dict = {}
    try:
        payload = fetch.mi_index(d.strftime("%Y%m%d"), "ALLBUT0999")
        if fetch.twse_ok(payload):
            tw = parse_twse_ohlc(payload)
    except Exception as e:
        log(f"twse ohlc {d}: {e}")
    try:
        payload = fetch.get_json(
            f"{fetch.TPEX_WWW}/afterTrading/dailyQuotes",
            params={"date": d.strftime("%Y/%m/%d"), "response": "json"},
        )
        if fetch.tpex_ok(payload):
            tp = parse_tpex_ohlc(payload)
    except Exception as e:
        log(f"tpex ohlc {d}: {e}")
    if not tw and not tp:
        return None
    blob = {"date": d.isoformat(), "twse": tw, "tpex": tp}
    OHLC_CACHE.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(blob, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    tmp.replace(path)
    log(f"ohlc {d} twse={len(tw)} tpex={len(tp)}")
    return blob


def load_ohlc(trade: date, no_fetch: bool) -> dict[tuple[str, str, date], dict[str, float]]:
    # need from 11/5 through trade
    d = D5
    while d <= trade:
        ensure_ohlc_day(d, no_fetch=no_fetch, need_tv=(d == trade))
        d += timedelta(days=1)
    out: dict[tuple[str, str, date], dict[str, float]] = {}
    for p in sorted(OHLC_CACHE.glob("*.json")):
        try:
            raw = json.loads(p.read_text())
            dt = date.fromisoformat(raw["date"])
        except Exception:
            continue
        if dt < D5 or dt > trade:
            continue
        for m in ("twse", "tpex"):
            for c, rec in (raw.get(m) or {}).items():
                if rec:
                    out[(m, str(c), dt)] = rec
    return out



def arrangements_asof(univ: dict[str, list[str]], trade: date) -> dict[tuple[str, str], dict[str, Optional[str]]]:
    """Per-stock 短/長多頭排列, same SMA rule as ma_arrangement (official daily closes through trade)."""
    days: list[date] = []
    for p in sorted(ma.DAY_CACHE.glob("*.json")):
        try:
            d = date.fromisoformat(p.stem)
        except ValueError:
            continue
        if d <= trade:
            days.append(d)
    series = ma.build_series(days, {m: set(cs) for m, cs in univ.items()})
    out: dict[tuple[str, str], dict[str, Optional[str]]] = {}
    for (mkt, code), rows in series.items():
        vals = [px for dt, px in rows if dt <= trade]
        short = ma.arrangement(*(ma.sma(vals, n) for n in ma.SHORT)) if len(vals) >= ma.SHORT[-1] else None
        long = ma.arrangement(*(ma.sma(vals, n) for n in ma.LONG)) if len(vals) >= ma.LONG[-1] else None
        out[(mkt, code)] = {"short": short, "long": long}
    return out


def chg_pct(a: Optional[float], b: Optional[float]) -> Optional[float]:
    if a is None or b is None or a == 0:
        return None
    return round((b / a - 1) * 100, 2)


def compute(trade: Optional[date] = None, no_fetch: bool = False) -> dict[str, Any]:
    today = fetch.today_tpe()
    trade = trade or today
    univ = load_universe()
    names, inds = load_names_industries()
    themes_mod = load_themes()
    watch = parse_watch()
    buybacks = load_buybacks(trade, no_fetch=no_fetch)
    ohlc = load_ohlc(trade, no_fetch=no_fetch)
    days = sorted({dt for *_, dt in ohlc})
    after = [d for d in days if d >= date(2026, 11, 7) and d <= trade]
    if not univ["twse"] or not univ["tpex"]:
        univ = {
            "twse": sorted({c for m, c, _ in ohlc if m == "twse" and is_common(c)}),
            "tpex": sorted({c for m, c, _ in ohlc if m == "tpex" and is_common(c)}),
        }

    arr_map = arrangements_asof(univ, trade)

    def get(m: str, c: str, d: date, k: str) -> Optional[float]:
        rec = ohlc.get((m, c, d))
        return rec.get(k) if rec else None

    recov_n = recov_d = 0
    a_rows: list[dict] = []
    b_rows: list[dict] = []
    c_rows: list[dict] = []

    for m, codes in univ.items():
        mzh = "上市" if m == "twse" else "上櫃"
        for c in codes:
            c5, l6, c6 = get(m, c, D5, "c"), get(m, c, D6, "l"), get(m, c, D6, "c")
            c20, l20 = get(m, c, D20, "c"), get(m, c, D20, "l")
            c25, l25 = get(m, c, D25, "c"), get(m, c, D25, "l")
            cN = get(m, c, trade, "c")
            tv = get(m, c, trade, "tv")
            lows = [(d, get(m, c, d, "l")) for d in after]
            lows_v = [v for _, v in lows if v is not None]
            min_l = min(lows_v) if lows_v else None
            if c20 is not None and cN is not None:
                recov_d += 1
                if cN > c20:
                    recov_n += 1

            th: list[str] = []
            if themes_mod and hasattr(themes_mod, "themes_of"):
                try:
                    th = [t for t in (themes_mod.themes_of(c) or []) if t]
                except Exception:
                    th = []
            bb = buybacks.get(c)
            base = {
                "code": c,
                "name": names.get((m, c)) or c,
                "market": mzh,
                "industry": inds.get((m, c)) or "",
                "themes": th,
                "close": cN,
                "tv": int(tv) if tv is not None else None,
                "c5": c5,
                "c6": c6,
                "l6": l6,
                "c20": c20,
                "c25": c25,
                "min_low": min_l,
                "chg_vs_c5": chg_pct(c5, cN),
                "chg_vs_c20": chg_pct(c20, cN),
                "buyback": bb["date"] if bb else None,
                "watch": watch.get(c),
                "short_arr": (arr_map.get((m, c)) or {}).get("short"),
                "long_arr": (arr_map.get((m, c)) or {}).get("long"),
            }
            if c5 is not None and cN is not None and cN >= c5:
                a_rows.append(base)
            if l6 is not None and min_l is not None and min_l >= l6:
                b_rows.append(base)
            if (
                l6 is not None
                and l20 is not None
                and l25 is not None
                and c20 is not None
                and cN is not None
                and l20 >= l6
                and l25 >= l6
                and cN > c20
            ):
                c_rows.append(base)

    def pass_tv(r: dict) -> bool:
        tv = r.get("tv")
        return tv is not None and tv >= MIN_TV

    n_before = {"reclaimed_116": len(a_rows), "no_new_low_116": len(b_rows), "held_vs_index": len(c_rows)}
    n_missing_tv = sum(1 for r in (a_rows + b_rows + c_rows) if r.get("tv") is None)
    a_rows = [r for r in a_rows if pass_tv(r)]
    b_rows = [r for r in b_rows if pass_tv(r)]
    c_rows = [r for r in c_rows if pass_tv(r)]

    def sort_key_a(r: dict) -> float:
        return -(r.get("chg_vs_c5") if r.get("chg_vs_c5") is not None else -999)

    def sort_key_b(r: dict) -> float:
        return -(r.get("chg_vs_c5") if r.get("chg_vs_c5") is not None else -999)

    def sort_key_c(r: dict) -> float:
        return -(r.get("chg_vs_c20") if r.get("chg_vs_c20") is not None else -999)

    a_rows.sort(key=sort_key_a)
    b_rows.sort(key=sort_key_b)
    c_rows.sort(key=sort_key_c)

    pct = round(100.0 * recov_n / recov_d, 1) if recov_d else None
    doc: dict[str, Any] = {
        "as_of": trade.isoformat(),
        "note": "僅盤面觀察，非投資建議。",
        "definitions": {
            "reclaimed_116": "已收回11/6跌點：最新官方收盤 ≥ 2026-11-05 官方收盤（11/6 大跌前一交易日的收盤價）。",
            "no_new_low_116": "近期未創11/6新低：2026-11-07 起至最新日，官方最低價均 ≥ 11/6 官方最低價。",
            "held_vs_index": "未跟大盤破底：11/20、11/25（指數新低日）當日官方最低價均 ≥ 11/6 最低價，且最新收盤 > 11/20 收盤。",
            "ma_filter": "多頭排列與上方「多空頭排列比例」相同：以最新官方收盤自算；短均 5＞10＞20，長均 10＞20＞60。歷史不足者不列入該篩選。",
            "tv_filter": "名單已排除最新日官方成交值（成交金額，元）< 3,000萬；門檻為不到三千萬即排除（≥3,000萬保留）。",
            "recovered_1120": "11/20收盤以上為全樣本廣度（未套用成交值過濾）。",
        },
        "tv_filter": {
            "min": MIN_TV,
            "as_of": trade.isoformat(),
            "before": n_before,
            "missing_tv": n_missing_tv,
        },
        "recovered_1120": {"n": recov_n, "universe": recov_d, "pct": pct},
        "counts": {"reclaimed_116": len(a_rows), "no_new_low_116": len(b_rows), "held_vs_index": len(c_rows)},
        "ma_counts": {
            key: {
                "all": len(rows),
                "short_bull": sum(1 for r in rows if r.get("short_arr") == "bull"),
                "long_bull": sum(1 for r in rows if r.get("long_arr") == "bull"),
            }
            for key, rows in (
                ("reclaimed_116", a_rows),
                ("no_new_low_116", b_rows),
                ("held_vs_index", c_rows),
            )
        },
        "lists": {"reclaimed_116": a_rows, "no_new_low_116": b_rows, "held_vs_index": c_rows},
        "buybacks_since": BB_SINCE.isoformat(),
        "watch_as_of": "2026-11-30",
    }
    return doc


def save(doc: dict[str, Any]) -> list[Path]:
    blob = json.dumps(doc, ensure_ascii=False, separators=(",", ":"))
    written = []
    for p in (ST / "ref_levels.json", PUB / "ref_levels.json", OUT_MS):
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
    c = doc["counts"]
    r = doc["recovered_1120"]
    print(
        f"as_of={doc['as_of']} A={c['reclaimed_116']} B={c['no_new_low_116']} C={c['held_vs_index']} "
        f"11/20以上 {r['n']}/{r['universe']} ({r['pct']}%)"
    )
    mc = doc.get("ma_counts") or {}
    before = (doc.get("tv_filter") or {}).get("before") or {}
    for key, label in (("reclaimed_116", "A"), ("no_new_low_116", "B"), ("held_vs_index", "C")):
        x = mc.get(key) or {}
        print(
            f"  {label} before={before.get(key)} all={x.get('all')} "
            f"short_bull={x.get('short_bull')} long_bull={x.get('long_bull')}"
        )


def main(argv: Optional[list[str]] = None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--date", help="YYYY-MM-DD, default today")
    p.add_argument("--no-fetch", action="store_true")
    a = p.parse_args(argv)
    trade = date.fromisoformat(a.date) if a.date else None
    doc = compute(trade=trade, no_fetch=a.no_fetch)
    paths = save(doc)
    summarize(doc)
    log("wrote", *paths)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
