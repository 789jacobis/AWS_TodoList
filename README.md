# AWS 容器化任務管理系統專題

這是雲端工程師課程作業與轉職作品集。網站以開源的 **Vikunja** 為基礎，提供註冊、登入與待辦管理。專題從單台 EC2 開始，展示如何部署、更新、監控網站，以及如何備份並復原資料。

**第一階段必做，目標在 2027 年 1 月 23 日前完成九項驗收。** 同一台 EC2 用 Docker Compose 分別執行 Caddy、Vikunja 與 PostgreSQL。Caddy 處理 HTTPS，PostgreSQL 的 Docker volume 和 Caddy 憑證資料放在可保留的加密 EBS。GitHub Actions 負責測試、Trivy 掃描與部署。[第一階段 EC2 架構總覽](diagrams/classic_ec2.png)

**第二階段為進階選做。** 第一階段驗收後，再視時間與成本，將應用移到 ECS Fargate、資料庫移到 RDS，並用 ALB 提供 HTTPS。既有設計與 Terraform 已保留，等日後決定是否遷移。[第二階段設計索引](diagrams/README.md)

## 目前進度與驗收證據

| 階段 | 目前狀態 | 直接查看 |
|---|---|---|
| **M1 本機環境** | 已完成。本機 Compose 可啟動網站與資料庫，重建網站容器後原有任務仍在。 | [M1 驗收圖說（圖 1～3）](docs/M1_M2_TEST_EVIDENCE.md#m1-evidence) |
| **M2 程式修正與測試** | 已完成。修正原程式接受純空白任務標題的問題，同一測試在修正前失敗、修正後通過。 | [M2 驗收圖說（圖 4～5）](docs/M1_M2_TEST_EVIDENCE.md#m2-evidence) |
| **M3 最小 AWS 展示環境** | M3.1～M3.3 已完成本機測試、Terraform 宣告和 AWS 前置預覽。 | [M3 六個步驟](docs/PROJECT_SCHEDULE.md#m3-六個步驟) · [本機驗收](docs/M3_EC2_LOCAL_EVIDENCE.md) · [Terraform 與 Plan 摘要](docs/M3_EC2_TERRAFORM.md#m33-aws-唯讀核對與-plan-預覽) |
| **M4～M6 發布、維運及交付** | 待完成 CI/CD、監控告警、資料還原、回滾與驗收證據。 | [九項驗收標準](docs/CLASSIC_ACCEPTANCE.md) · [排程與工時](docs/PROJECT_SCHEDULE.md) |

目前停在 M3.4 的 Bootstrap Plan 審查與部署授權。第一階段依 M0～M6 交付。[里程碑與排程](docs/PROJECT_SCHEDULE.md)

## 專題文件

| 想了解什麼 | 文件 |
|---|---|
| 對外介紹、技術分工與排程 | [Word 專題計劃書](AWS_任務管理專題計劃書.docx) |
| 兩階段技術設計與 Terraform state 歸屬 | [專題計畫](docs/PROJECT_PLAN.md) |
| 展示費用、關站與重建方式 | [成本及資源保留規劃](docs/AWS_DEMO_RESOURCE_PLAN.md) |
| 本機操作與測試怎麼重做 | [M1 本機環境](docs/M1_LOCAL_SETUP.md) · [M2 測試案例](docs/M2_TEST_CASE.md) |
| 第一階段架構與第二階段參考圖 | [架構圖索引](diagrams/README.md) |
