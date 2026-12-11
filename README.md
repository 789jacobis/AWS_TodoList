# AWS 容器化任務管理系統專題

這是雲端工程師課程作業與轉職作品集。我以開源待辦網站 **Vikunja** 為基礎。使用者可以註冊、登入和管理任務，專題要展示的是如何把這個網站部署到 AWS，以及如何安全地更新它。

預計用 Terraform 建立 AWS 環境，讓瀏覽器透過 ALB 的 HTTPS 入口連到 ECS Fargate 上的網站，會員與任務資料保存在 RDS PostgreSQL。程式更新會先經 GitHub Actions 測試和映像掃描，再部署新版。驗收也會演練告警通知與部署失敗回滾。[查看 AWS 架構總覽](diagrams/01_end_to_end.png)

## 目前進度與驗收證據

**M1、M2 已完成本機驗證，M3 正在準備 AWS 部署。** 目前尚未建立專題 AWS 資源。預計於 **2027 年 1 月 23 日**前完成必做驗收。

| 階段 | 已完成的事項 | 直接查看 |
|---|---|---|
| **M1 本機環境** | 用 Docker Compose 啟動網站與 PostgreSQL，驗證註冊、登入與任務操作。只重建網站容器後，原有任務仍在。 | [M1 驗收圖說（圖 1～3）](docs/M1_M2_TEST_EVIDENCE.md#m1-evidence) |
| **M2 程式修正與測試** | 發現原程式會接受只含空格或 Tab 的任務標題。用測試重現問題並修正，同一個測試從失敗變成通過。 | [M2 驗收圖說（圖 4～5）](docs/M1_M2_TEST_EVIDENCE.md#m2-evidence) |
| **M3 AWS 部署準備** | Terraform 設定已通過本機檢查、免費 DNS 已完成基本測試、首版自訂映像已建置並通過人工掃描門檻。 | [部署前檢查](docs/M3_PREFLIGHT_CHECK.md) · [映像掃描紀錄](docs/M3_IMAGE_SCAN.md) |

接下來會先審查 Terraform 計畫，建立 AWS 環境並驗證 HTTPS 和資料保留。正式 CI/CD、告警與回滾驗收安排在後續階段。[完整進度與 A～J 驗收表](docs/PROJECT_OVERVIEW.md)

## 其他專題文件

| 想了解什麼 | 文件 |
|---|---|
| 向別人完整介紹專題與排程 | [Word 專題計劃書](AWS_任務管理專題計劃書.docx) |
| 詳細規格、技術決策與排程 | [專題計畫](docs/PROJECT_PLAN.md) · [M0 技術決策](docs/M0_TECH_DECISIONS.md) · [排程表](docs/PROJECT_SCHEDULE.md) |
| 本機操作與測試怎麼重做 | [M1 本機環境](docs/M1_LOCAL_SETUP.md) · [M2 測試案例](docs/M2_TEST_CASE.md) |
| 個人展示環境的費用、關站與重開 | [AWS 展示環境方案](docs/AWS_DEMO_RESOURCE_PLAN.md) |
| Terraform 設定與部署順序 | [Foundation](docs/M3_STEP2_FOUNDATION.md) · [Runtime](docs/M3_STEP3_RUNTIME.md) · [部署操作手冊](docs/M3_DEPLOYMENT_RUNBOOK.md) |
| 五張架構與流程圖 | [圖表索引](diagrams/README.md) |
