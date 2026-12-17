---
type: kb_theme_synthesis
theme_id: bilingual-release
title: 雙語靜態站發布
status: active
themes: [bilingual-release]
updated: "2026-12-11"
core_items: [internal_bilingual_release, pages_dns_boundary]
---

# 雙語靜態站發布

[返回 KB 索引](../README.md)

## Current picture

- 現行決策：私審留在公開倉庫外；公開站由單一資料契約產生中英列表與詳頁，原論文外連是獨立的披露決定。首發九篇是發布驗收參數，不是生成器容量。
- 首發記錄：15 項測試通過、雙語各九筆；18 個詳頁 HTTPS 200，HTTP 301 轉 HTTPS。行動版與逐篇內容的人工檢查不能由這些數字取代。
- 其餘章節：`## 1. 全局現狀與本專案的核心切入點 / 決策主張`、`## 2. 流派演進與本專案內部探索脈絡`、`## 3. 橫向對比與內部實測路由矩陣`、`## 4. 待驗證問題與決策素材庫`

## 1. 全局現狀與本專案的核心切入點 / 決策主張

把內容核准、靜態建置、線上部署分成三關。核准雙語題名、首頁短介、詳頁長文和披露（狀態、原論文外連、參考來源及其外連）是逐項決定，不因頁面生成成功就放行。沒有獲准的原論文外連，仍可在作者明確核准無外連時提供完整站內詳頁。

## 2. 流派演進與本專案內部探索脈絡

選擇結構化資料產生靜態雙語頁，而非逐頁手改或把私人審閱資料混入公開倉庫。用顯式預期篇數攔下首發空集或漏篇，不在程式硬編九篇；發布來源固定為 GitHub Pages `main:/docs`，Cloudflare 僅做 DNS。有問題先區分內容／路由、部署來源和 DNS／TLS，避免用改 DNS 掩蓋錯誤內容或路由。

## 3. 橫向對比與內部實測路由矩陣

| Citekey / ID | 來源 | Stance | 核心設計／結論 | 驗證規模／指標 | 對本專案的意義或邊界 |
|---|---|---|---|---|---|
| [internal_bilingual_release](../cards/internal_bilingual_release.md) | 專案自身 | `our_finding` | 資料、披露、雙語全路徑驗收與回復 | 首發 15 項測試、雙語各九筆、18 個詳頁 | 到站不等同內容正確；九篇不鎖死增補 |
| [pages_dns_boundary](../cards/pages_dns_boundary.md) | 官方文件 | `baseline` | Pages 管發布及 HTTPS，Cloudflare DNS-only 不代理 HTTP | 核對三份官方文件 | 文件說明服務責任，不證明本專案設定或每次上線成功 |

## 4. 待驗證問題與決策素材庫

下次增補先更新該次核准篇數，重新驗證所有正式路徑、雙語切換、手機表格及內容。發生故障時依專案自身卡回復並重跑驗收；回復流程是操作建議，不宣稱已演練。
