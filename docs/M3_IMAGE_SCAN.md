# M3 步驟 6：本機映像建置與人工安全掃描

> 2026 年 12 月 6 日的本機測試沿用先前 ECS 優先方案的編號。現行 EC2 的首次發布實測見 [M3.5 EC2 首次發布掃描](#m35-ec2-首次發布掃描)。

2026 年 12 月 6 日先在本機建置、測試與掃描映像。映像來源是此儲存庫 `app/` 的 Vikunja 原始碼，包含 M2 的任務標題驗證修正。

## 掃描工具與放行條件

- 工具：Aqua Security Trivy 0.77.0。Windows 執行檔取自官方 GitHub Release，下載 ZIP 的 SHA-256 `a9edb7f1fa8cc1617368dc9012a949448f37e0649f3995028bf15d0915115ceb` 與官方 checksums 檔比對相同。工具與掃描快取放在未納入 Git 的 `.tools/trivy-0.77.0/`。
- 掃描對象：這次建置的完整本機映像 `aws-todolist:local-e3c4d0303820`，從 Docker daemon 讀取。正式推送與部署時須對**同一個將部署的映像 digest**重新掃描。
- 完整報告：記錄偵測到的漏洞，包括暫無修補版本者，供人工審查。
- 自動放行門檻：只要有**可修補的 HIGH 或 CRITICAL 漏洞**，即判定不通過，不得推送或部署。暫無修補版本的漏洞仍列在完整報告；若風險不適合展示，也不得放行。例外必須逐項記錄原因、影響範圍與後續修補方式，不以略過掃描代替。
- 掃描工具錯誤、資料庫下載失敗或映像不存在時，一律視為**未通過**，不可當成零漏洞。

這是 M3 的人工檢查門檻；M4 會把同樣的條件寫入 GitHub Actions，並證明不合門檻時部署沒有發生。

## 本機操作

在專案根目錄執行：

```powershell
docker build --platform linux/amd64 --progress=plain --build-arg RELEASE_VERSION=local-e3c4d0303820 -t aws-todolist:local-e3c4d0303820 app
.\.tools\trivy-0.77.0\trivy.exe image --image-src docker --scanners vuln --format json --output .tools/trivy-0.77.0/full-report.json --cache-dir .tools/trivy-0.77.0/cache aws-todolist:local-e3c4d0303820
.\.tools\trivy-0.77.0\trivy.exe image --image-src docker --scanners vuln --severity HIGH,CRITICAL --ignore-unfixed --exit-code 1 --format json --output .tools/trivy-0.77.0/gate-report.json --cache-dir .tools/trivy-0.77.0/cache aws-todolist:local-e3c4d0303820
```

最後一個命令若回傳 1，須閱讀報告分辨是有漏洞或執行錯誤。JSON 報告與資料庫留在 `.tools/`，避免把大量掃描資料直接提交到公開儲存庫。可分享的摘要與命令紀錄放在 `evidence/m3/`。

`RELEASE_VERSION` 是上游 Dockerfile 已支援的版本參數。此專案的 Git 根目錄在 `app/` 外，Docker 建置內容沒有 `.git`；若未指定該參數，上游發行腳本會呼叫 `git describe` 而失敗。版本字串只用於辨識映像來源，不等同於已推送或部署。

## 本次結果（2026-12-06）

| 檢查 | 結果 |
|---|---|
| 原始碼 | 專案 Commit `e3c4d0303820abada4e3be1bfa0e91dcfc7ea20b`；`app/` 無未提交修改 |
| 建置 | 成功；本機映像 `aws-todolist:local-e3c4d0303820`；`linux/amd64`；映像 ID `sha256:7f3191d2b5238ed3e24c4f61e6849d0c31f49d2687b970d1878307f9e857c0e4` |
| 啟動檢查 | `docker run --rm ... version` 成功，顯示 `Vikunja api version local-e3c4d0303820`、`go1.27.3` |
| 掃描 | Trivy 0.77.0 完成；完整報告 3 筆：LOW 1、MEDIUM 1、UNKNOWN 1；HIGH／CRITICAL 0 |
| 自動門檻 | 可修補的 HIGH／CRITICAL 0 筆；門檻命令退出碼 0，**M3 人工映像掃描門檻通過** |

完整報告中仍有下列發現，不能解讀為零風險：

| ID | 套件／版本 | 分級 | 修補資訊 | 後續處理 |
|---|---|---|---|---|
| `CVE-2023-36308` | `github.com/disintegration/imaging` v1.6.2 | LOW | 掃描資料無修補版本 | M4 核對使用情境與上游修補狀態 |
| `GO-2026-5932` | `golang.org/x/crypto` v0.58.0 | UNKNOWN | 報告列出更新版本；問題涉及 `openpgp` | M4 確認最終執行檔是否包含受影響的 `openpgp` 套件；尚未證明實際可觸及 |
| `CVE-2026-97054` | Go `stdlib` 1.27.3 | MEDIUM | 1.27.4 | M4 評估更新編譯器基底並重新建置、重掃 |

本次只驗證本機映像的建置、執行檔啟動與漏洞門檻；M2 業務規則測試已有獨立紀錄，這裡未重新進行完整 UI／資料庫測試。映像未推送 ECR，未部署 AWS。正式推送前須以當時最新漏洞資料庫重掃實際要推送的映像，並處理上述待辦。

原始輸出：`evidence/m3/image-build.log`、`evidence/m3/image-scan-full.log`、`evidence/m3/image-scan-gate.log`。完整 JSON：`.tools/trivy-0.77.0/full-report.json` 與 `gate-report.json`（本機保留、不提交）。

參考：[Trivy 官方安裝說明](https://www.trivy.dev/docs/latest/getting-started/installation/)、[Trivy 掃描設定](https://trivy.dev/docs/latest/configuration/filtering/)、[Go 漏洞 GO-2026-5932](https://pkg.go.dev/vuln/GO-2026-5932)、[Go 漏洞 GO-2026-6859](https://pkg.go.dev/vuln/GO-2026-6859)、[GitHub Advisory CVE-2023-36308](https://github.com/advisories/GHSA-q7pp-wcgr-pffx)。

## M3.5 EC2 首次發布掃描

2026 年 12 月 28 日，更新 Trivy 0.77.0 的漏洞資料庫後重掃舊映像。共發現 6 筆可修補的 HIGH，發布門檻因此拒絕舊映像。建置工具鏈更新至 Go 1.27.5，`golang.org/x/net` 更新至 v0.64.0，並更新其相關相依套件。

| 檢查 | 結果 |
|---|---|
| 本機建置 | `linux/amd64`，程式版本 `m35-e3c4d0303820-security`，內含 Go 1.27.5。 |
| 既有 M2 測試 | `TestTask_Create` 通過，包括空標題和純空白標題。 |
| Trivy 完整報告 | HIGH／CRITICAL 0 筆，剩 1 筆 LOW（`CVE-2023-36308`）。 |
| 放行門檻 | 可修補的 HIGH／CRITICAL 為 0，退出碼 `0`。 |
| ECR 與 EC2 | 私有儲存庫 `aws-todolist/vikunja`，標籤 `m35-407d34f956b89c60`。EC2 實際拉取並啟動同一份映像。 |

發布 digest 為 `sha256:407d34f956b89c60e497aba28e44a1d695993d860446e0cd9bb93cf282f6e55a`。這次已驗證人工掃描及從 ECR 部署的路徑。GitHub Actions 的自動放行與阻擋留待 M4。[首次上線與停機證據](M3_EC2_TERRAFORM.md#m35-首次上線與停機驗證)
