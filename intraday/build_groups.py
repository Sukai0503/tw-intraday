"""Build the local close report. No publishing or repository operations."""
import argparse
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
import json
from pathlib import Path
import re
import sys
from runpy import run_path
from types import SimpleNamespace
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
THEMES = ROOT / "intraday/themes.py"
if not THEMES.is_file():
    THEMES = Path("/workspace/intraday/themes.py")


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def fetch(url):
    with urlopen(Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=12) as response:
        return json.load(response)


def number(value):
    return float(str(value).replace(",", "").strip())


def limit_price(previous):
    """普通股漲停價，以漲停上限所在級距向下取至合法報價。"""
    prev = Decimal(str(previous))
    ceiling = prev * Decimal("1.10")
    for bound, step in [(10, "0.01"), (50, "0.05"), (100, "0.1"),
                        (500, "0.5"), (1000, "1"), (Decimal("Infinity"), "5")]:
        if ceiling < bound:
            tick = Decimal(step)
            return max(prev + tick, (ceiling // tick) * tick)


def official(day, names):
    """TWSE MI_INDEX and TPEx daily quotes. Volumes in shares."""
    quotes = {}
    compact = day.replace("-", "")
    urls = [
        f"https://www.twse.com.tw/rwd/zh/afterTrading/MI_INDEX?date={compact}&type=ALLBUT0999&response=json",
        f"https://www.tpex.org.tw/www/zh-tw/afterTrading/dailyQuotes?date={day.replace('-', '/')}&type=EW&response=json",
    ]
    for otc, url in enumerate(urls):
        try:
            result = fetch(url)
            if result.get("date", compact) != compact:
                continue
            for table in result["tables"]:
                fields = table.get("fields") or []
                if not fields or fields[0] not in ("證券代號", "代號", "股票代號"):
                    continue
                for row in table["data"]:
                    try:
                        if row[1].strip():
                            names[row[0].strip()] = row[1].strip()
                        close = number(row[2 if otc else 8])
                        volume = number(row[8 if otc else 2])
                        if min(close, volume) <= 0:
                            continue
                        diff = number(row[3 if otc else 10])
                        if not otc and "-" in re.sub("<[^>]*>", "", row[9]):
                            diff = -diff
                        quotes[row[0].strip()] = (row[1].strip(), close, volume,
                                                  diff / (close - diff) * 100, "TPEx" if otc else "TWSE")
                    except (IndexError, ValueError, ZeroDivisionError):
                        continue
        except Exception as error:
            print(url, error, file=sys.stderr)
    return quotes


def history(code, day, market, previous):
    """Return (date, high, close, shares) before the close being evaluated."""
    end = date.fromisoformat(day)
    start = end - timedelta(days=365)
    path = ROOT / f"hist/{code}.json"
    if path.exists():
        try:
            h = read(path)
            dates = [date.fromisoformat(d) for d in h["d"]]
            rows = [(d.isoformat(), number(high), number(close), number(vol)*1000)
                    for d, high, close, vol in zip(dates, h["h"], h["c"], h["v"], strict=True)
                    if high and close and vol and start <= d < end]
            if (dates[-1].isoformat() in (day, previous) and len(rows) >= 59
                    and rows[-1][0] == previous):
                return rows
        except Exception as error:
            print(path, error, file=sys.stderr)
    tz = timezone(timedelta(hours=8))
    def epoch(d):
        return int(datetime.combine(d, datetime.min.time(), tz).timestamp())
    for suffix in (["TWO", "TW"] if market == "otc" else ["TW", "TWO"]):
        try:
            result = fetch(f"https://query1.finance.yahoo.com/v8/finance/chart/{code}.{suffix}"
                           f"?period1={epoch(start)}&period2={epoch(end)}&interval=1d")["chart"]["result"][0]
            q = result["indicators"]["quote"][0]
            return [(datetime.fromtimestamp(t, tz).date().isoformat(), round(h, 3), round(c, 3), v)
                    for t, h, c, v in zip(result["timestamp"], q["high"], q["close"], q["volume"])
                    if h and c and v and t < epoch(end)]
        except Exception as error:
            print(code, suffix, error, file=sys.stderr)
    return []


def status_at(rows, i):
    close, volume = rows[i][2:]
    prior = rows[i-20:i]
    ratio = volume * 20 / sum(r[3] for r in prior)
    k = i - 1
    while k >= 0 and rows[k][1] < close:
        k -= 1
    days = i - k - 1
    stop = rows[k] if k >= 0 else None
    status = ""
    if stop and stop[1] == close:
        status = "edge"
    elif days and ratio > 1:
        status = "break"
    return dict(status=status, days=days, vr=round(ratio, 2),
                stop=stop and stop[1], stop_date=stop and stop[0])


def metrics(rows, pct, first, check_fall=True):
    i = len(rows) - 1
    close = rows[i][2]
    ma = sum(r[2] for r in rows[-60:]) / 60
    result = status_at(rows, i)
    recent = range(i-5, i) if check_fall else ()
    for k in recent:
        if first:
            if rows[k][0] != first:
                continue
            reason = "列入正式觀察"
        elif status_at(rows, k)["status"] == "break":
            reason = "帶量突破"
        else:
            continue
        start = rows[k-1][2]
        if close <= start:
            result.update(status="fall", fallback=f"{rows[k][0][5:]} {reason}，起漲點為前一日收盤 {start:g}")
    return dict(result, ok=True, close=close, pct=round(pct, 2), ma60=round(ma, 2),
                above=close > ma, below=close < ma)


def rank(rel, stocks):
    good = sorted((c for c in rel if stocks[c]["ok"]),
                  key=lambda c: (-stocks[c]["pct"], -stocks[c]["vr"], c))
    weights = [4, 4, 2]
    sizes = [len(good)*w//10 for w in weights]
    order = sorted(range(3), key=lambda i: len(good)*weights[i]%10, reverse=True)
    for i in order[:len(good)-sum(sizes)]:
        sizes[i] += 1
    a, b = sizes[:2]
    return [good[:a], good[a:a+b], good[a+b:]], sorted(set(rel)-set(good))


def optional(path):
    try:
        value = read(path)
        return value if isinstance(value, dict) else {}
    except Exception as error:
        print(path, error, file=sys.stderr)
        return {}


def calendar(day, logs):
    # Market dates are independent of observation log completeness.
    market = optional(ROOT / "data.json")
    dates = {date.fromisoformat(d).isoformat() for d in optional(ROOT / "hist.json").get("days", [])}
    if market.get("date") == day.replace("-", "") and market.get("prev_date"):
        dates.add(date.fromisoformat(market["prev_date"]).isoformat())
    return sorted(d for d in dates.union(logs) if d < day)[-5:]


def active_dispositions(day, path):
    # Keep dated alerts across closes only while their ROC date range is valid.
    alerts = {}
    old = ROOT / "groups/data.json"
    if old.exists():
        for code, stock in optional(old).get("stocks", {}).items():
            period = stock.get("disp") or ""
            match = re.fullmatch(r"(\d{3})/(\d{2})/(\d{2})[～~](\d{3})/(\d{2})/(\d{2})", period)
            if match:
                y, m, d, ey, em, ed = match.groups()
                if f"{1911+int(y)}-{m}-{d}" <= day <= f"{1911+int(ey)}-{em}-{ed}":
                    alerts[code] = period
    if path:
        current = optional(path)
        if current.get("date") == day:
            return current.get("stocks", {})
    return alerts


def build(args):
    signals = read(args.signals)
    day = signals["DATA"]["trade_date"]
    logs = {r["date"].replace("/", "-"): r for r in signals["DAILY_LOG"]}
    recorded = {d for d, log in logs.items() if isinstance(log.get("watch", log.get("obs")), list)}
    for log in logs.values():
        log.setdefault("watch", log.get("obs", []))
    if day not in recorded:
        raise ValueError(f"{day} 無正式觀察名單欄位")
    today = logs[day]
    formal = [s["code"] for s in today["watch"]]
    slight = [s["code"] for s in today.get("few", [])]
    if not formal:
        return dict(date=day, trade_date=day, formal=[], slight=slight, stocks={}, cards=[],
                    source=[], fallback=False, warnings=[])
    themes = SimpleNamespace(**run_path(str(args.themes)))
    notes = {s["code"]: s for s in today["watch"] + today.get("few", [])}
    previous = calendar(day, logs)
    if not previous:
        raise ValueError("無前一交易日資料")
    warnings = set()
    for d in previous:
        if d not in recorded:
            warnings.add(f"缺少 {d} 正式觀察紀錄，略過跌回起漲點判斷")
    first = {}
    for d in previous:
        for s in logs.get(d, {}).get("watch") or []:
            first.setdefault(s["code"], d)

    heat = optional(ROOT / "heat_close.json")
    members = {s[0]: s for s in heat.get("stocks", []) if len(s) >= 16}
    names = dict(getattr(themes, "STOCK_NAMES", {}))
    prices = optional(ROOT / "close_all.json").get("px", {})
    names.update({c: row[0] for c, row in prices.items() if row and row[0]})
    names.update({c: s[1] for c, s in members.items() if s[1]})
    names.update({c: s["name"] for c, s in notes.items()})
    extra = read(ROOT / "intraday/groups_relations.json")
    for peers in extra.values():
        for code, (_, name, _) in peers.items():
            names.setdefault(code, name)
    cards = []
    codes = set(formal)
    for c in formal:
        rel = {}
        for theme in themes.themes_of(c):
            peers = themes.T[theme].split() + [x for x, s in members.items()
                                               if heat["groups"][s[2]] == theme]
            for x in dict.fromkeys(peers):
                if x != c:
                    rel.setdefault(x, []).append(dict(type="同族群", detail=theme, source="themes.py／熱力資料"))
        for x, (kind, name, why) in extra.get(c, {}).items():
            if x != c and names.get(x, name) == name:
                names[x] = name
                rel.setdefault(x, []).insert(0, dict(type=kind, detail=why, source="groups_relations.json"))
        cards.append(dict(code=c, themes=themes.themes_of(c), rel=rel))
        codes.update(rel)

    quotes = official(day, names)
    if heat.get("date") == day.replace("-", ""):
        for c, s in members.items():
            if s[8] and s[15] and s[4] is not None and c not in quotes:
                try:
                    quotes[c] = (s[1], number(s[8]), number(s[15])*1000, number(s[4]), "heat_close")
                except ValueError:
                    continue

    alerts = active_dispositions(day, args.dispositions)
    stocks = {}
    for c in sorted(codes):
        s = dict(name=names.get(c, c), ok=False, missing="無完整成交資料")
        if c in quotes:
            name, close, volume, pct, source = quotes[c]
            s.update(name=name or s["name"], source=source)
            try:
                rows = history(c, day, members[c][7] if c in members else None, previous[-1])
                if len(rows) >= 59 and rows[-1][0] == previous[-1] and min(close, volume) > 0:
                    recent = [r[0] for r in rows[-5:]]
                    complete = recent == previous and all(d in recorded for d in recent)
                    for d in set(recent).difference(recorded):
                        warnings.add(f"缺少 {d} 正式觀察紀錄，略過跌回起漲點判斷")
                    if recent != previous and all(d in recorded for d in recent):
                        missing = sorted(set(previous).difference(recent))
                        warnings.add(f"{c} 近五日行情與交易日不符（缺 {', '.join(missing)}），略過跌回起漲點判斷")
                    if Decimal(str(close)) == limit_price(rows[-1][2]):
                        s["limit"] = True
                    rows.append((day, close, close, volume))
                    s.update(metrics(rows, pct, first.get(c), complete))
                    s.pop("missing")
            except Exception as error:
                print(c, error, file=sys.stderr)
        note = notes.get(c, {}).get("note") or ""
        if "已漲停" in note:
            s["limit"] = True
        if alerts.get(c) or "處置" in note:
            s["disp"] = alerts.get(c) or note
        s.update(code=c, excluded=c in ("6285", "4953"),
                 obs="正式" if c in formal else "稍微" if c in slight else "")
        stocks[c] = s
    for card in cards:
        card["tiers"], card["missing"] = rank(card["rel"], stocks)
    sources = sorted({s["source"] for s in stocks.values() if s["ok"]})
    return dict(date=day, trade_date=day, warnings=sorted(warnings),
                formal=formal, slight=slight, stocks=stocks, cards=cards,
                source=sources, fallback="heat_close" in sources)


def save(data, output):
    total = len(data["stocks"])
    valid = sum(s["ok"] for s in data["stocks"].values())
    if data["formal"] and (not valid or (total-valid)*4 >= total):
        raise ValueError(f"有效行情 {valid}/{total}，缺資料達 25% 或無有效行情")
    tmp = output.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
                   encoding="utf8")
    tmp.replace(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--no-push", action="store_true", help="僅寫本機檔案（預設）")
    parser.add_argument("--themes", type=Path, default=THEMES)
    parser.add_argument("--signals", type=Path, default=ROOT / "signals/data.json")
    parser.add_argument("--dispositions", type=Path, help="當日處置清單 JSON")
    args = parser.parse_args()
    try:
        save(build(args), ROOT / "groups/data.json")
    except Exception as error:
        print(f"更新失敗，保留原檔：{error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
