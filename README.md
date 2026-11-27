# AWS 容器化任務管理系統專題

本專題是雲端工程師課程作業及轉職作品集。以開源任務管理系統 Vikunja 展示 Docker、AWS ECS Fargate、RDS、Terraform、GitHub Actions CI/CD、OIDC、安全掃描、監控告警及部署回滾。**M1 本機基線已啟動並通過 API 驗證；尚未建立 AWS 資源。**

M0 已固定 Vikunja v2.8.0、Public GitHub Repository 與必過 Ruleset、無購買網域的 HTTPS 預選方案、Terraform／Actions 的版本管理分工，以及 RDS 手動快照還原門檻。詳見 [M0 技術決策](M0_TECH_DECISIONS.md)。M1 本機 Compose 已通過會員、任務與容器重建測試，操作方式見 [M1 本機說明](M1_LOCAL_SETUP.md)。

| 想了解什麼 | 從這裡開始 |
|---|---|
| 向別人完整介紹專題與排程 | [Word 專題計劃書 M0 更新版](AWS_任務管理專題計劃書_M0更新版.docx) |
| 目前決策、A–J 驗收與進度 | [專題總覽](PROJECT_OVERVIEW.md) |
| 詳細技術要求 | [專題計畫](PROJECT_PLAN.md) |
| 2027-01-23 前的日期與工時 | [排程表](PROJECT_SCHEDULE.md) |
| 個人展示環境的費用、關站與重開 | [AWS 展示環境方案](AWS_DEMO_RESOURCE_PLAN.md) |
| 五張架構與流程圖 | [圖表索引](diagrams/README.md) |
| 前一版文件與圖 | [備份](archive/2026-11-27_before_on_demand_plan/README.md) |

個人展示方案預計在東京區域按需開站，每月約 20 小時，至少維持三個月內可重新部署；這是費用控制策略，不是專題正式服務的功能需求。Vikunja 的註冊功能保留，AWS 展示環境平時關閉自行註冊，驗收時短暫開啟。預計每週投入 18 小時，於 **2027-01-23** 前完成必做驗收。
