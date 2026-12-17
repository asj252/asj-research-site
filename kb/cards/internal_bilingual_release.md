---
type: internal_finding
id: internal_bilingual_release
title: 首發的資料契約、驗收與回復
status: verified
stance: our_finding
themes: [bilingual-release]
updated: "2026-12-11"
verification_scope: 專案 README 與首發驗收記錄；另複查公開雙語路由和提交。回復流程未演練。
---

# 首發的資料契約、驗收與回復

[返回發布主題](../themes/bilingual-release.md)

## 1. 首發實測與證據界線

- 首發驗收記錄：15 項測試通過、雙語各九筆、18 個詳頁 HTTPS 200，HTTP 301 轉 HTTPS。已重新以公開站點確認兩語首頁與各九條詳頁路徑，以及 HTTP 301；未重跑首發測試。[1][2]
- 首發記錄的建置 SHA 是 `6d1210b35a30425116b77ecf470f5210895b17cd`，以 GitHub Pages `main:/docs` 發布、Cloudflare DNS-only；公開提交和設計文件可查。HTTP 狀態不證明內容核准、手機排版或 DNS 控制台設定。[3][4]

## 2. 不採用的做法與防重踩

- 不在公開 repo 留私審稿、審閱註記或稿源定位，即使不輸出到 `docs/` 也不行；公開儲存庫與網站輸出不是同一披露邊界。只匯入逐篇核准的題名、短介、長文及披露。就原論文或參考書目建議外連時，先確認版本／書目身分，再用未登入瀏覽器檢查最終落點與內容；200 不是可讀性的充分條件。未核實或未獲准的連結不加，未核准無外連介紹的作品不發布。
- 不以固定常數封死九篇、不把空資料或測試探針當發布預覽，不手修生成的 HTML。發布驗收使用顯式篇數；改資料或生成器後重建。[4]

## 3. 資料與發布驗收（下次照做）

- **契約**：`papers.json` 每筆精確使用 `slug`、`discipline`、`title_en`、`title_zh`、`summary_en`、`summary_zh`、`details`、`status`、`url`；唯一 slug、分類受控、陣列順序即列表順序。`details` 限 `en`／`zh`，兩語各要求研究問題、方法、發現、限制、非空精選書目，可加背景與意義。正文用純文字區塊，不混入 HTML 或稿源定位；書目含 `citation` 及可為 `null` 的 `url`，與原論文外連分開。`preprint` 需已核實與核准的 HTTPS 外連，只在詳頁顯示；核准無外連時用 `unlinked`／`url: null`，仍生成兩語完整站內詳頁。[4]
- **建置閘門**：核准資料寫入後，先執行 `python3 -B -m unittest -v` 再執行 `python3 -B build.py --expect-count 9`（九是首發值，之後用當批核准數）。數量不符、空資料或欠缺任一語必填內容，應在寫頁前失敗。資料格式驗證不替代人工內容與披露核准。[4]
- **全路徑**：比對 `/`、`/zh/` 的數量、分類、順序及兩套 `/papers/<slug>/`、`/zh/papers/<slug>/` 的對應篇目；由兩語首頁點入、直接深連、同篇切換語言並測目錄錨點。檢查 CSS、相對導覽在專案子路徑仍可用，正式域名的 canonical／hreflang 正確。正式發布後確認 HTTPS 200、HTTP 301 指向正確 HTTPS URL，並查頁面內容而非只記狀態碼。[4]
- **閱讀與披露**：在手機與桌面比對已核准的兩語題名、短介、長文、結果／限制、書目與連結行為。手機表格應只在表格容器內橫向捲動、不撐寬整頁，並檢查語意表名與鍵盤焦點；每篇每語最多三表。`unlinked` 須保留站內詳頁而無原論文外連。[4]

## 4. 公開證據與回復規則

[專案 README](../../README.md) 是契約與建置入口；上列首發記錄以固定提交連結為準。以下是**尚未演練的回復建議**：

1. 先記錄異常範圍、失效路徑、實際部署 SHA、上一個通過驗收的 SHA。若內容、路由或生成資產出錯，取得發布授權後，以可追溯的回復提交將核准資料、生成器及 `docs` 成品恢復到同一已知良好版本；先驗收再由同一 `main:/docs` 發布，不直接補 HTML、不改寫 Git 歷史、不動 DNS。
2. 若是部署來源、網域或 TLS 故障，先查 Pages 建置狀態、`main:/docs`、自訂網域與 HTTPS，再查 DNS 對應與代理狀態；只有證據指向設定漂移且另獲授權時，才復原最後已知良好設定。不把改 DNS 或啟用代理當作通用排障手段。
3. 等新部署完成，核對部署 SHA，再用新連線重查 HTTP → HTTPS、兩語列表、全部詳頁與預期內容，確認才結案。若涉及誤披露，單純回復不會抹除 Git 歷史、快取或已發布副本，須另行處理。[4]

## Sources

[1] https://asj.stoneware.tech — 英文正式站
[2] https://asj.stoneware.tech/zh — 繁中正式站
[3] https://github.com/asj252/asj-research-site/commit/6d1210b35a30425116b77ecf470f5210895b17cd — 公開發布提交
[4] https://github.com/asj252/asj-research-site/blob/6d1210b35a30425116b77ecf470f5210895b17cd/README.md — 發布版本的專案 README