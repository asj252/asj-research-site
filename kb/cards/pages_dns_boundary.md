---
type: external_ref
id: pages_dns_boundary
title: GitHub Pages 與 Cloudflare DNS-only 的發布責任
status: verified
stance: baseline
themes: [bilingual-release]
updated: "2026-12-11"
verified_at: "2026-12-11"
verification_scope: 官方文件對分支發布、自訂網域 HTTPS 與 DNS-only 的行為；不含專案控制台設定。
---

# GitHub Pages 與 Cloudflare DNS-only 的發布責任

[返回發布主題](../themes/bilingual-release.md)

## 1. 可複用設計

GitHub Pages 支援從指定分支的 `/docs` 發布，自訂網域可在 Pages 啟用 Enforce HTTPS。[5][6] Cloudflare DNS-only 回應 DNS 查詢，但不轉送站點 HTTP／HTTPS 流量。[7]

## 2. 邊界與防重踩

DNS-only 並不提供 Cloudflare 的 HTTP 快取與代理層保護。[7] 這是本站的責任切分，不是其他站點的通則。官方文件只說明服務行為；站點回傳 200 也不等於來源分支、部署版本與披露狀態均正確。

## 3. 專案參數與驗收用法

以本專案 `main:/docs` 為建置來源；排障分別查 Pages 部署版本與網域 HTTPS、DNS 解析與代理狀態，不用重設 DNS 來修內容。記錄公開路由的實測回應，與部署資訊交叉核對。這是專案建議，不是廠商承諾。

## 4. 官方原始依據

查 GitHub Pages 的分支發布及自訂網域說明；Cloudflare 文件用官方文件庫中同頁的原始碼核對。[5][6][7]

## Sources

[5] https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site — GitHub Pages 發布來源
[6] https://docs.github.com/en/pages/configuring-a-custom-domain-for-your-github-pages-site/managing-a-custom-domain-for-your-github-pages-site — GitHub Pages 自訂網域
[7] https://raw.githubusercontent.com/cloudflare/cloudflare-docs/production/src/content/docs/dns/proxy-status/index.mdx — Cloudflare 官方文件原始碼：Proxy status