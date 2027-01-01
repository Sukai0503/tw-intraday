"""Build the local close report. No publishing or repository operations."""
import argparse
from datetime import date, datetime, timedelta, timezone
import json
from pathlib import Path
import re
import sys
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "_codex_spec/source"
sys.path.insert(0, str(SOURCE))
sys.dont_write_bytecode = True
import themes


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def fetch(url):
    with urlopen(Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=12) as response:
        return json.load(response)


def number(value):
    return float(str(value).replace(",", "").strip())


def official(day):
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
                        close = number(row[2 if otc else 8])
                        volume = number(row[7 if otc else 2])
                        if min(close, volume) <= 0:
                            continue
                        diff = number(row[3 if otc else 10])
                        if not otc and "-" in re.sub("<[^>]*>", "", row[9]):
                            diff = -diff
                        quotes[row[0].strip()] = (row[1].strip(), close, volume,
                                                  diff / (close - diff) * 100)
                    except (IndexError, ValueError, ZeroDivisionError):
                        continue
        except (OSError, ValueError, KeyError, TypeError) as error:
            print(url, error, file=sys.stderr)
    return quotes


def history(code, day, market):
    """Return (date, high, close, shares) before the close being evaluated."""
    end = date.fromisoformat(day)
    start = end - timedelta(days=365)
    path = ROOT / f"hist/{code}.json"
    if path.exists():
        h = read(path)
        rows = [(date.fromisoformat(d).isoformat(), high, close, vol * 1000)
                for d, high, close, vol in zip(h["d"], h["h"], h["c"], h["v"])
                if high and close and vol and start <= date.fromisoformat(d) < end]
        if rows and end - date.fromisoformat(rows[-1][0]) <= timedelta(days=3):
            return rows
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
        except (OSError, KeyError, ValueError, TypeError, IndexError):
            continue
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


def metrics(rows, pct, first):
    i = len(rows) - 1
    close = rows[i][2]
    ma = sum(r[2] for r in rows[-60:]) / 60
    result = status_at(rows, i)
    for k in range(i-5, i):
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


def build(replay=False, online=False):
    signals = read(ROOT / "signals/data.json")
    day = signals["DATA"]["trade_date"]
    logs = {r["date"].replace("/", "-"): r for r in signals["DAILY_LOG"]}
    for log in logs.values():
        log.setdefault("watch", log.get("obs", []))
    today = logs[day]
    formal = [s["code"] for s in today["watch"]]
    slight = [s["code"] for s in today.get("few", [])]
    notes = {s["code"]: s for s in today["watch"] + today.get("few", [])}
    previous = sorted(d for d in logs if d < day)[-5:]
    first = {}
    for d in previous:
        for s in logs[d]["watch"]:
            first.setdefault(s["code"], d)

    heat = read(ROOT / "heat_close.json")
    members = {s[0]: s for s in heat["stocks"]}
    names = {c: s[1] for c, s in members.items()}
    names.update({c: s["name"] for c, s in notes.items()})
    # extra.json is the reviewed subset of relations.EXTRA (see source/fetch.py).
    extra = read(SOURCE / "extra.json")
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
                rel.setdefault(x, []).insert(0, dict(type=kind, detail=why, source="extra.json"))
        cards.append(dict(code=c, themes=themes.themes_of(c), rel=rel))
        codes.update(rel)

    cached = {}
    if replay:
        snapshot = read(SOURCE / "calculated.json")
        if snapshot["date"] != day:
            raise ValueError("預覽行情日期與觀察名單不符")
        cached = snapshot["stocks"]
    quotes = official(day) if online else {}
    if heat["date"] == day.replace("-", ""):
        for c, s in members.items():
            if s[8] and s[15] and s[4] is not None:
                quotes.setdefault(c, (s[1], s[8], s[15]*1000, s[4]))
    stocks = {}
    for c in sorted(codes):
        s = cached.get(c, dict(name=names.get(c, c), ok=False, missing="無完整成交資料"))
        if not replay and c in quotes:
            name, close, volume, pct = quotes[c]
            s["name"] = name
            rows = history(c, day, members[c][7] if c in members else None)
            if len(rows) >= 59 and [r[0] for r in rows[-5:]] == previous:
                rows.append((day, close, close, volume))
                s.update(metrics(rows, pct, first.get(c)))
                s.pop("missing")
        note = notes.get(c, {}).get("note", "")
        if "漲停" in note:
            s["limit"] = True
        if "處置" in note:
            s["disp"] = note
        s.update(code=c, excluded=c in ("6285", "4953"),
                 obs="正式" if c in formal else "稍微" if c in slight else "")
        stocks[c] = s
    for card in cards:
        card["tiers"], card["missing"] = rank(card["rel"], stocks)
    return dict(date=day, formal=formal, slight=slight, stocks=stocks, cards=cards)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--no-push", action="store_true", help="僅寫本機檔案（預設）")
    parser.add_argument("--replay", action="store_true", help="使用同日核可預覽的行情指標")
    args = parser.parse_args()
    data = build(args.replay, not args.replay)
    output = ROOT / "groups/data.json"
    tmp = output.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
    tmp.replace(output)
