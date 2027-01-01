# 觀察股相關個股

使用 Python 3.11 以上版本，僅需標準函式庫。從 repo 根目錄執行。

## 每日盤後

在 nightly routine 或 publish_signals.py 完成當日 signals/data.json、data.json、hist.json、hist/ 與 heat_close.json 更新後，於既有發布步驟之前執行以下指令。

```sh
python3 intraday/build_groups.py --no-push
```

請檢查結束碼。成功時才使用新的 groups/data.json。失敗時記錄標準錯誤並跳過本頁更新。產生器只寫本機檔案，沒有推送或部署功能。既有 12/31 快照可直接用靜態 HTTP 伺服器預覽，已移除 --replay。

當日正式名單明確為空陣列時，直接寫入當日 trade_date、空的 formal、cards 和 stocks，回傳 0，不抓行情。頁面顯示「本日（日期）沒有正式觀察類股」。若缺少當日紀錄或名單欄位，仍保留舊檔並回傳 1。

## 指定輸入

```sh
python3 intraday/build_groups.py --no-push \
  --signals /path/to/signals/data.json \
  --themes /path/to/themes.py \
  --dispositions /path/to/dispositions.json
```

- --signals 預設使用 repo 的 signals/data.json，以 DATA.trade_date 選取 DAILY_LOG 的 watch 或舊版 obs，few 僅做標示。
- --themes 優先使用 repo 的 intraday/themes.py，缺檔時預設使用 /workspace/intraday/themes.py。只指定可信任的 Python 檔。補充關係由 intraday/groups_relations.json 維護。
- --dispositions 可選。當日清單範例如下。沒有當日檔案時沿用上次輸出中仍在有效期間內的處置紀錄，並從觀察名單備註補足提醒。

```json
{"date":"2026-12-31","stocks":{"5388":"115/12/30～116/01/08"}}
```

## 資料品質與計算

- TWSE、TPEx 收盤行情缺漏時使用同日 heat_close.json。每檔 source 記錄來源，頂層 source 列出有效來源，fallback 為 true 時頁面顯示「部分資料為備援」。
- 以市場交易日和名單日期核對前一交易日。本地日線須更新至前一交易日或當日，當日行情只計一次。歷史不足或損毀時嘗試 Yahoo。前五個交易日的正式名單不完整時略過跌回起漲點判斷，在 JSON 的 warnings 陣列記錄缺漏日期，頁面不顯示警告。
- 按漲跌幅、量比降冪排序，依 4：4：2 分組。收盤高於前高且量大於前 20 日均量才算帶量突破，等於前高只算區間上緣。跌回起漲點以近五日首次正式列入前一日收盤為準，其他個股用同期帶量突破前一日收盤。僅在收盤等於前一交易日收盤 × 1.10 依台股升降單位向下取整的漲停價（至少一個升降單位），或名單備註含「已漲停」時標示「已漲停」。
- 缺資料者不分組，名稱從交易所清單、close_all.json、熱力資料、族群與關係對照補足。當日有正式名單時，以不重複個股計算，無有效個股或缺資料比例達 25% 時回傳 1，保留上一份輸出。必要輸入讀取失敗也回傳 1。通過檢查後才以暫存檔替換正式檔。
