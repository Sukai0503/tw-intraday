# Codex task: tw-intraday 「觀察股相關個股」 data-driven page

Repo: Sukai0503/tw-intraday only. Work locally. Do NOT push, do NOT commit to main/data/inputs, do NOT deploy. KAI must give a separate go-live OK.

## Goal
Turn the approved local layout preview into a real, data-driven page that updates after each close.

Approved preview (layout must stay the same):
/workspace/intraday-groups-preview/groups/index.html
Screenshots: /workspace/intraday-groups-preview/mobile.png, desktop.png, mobile-extra.png
Preview calculation helpers (reference only): /workspace/intraday-groups-preview/_source/

## Requirements
- Separate nav page titled 「觀察股相關個股」. Add the nav link only in a local copy of existing pages (/, /signals/, /lr/). Do not modify the live checkouts /workspace/intraday/site or /workspace/intraday/site-data.
- One collapsible card per formal 觀察類股 of the latest close list. First card open.
- Related stocks split into 第一組 / 第二組 / 第三組 by that day's strength, using the approved preview method: sort by that day's change %, tie-break by volume ratio, split in the 4:4:2 proportion. Stocks with missing data are shown as 「資料缺」 and not placed in a group.
- Each related stock labeled 同族群 / 上下游 / 同集團.
- Show change %, volume ratio vs prior 20-day average, MA position (季線上/季線下), consolidation/breakout day count as in the preview.
- Status tags: 帶量突破 / 來到區間上緣 / 跌回起漲點.
  - 來到區間上緣: close equals the prior high and does not exceed it. This is NOT a breakout (KAI's rule).
  - 帶量突破: close above the prior high, with volume above the prior 20-day average (preview convention; document it).
  - 跌回起漲點: follow the existing observation-log definition where the stock was a formal observation in the prior 5 trading days (起漲點 = close of the trading day before it was first listed as a formal observation). For other related stocks, keep the preview convention and document it.
- 6285 啟碁 and 4953 緯致 marked 「不列入下單計畫」.
- Add a simple per-card indicator of how many related stocks followed (counts of 帶量突破 / 來到區間上緣), kept uncluttered. The preview already shows per-tier counts and 「各組帶量突破」 on the card header; keep that style.
- Do NOT add per-stock right-side condition checks.
- No buy/sell advice wording.
- Taiwan Traditional Chinese. Mobile-first. Match existing site CSS.

## Data
- Formal observation lists: /workspace/market-signals/observations.md. Latest close list is 2026-12-31:
  正式：2345智邦(已漲停)、6414樺漢、2451創見、6285啟碁、3227原相、2474可成、2603長榮、2618長榮航
  稍微：3596智易(已漲停)、4541晟田(已漲停)、6139亞翔、2634漢翔、5388中磊(處置中)、6667信紘科、2049上銀、4576大銀微系統、1597直得、5474聰泰、5483中美晶、6488環球晶、4571鈞興-KY、3019亞光、3380明泰、4906正文、2301光寶科、8299群聯、2610華航
- Relationships: /workspace/intraday/themes.py groups plus curated mapping in /workspace/intraday-groups-preview/_source/relations.py and extra.json. Only confident relations. Label source.
- Prices: same sources existing scripts use (TWSE/TPEx/Yahoo). Cached preview downloads are under /workspace/intraday-groups-preview/_source/raw/.

## Output
- Page reads groups/data.json (generated), not hardcoded 12/31 HTML.
- Script generates groups/data.json and can run in the after-close flow.
- Provide --no-push local mode. Do not wire any push.
- Document the exact command to hook into publish_signals.py or the nightly routine, but do not edit those scripts to push.
- Build locally with 12/31 data.
- Put the local build under /workspace/intraday-groups-feature/ (standalone). Do not write into site or site-data.

## Done when
- Local page matches the approved layout and is driven by groups/data.json for 12/31.
- Generator runs with --no-push and writes only local files.
- No git push, no deploy.
