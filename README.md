# 中英研究索引

這是以 Python 3 標準函式庫產生的靜態網站。英文 `/`、繁體中文 `/zh/` 共用樣式；頁面切換、同篇錨點與樣式使用相對路徑。Canonical 及 hreflang 指向正式網域 `https://asj.stoneware.tech/`。預定由 GitHub Pages 的 `main:/docs` 發布，Cloudflare 僅供 DNS 使用。

## 本機測試與重建

```sh
python3 -B -m unittest -v
python3 -B build.py
```

`build.py` 讀同目錄的 `papers.json`，產生 `docs/index.html`、`docs/zh/index.html` 及每篇的雙語詳頁 `docs/papers/<slug>/index.html`、`docs/zh/papers/<slug>/index.html`。頁面只使用相對導覽和樣式路徑，可置於 GitHub Pages 的專案子路徑。列表上方的學科索引分組提供篇目捷徑，不改變主列表的陣列順序。請修改產生器而非生成頁；樣式在 `docs/style.css` 維護。目前資料含作者核准的九筆首發作品，兩語首頁各列九篇並各有九個詳頁。自動化測試的最小探針不進入 `papers.json` 或 `docs/`，也不可用於 HTTP 預覽。

互動熱圖由同目錄的 `heatmap.html` 單一範本生成 `docs/heatmap/index.html` 和 `docs/zh/heatmap/index.html`。請修改範本後重建，不直接編輯生成頁。兩語首頁導覽各連至同語熱圖，熱圖以相對連結切換語言或返回同語列表。圖表與說明視窗需要 JavaScript，不載入外部資源。建置會在寫頁前核對熱圖路徑與生成標記；若已有手寫、改動或衝突檔案，先確認來源，不直接覆寫。

## 資料契約與驗收

只在作者逐篇核准後，將已核對的資料加入 `papers.json`。每筆精確使用 `slug`、`discipline`、`title_en`、`title_zh`、`summary_en`、`summary_zh`、`details`、`status`、`url`；陣列順序就是主列表顯示順序。Slug 須唯一，僅用小寫英數和單一連字號分隔。雙語題名、首頁簡介及詳頁內容均必填，使用純文字。

`discipline` 為單一控制詞彙鍵：

| 鍵 | 繁中 | English |
|---|---|---|
| `linguistics` | 語言學與語用推論 | Linguistics & Pragmatic Inference |
| `behavioral-social-sciences` | 行為與社會科學 | Behavioral & Social Sciences |
| `ai-evaluation-measurement` | AI 評估與測量 | AI Evaluation & Measurement |

### 雙語研究導讀

`details` 只含 `en`、`zh` 兩個語言物件。每語都要有 `question`（研究問題）、`method`（方法）、`findings`（主要發現）、`limitations`（限制）及 `references`；可加 `context`（背景與前人研究）和 `implications`（意義與後續問題）。導讀依「研究問題 → 背景（如有）→ 方法 → 主要發現 → 限制 → 意義（如有）→ 精選參考文獻」排序，頁首自動建立小節目錄。舊版四個字串不再接受，請各轉成區塊陣列，再補入長文及參考文獻。

除 `references` 外，每節都是**按閱讀順序排列的區塊陣列**，至少含一個 `paragraph`，可有多段。以下是各種區塊的精確欄位，不是站點資料：

| `type` | 其他必填欄位 |
|---|---|
| `paragraph` | `text`：單一純文字段落；每段一塊 |
| `heading` | `text`：節內小標，後接相關內容 |
| `list` | `items`：非空的純文字字串陣列 |
| `table` | `caption`：純文字表名；`columns`：2–4 個欄標題；`rows`：至少一列，每列為與欄數相同的純文字字串陣列 |

每篇每語最多三表。保留真正需要對照的欄列，較長解釋放回正文。表格保留語意標題，窄螢幕時在表格區內橫向捲動，鍵盤可聚焦。

`details.en.references` 與 `details.zh.references` 各是按顯示順序排列的陣列，每筆只含 `citation`（非空的公開書目純文字，例如以作者、年份及題名描述）與 `url`（已核實且獲准的第三方 HTTPS 落點，沒有就填 `null`）；不必重複整份書目。`url` 只接受 arXiv、DOI、SSRN 與現行 ACL Anthology 文章格式，不能重複本篇的原論文 URL。`null` 仍顯示書目但不加連結。原論文外連仍由每筆頂層的 `status`／`url` 管理，與第三方書目分開。

文字會逸出，不執行 HTML、JavaScript 或 Markdown；正文不要貼裸 URL、內部資料來源路徑、檔名或審稿定位。生成器拒絕常見 URL、檔案路徑與稿源檔名格式，但無法判定所有私有字串、書目真偽、連結重新導向、文案深度或核准狀態，仍須逐篇人工核對。

- `preprint`：僅在書目已核實且外連經作者核准時使用。`url` 必須為 HTTPS 的 arXiv 摘要頁（現行數字格式，可含版本）、DOI 落點或 SSRN 論文頁（唯一參數為 `abstract_id`）。只接受明列的主機與定址格式；不接受帳密、連接埠、非必要參數、百分比編碼或 fragment。產生器只檢查格式，不會連線核實書目、重新導向或內容。外連只在詳頁顯示，並明確標示。
- `unlinked`：須經作者核准無連結介紹；`url` 為 `null`，仍有完整本站雙語詳頁，但不顯示論文外連。尚不支援 `published`，請勿將正式出版品冒標為預印本。

所有資料先驗證才寫頁。首發要求九篇；**資料核准並寫入後**，執行：

```sh
python3 -B -m unittest -v
python3 -B build.py --expect-count 9
```

篇數驗收須明確指定正整數。數量不符、任一語導讀缺少必填小節或段落、任一語沒有精選參考文獻，均不重寫頁面。核對兩語各九筆列表及各九篇詳頁、清楚區分研究發現與限制、分類與順序一致、小節及同篇語言錨點可用、原論文及書目外連皆已核對且獲准，並依核准範圍在手機及桌面瀏覽器確認表格及長文。命令不代替作者核准內容、披露或上線。未取到核准資料前，不進行九篇預覽或發布。

## 移除或改名

詳頁的生成標記包含相對檔名與頁面內容的雜湊。重建只清除路由內已不再使用、標記吻合且未改動的生成詳頁；不刪同目錄的其他檔案。保留沒有生成標記或已被手改的檔案；若它佔用了保留的 `papers/<slug>/index.html` 或 `zh/papers/<slug>/index.html`（或路徑出現連結／檔案衝突），建置會在寫頁前停止。手動確認來源並移出發佈目錄後再重建；不要為了通過檢查替手寫檔加生成標記。清除目前生成頁不會刪除 Git 歷史、遠端快取或已發布副本。
