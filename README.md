# AWS 容器化任務管理系統專題

本專題是雲端工程師課程作業及轉職作品集。以開源任務管理系統 Vikunja 展示 Docker、AWS ECS Fargate、RDS、Terraform、GitHub Actions CI/CD、OIDC、安全掃描、監控告警及部署回滾。**M1、M2 本機驗證完成；M3 Terraform Foundation／Runtime 宣告、Dynu DNS 基本測試及首版自訂映像的本機建置／人工掃描已完成；尚未建立 AWS 資源。**

M0 已固定 Vikunja v2.8.0、Public GitHub Repository 與必過 Ruleset、無購買網域的 HTTPS 預選方案、Terraform／Actions 的版本管理分工，以及 RDS 手動快照還原門檻。詳見 [M0 技術決策](docs/M0_TECH_DECISIONS.md)。M1 本機 Compose 已通過會員、任務與容器重建測試，操作方式見 [M1 本機說明](docs/M1_LOCAL_SETUP.md)。公開儲存庫已建立；Ruleset、正式 CI/CD 與 AWS 部署仍待後續里程碑完成。

現行規劃文件集中在 `docs/`；下表列出各文件的用途。

| 想了解什麼 | 從這裡開始 |
|---|---|
| 向別人完整介紹專題與排程 | [Word 專題計劃書](AWS_任務管理專題計劃書.docx) |
| 目前決策、A–J 驗收與進度 | [專題總覽](docs/PROJECT_OVERVIEW.md) |
| 詳細技術要求 | [專題計畫](docs/PROJECT_PLAN.md) |
| 2027-01-23 前的日期與工時 | [排程表](docs/PROJECT_SCHEDULE.md) |
| 個人展示環境的費用、關站與重開 | [AWS 展示環境方案](docs/AWS_DEMO_RESOURCE_PLAN.md) |
| M3 Terraform 資源宣告與前置條件 | [Foundation](docs/M3_STEP2_FOUNDATION.md)、[Runtime](docs/M3_STEP3_RUNTIME.md) |
| M3 預定部署順序、驗證與清理門檻 | [部署操作手冊](docs/M3_DEPLOYMENT_RUNBOOK.md) |
| M3 首版自訂映像與人工安全掃描 | [映像掃描紀錄](docs/M3_IMAGE_SCAN.md) |
| 五張架構與流程圖 | [圖表索引](diagrams/README.md) |

個人展示方案預計在東京區域按需開站，每月約 20 小時，至少維持三個月內可重新部署；這是費用控制策略，不是專題正式服務的功能需求。Vikunja 的註冊功能保留，AWS 展示環境平時關閉自行註冊，驗收時短暫開啟。預計每週投入 18 小時，於 **2027-01-23** 前完成必做驗收。
