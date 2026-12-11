# M2：任務標題驗證與失敗／修復測試

## 目標

建立任務時，標題不能是空字串，也不能只含空格或 Tab。這是後端模型層的規則；本階段驗證測試能先抓到問題，再證明修正有效。GitHub Actions 的合併與部署阻擋屬於 M4，不能因本機測試通過就宣稱已完成。

## 程式與測試

- `app/pkg/models/tasks.go` 的 `validateTaskForCreation` 原本只檢查 `t.Title == ""`，因此空白字元組成的標題會通過。
- `app/pkg/models/tasks_test.go` 的 `TestTask_Create` 原有 `empty title` 子測試；新增 `whitespace only title` 子測試，輸入 `" \t "` 並要求回傳 `ErrTaskCannotBeEmpty`。
- 最小修正為先以 `strings.TrimSpace` 去除前後空白，再判斷結果是否為空。非空白文字的標題保持原樣，不修改使用者輸入內容。
- 本次規則及測試只針對**建立任務**；更新既有任務的標題不在這個測試案例的驗證範圍。

## 實測順序與結果（2026-11-28）

| 階段 | 指令中的測試篩選 | 結果 | 觀察 |
|---|---|---|---|
| 原有程式基準 | `^TestTask_Create/empty_title$` | 通過，exit 0 | 原本的空字串規則有效 |
| 先加入新測試，尚未修正程式 | `^TestTask_Create/whitespace_only_title$` | 失敗，exit 1 | `An error is expected but got nil.`；模型錯誤地接受空白標題 |
| 修改檢查條件後 | `^TestTask_Create$` | 通過，exit 0 | 整組建立任務測試含新子測試均通過 |

測試使用官方 `golang:1.27` Docker image（當次 Go 1.27.4）與容器內的 Mage 1.17.2，依上游 `app/AGENTS.md` 透過 `mage test:filter` 執行。Go 依賴與編譯快取放在 Docker volumes；沒有在 Windows 安裝 Go／Mage，也沒有使用 AWS。原始完整輸出保留於本機 `evidence/m2/baseline.log`、`red.log`、`green.log`；這些 `.log` 檔依專案 `.gitignore` 不提交公開程式庫。

## 如何理解這次驗證

2026-12-11 在獨立副本中，對修正前後各重跑一次同樣的純空白標題子測試。兩張輸出截圖與圖說見 [M1 與 M2 本機驗收圖說](M1_M2_TEST_EVIDENCE.md)。

測試先失敗很重要：若它在修正前就通過，不能證明它能抓到這個缺陷。修正後以同一測試加上其他建立任務案例驗證，才可說這條規則在本機受到保護。M4 仍須把後端測試放進 PR 必過檢查，並展示測試失敗時不能合併或部署。
