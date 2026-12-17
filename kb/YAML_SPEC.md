# KB YAML 規範

採用 Persona Masks `references/kb-yaml.md` 的通用格式（2026-12-11）；此處只摘錄本站使用的類型，無自訂擴充。適用主題與證據卡；索引及協議沿用各自模板。

- UTF-8，首行 `---`，其後為 YAML mapping，以獨立 `---` 結束。用安全解析器讀取，拒絕重鍵。日期用帶引號、日曆有效的 `YYYY-MM-DD`；列表寫成 YAML sequence。
- 通用必填：下表的 `type`、穩定識別、非空 `title`、合法 `status`、非空字串列表 `themes`、更新日期 `updated`。更新日期不是核驗日期。主題與證據卡分別保證各自識別唯一；專案自身卡命名為 `internal_{slug}.md`。

| `type` | 穩定識別與額外必填 | `status` |
|---|---|---|
| `kb_theme_synthesis` | `theme_id`；`core_items` 為穩定識別列表，可為空 | `active`／`deprecated` |
| `external_ref` | `id` 或 `citekey`；`stance` 為 `baseline`／`supports`／`contradicts`／`methodology` | `skimmed`／`verified`／`deprecated` |
| `internal_finding` | `id` 或 `citekey`；`stance: our_finding` | `skimmed`／`verified`／`deprecated` |

- `id`、`citekey` 同時存在時須逐字相等。`themes` 是路由歸屬，不替代 `theme_id`；`core_items` 必須能在所屬主題的矩陣找到對應卡。
- `sources`、`verifiedBy`、`triggers` 若用，皆為非空字串列表；`verification_scope` 為非空字串。`verified_at` 只記實際核驗日期。`verified` 限於實際核對的範圍，不等於獨立審查；`active` 只表示仍可從索引查閱。
- 經核實的負結果用 `status: verified` 搭配 `outcome: negative_result`；若封存可記 `deprecated_reason`（`superseded`／`flawed`／`off_scope`／`stale_api`）。若為 `superseded`，必填 `superseded_by`，正文附後繼連結。
