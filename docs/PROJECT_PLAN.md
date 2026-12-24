# AWS 容器化任務管理系統專題計畫

**交付目標為 2027 年 1 月 23 日前完成第一階段九項維運驗收。** 每週可投入 18 小時。以開源 Vikunja 示範網站部署、程式發布、資料保留、監控與故障復原。M1、M2 已完成本機驗證，保留原成果和證據。第二階段由第一階段完成後的時間和預算決定。

## 1. 交付範圍

| 階段 | 架構與交付 |
|---|---|
| 第一階段必做 | 東京區單台 EC2，Docker Compose 執行 Caddy、Vikunja、PostgreSQL。以加密 EBS 保存資料，完成 IaC、HTTPS、IAM、測試與 Trivy、CI/CD、CloudWatch／SNS、預算、備份與復原。按 [A1～A9](CLASSIC_ACCEPTANCE.md) 交付。|
| 第二階段選做 | 在保留 EC2 回退路徑的前提下，把 PostgreSQL 遷移到私有 RDS、Vikunja 遷至 ECS Fargate，以 ALB／ACM 提供 HTTPS，並比較成本、維運負擔及擴展能力。既有 ALB、ECS、RDS Terraform 與圖保留作為基線。|

網站維持註冊、登入與任務管理。AWS 展示平時關閉自行註冊，需驗收時先確認 HTTPS 再短暫開啟，完成後關閉。任務附件維持停用。第一階段以單台主機演練故障與復原，同一台主機故障會讓網站與資料庫一起離線。

## 2. 第一階段架構

瀏覽器透過 Dynu 展示網域抵達 EC2 上的 Caddy，經 HTTPS 反向代理至 Vikunja。Vikunja 透過 Compose 內部網路讀寫 PostgreSQL 17。起步規格為東京區 Linux x86 `t3.small`，系統碟 16 GiB，獨立資料碟 20 GiB。資源不足時先查 CloudWatch，再評估 `t3.medium`。[經典架構圖](../diagrams/classic_ec2.png)

- **網路與 HTTPS。** 單台 EC2 使用公有子網及公有 IPv4，Security Group 公開入站僅 80／443，80 供 ACME 驗證及轉址。Compose 僅發布 Caddy 的埠，3456 及 5432 保留在內部網路。管理走 SSM Session Manager，主機使用 IMDSv2。第一次開站須驗證 Dynu A 記錄、有效憑證及 HTTPS；停機後若 IPv4 改變，開站流程先更新 DNS，再驗證 HTTPS。[AWS EC2 停止與啟動](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/Stop_Start.html) · [Caddy 自動 HTTPS](https://caddyserver.com/docs/automatic-https)
- **啟動順序。** EBS 掛載驗證、機密讀取、Compose 啟動依序執行。沿用 PostgreSQL probe 與 `service_healthy` 等待條件，用 HTTP 健康檢查與登入查任務驗證應用與資料庫真正可用。主機啟動管理與 Docker 自動啟動設定須一致，不能繞過掛載檢查。[Docker Compose 啟動順序](https://docs.docker.com/compose/how-tos/startup-order/)
- **機密與 IAM。** 資料庫密碼、Vikunja 簽章金鑰由獲授權人員建立於 SSM SecureString。EC2 Role 按用途拉 ECR 映像、讀指定的機密、寫備份與日誌。備份演練的讀取另交給受權限限制的操作者。部署與啟動從 SSM 取得機密，依最小必要權限注入服務。機密值留在 AWS 與受限主機設定，Terraform 只記錄 ARN 或名稱。測試用帳號的憑證透過受限設定注入檢查，輸出只記錄結果。
- **監控與費用。** CloudWatch 收集應用、備份日誌與磁碟用量。用一條能重現的網站健康告警驗證 SNS 送達，記錄計畫停機和異常的區別。AWS Budgets 設費用門檻，關站後另外核對 EC2 和殘留資源。[CloudWatch Agent](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/metrics-collected-by-CloudWatch-agent.html) · [AWS Budgets](https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-managing-costs.html)

## 3. Terraform 資源與 State 歸屬

以下是第一階段的完整歸屬。最小網路、EBS 和 EC2 已在本機宣告，其餘資源按里程碑補齊。每個 AWS 資源只有一個 root 管理。使用各自的 S3 key、`use_lockfile = true`、版本控制、加密及最小權限。部署 Role 不具 state 存取權。跨 root 以非機密的明確輸入或 AWS data source 取得必要 ID。[M3 已實作的資源與檔案](M3_EC2_TERRAFORM.md)

| Terraform root | State | 專屬管理的資源 |
|---|---|---|
| `infra/bootstrap`（既有） | 本機，另做受保護備份 | 建立共用的 S3 state bucket。 |
| `infra/shared` | `aws-todolist/shared.tfstate` | VPC、公有子網、IGW、路由已宣告。共用 ECR、專題 AWS Budget 待補。部署權限後續引用帳戶既有的 GitHub OIDC Provider。 |
| `infra/classic-data` | `aws-todolist/classic/data.tfstate` | 獨立加密 EBS 已宣告。私有備份 S3 bucket 待補。保護資料碟與 bucket，保留可還原的備份。 |
| `infra/classic-runtime` | `aws-todolist/classic/runtime.tfstate` | EC2、EBS 掛接關係、Security Group 與 SSM 管理角色已宣告。部署 IAM Role、SSM 部署文件、CloudWatch／SNS 待補。移除運行層只解除掛接並清理運行資源。 |
| 既有 `infra/foundation`、`infra/runtime`（第二階段基線） | 現有 `aws-todolist/foundation.tfstate`、`aws-todolist/runtime.tfstate` 保留於基線程式碼 | 現有 Foundation 同時宣告 VPC 與 ECR。進入第二階段前，先規劃進階專用 root/state 改為引用 shared 資源。階段二所需額外 VPC 子網及路由由 shared 增建；進階 root 只管理進階專用 Security Group、DB Subnet Group、IAM、ECS、ALB、RDS 等。 |

第一階段部署使用 Bootstrap 與三個新 root。既有 Foundation、Runtime 屬第二階段基線，維持未部署。每次變更前檢查部署帳戶、Region、root、backend key 和 plan 的資源清單。若現場已存在資源或 state，先查明唯一擁有者，依審查過的移交流程處理後才執行新的 plan。[既有分層基線](M3_STEP1_TERRAFORM_LAYOUT.md) · [Terraform S3 Backend](https://developer.hashicorp.com/terraform/language/backend/s3)

## 4. 資料、憑證及主機重建

1. **持久化位置。** 加密資料 EBS 以 UUID 等穩定識別掛到固定目錄。PostgreSQL 的 Docker named volume 綁到資料碟專屬目錄，Caddy 的 `/data`、`/config` 使用分開的持久化目錄，憑證、ACME 帳戶金鑰與私鑰限必要身分讀取。Caddyfile、部署設定和映像 digest 可由版本與受限設定重建。啟動前確認實際掛載與預期卷相符，缺卷或錯卷時終止啟動，以免在系統碟建立空資料庫。
2. **一致性的邏輯備份。** 上線期間每日用 PostgreSQL 17 相容的 `pg_dump` 對 Vikunja 資料庫做一致性備份，另外記錄資料庫版本、映像 digest、資料庫角色與權限重建方式。先完成備份檔、檢查退出碼、驗證 archive 可讀及記錄校驗和，再上傳私有加密且啟用版本控制的備份 S3，核對物件版本。保留策略要覆蓋驗收與回滾窗口。更新或切換前先停用應用寫入再取最終備份，才能把復原點固定在切換前。
3. **一致性的 EBS 快照。** 首次重建演練及資料碟變更前，停止寫入並乾淨關閉 PostgreSQL、Caddy，安全卸載或停機後建立快照，確認快照可用。快照包含 PostgreSQL 和 TLS 私密資料，採加密與最小權限。邏輯備份用來還原資料庫，EBS 快照用來整卷復原，兩者分開驗收用途。
4. **替換 EC2。** 保留資料 EBS、備份與 SSM 機密，用同一 AZ 的新主機接回原碟前，先停止舊主機的寫入並卸載。新主機驗證原 UUID、資料目錄及 Caddy 狀態，再啟動指定映像、更新 DNS，核對原帳號、任務及憑證指紋。跨 AZ／磁碟不可用時，從快照在目標 AZ 建新卷，或用 S3 備份還原至隔離的 PostgreSQL。驗證完資料、權限與服務再開放使用。

上述設計以 A3 驗證原卷重用，A7 驗證邏輯還原。備份目標為上線期間最多回到 24 小時內的備份，盡量於 60 分鐘內恢復展示服務，以演練結果為準。[PostgreSQL 17 備份說明](https://www.postgresql.org/docs/17/app-pgdump.html) · [AWS EBS 快照](https://docs.aws.amazon.com/ebs/latest/userguide/ebs-creating-snapshot.html) · [Caddy 資料目錄](https://caddyserver.com/docs/conventions#data-directory)

## 5. 發布與復原

PR 執行 M2 業務測試並由 Ruleset 強制通過。合併後建置 x86 映像，沿用 Trivy 政策，掃描實際映像後才推 ECR。GitHub Actions 使用 OIDC 短期憑證，只能執行特定 SSM 部署文件及指定 EC2，文件僅接受共用 ECR 中的發布 digest。EC2 用自己的 Role 拉取映像及讀取機密。

發布先記錄上一個可用 digest，確認更新前備份，並避免同時部署兩個版本。部署後驗證 HTTPS、健康檢查及既有帳號查原任務。如果應用啟動或功能檢查失敗，且舊映像相容於當前資料庫結構，才切回舊 digest。若新版已進行不相容 migration，保持停寫並先在隔離環境驗證更新前備份，再決定還原與資料處理方式。[M2 測試圖說](M1_M2_TEST_EVIDENCE.md#m2-evidence) · [Trivy 掃描紀錄](M3_IMAGE_SCAN.md)

## 6. 第二階段選做遷移

1. 第一階段 A1～A9 通過後，才依預算和時間安排。以同一版 Vikunja digest、相容的 PostgreSQL 17 及測試備份，在私有 RDS 演練匯入。檢查角色、資料物件所有權、延伸套件及 RDS CA 與 `verify-full` 連線。先確認 Terraform 專屬資源與 shared 引用。
2. 正式切換時先暫停寫入，再備份與還原至 RDS。以 ECS Fargate 和 ALB 的測試網址查帳號與原任務，確認可讀寫後再調整 DNS。分開安排應用版本升級。
3. RDS 開始接受正式寫入前，可以切回 EC2。開始寫入後，回退先對帳、保留新寫入並確認資料同步方式。保留舊 EC2 與備份至切換觀察期完成。
4. 比較實際帳單、部署與還原時間、維護工作及擴展限制。既有設計採單一 Fargate Task 與 Single-AZ RDS，以實際配置評估可用性。[AWS PostgreSQL 匯入建議](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/PostgreSQL.Procedural.Importing.html) · [RDS PostgreSQL TLS](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/PostgreSQL.Concepts.General.SSL.html)

## 7. 工作里程碑與目前位置

第一階段沿用 M0～M6，M6 是 2027 年 1 月 23 日前的驗收與交付。現行排程沒有 M7，第二階段遷移由第一階段驗收後另行決定。[M0～M6 任務與完成條件](PROJECT_SCHEDULE.md#工作里程碑與架構階段)

M3.1 本機驗證、M3.2 Terraform 宣告、M3.3 AWS 核對與初步 Plan 預覽已完成。下一步是 M3.4，先審查 Bootstrap 新增 5 項的預覽並確認部署授權，再按依賴順序取得 Shared、Data、Runtime 的正式 Plan。之後是 M3.5 設定主機並首次上線，最後以 M3.6 驗證 HTTPS、SSM、EBS 及重啟後的原任務。首次人工發布用於 M3 上線，GitHub Actions 自動發布屬於 M4。[M3 六個步驟](PROJECT_SCHEDULE.md#m3-六個步驟)
