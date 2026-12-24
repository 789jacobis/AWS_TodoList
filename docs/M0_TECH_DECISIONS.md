# M0 技術決策（2026-11-27）

> **版本說明。** 歷史決策紀錄。2026-12-24 起以 EC2 優先的新計畫為準。本文保留原進階方案的背景及已完成的前置核對。 [EC2 優先專題計畫](PROJECT_PLAN.md)

本文件記錄實作基準及尚待實測的條件。M0 決策不代表 AWS 資源已建立；目前只進行本機工作。

## 1. 公開程式庫與合併限制

- GitHub Repository 採 **Public**。GitHub Free 對公開 Repository 可使用 Ruleset；Repository 建立後，對部署分支 `main` 啟用 **Active** branch Ruleset，要求 Pull Request、必要 status checks 通過、禁止 force push，且不設定日常 bypass actor。
- PR 階段執行後端／前端適用的測試及安全檢查，並將固定的 job 名稱設為必過 checks。工作流程還須在合併後對**真正準備部署的映像**掃描；掃描不合門檻不得推送或更新 ECS。只有 PR 檢查和正式映像掃描都通過才算部署品質閘門完整。
- 在 M4 實測：故意讓測試失敗，PR 不能合併；故意讓正式映像掃描不合門檻，ECS 版本不變。建立 Repository 前無法宣稱 Ruleset 已生效。
- Vikunja `v2.8.0` 主要以 AGPL-3.0-or-later 授權。公開修改版時保留上游授權與來源；若對外提供修改後服務，確認對使用者提供對應原始碼的方式。詳細例外見 `app/README.md`。

## 2. 無購買網域的 HTTPS

**預選方案**：申請免費第三方子網域（先測試 dynv6），使用其 DNS 設定把子網域 CNAME 指向 ALB DNS 名稱，並新增 AWS ACM 所要求的 DNS 驗證 CNAME。ACM 申請**不可匯出**的公開憑證，掛到東京區 ALB 的 443 HTTPS Listener；80 僅做轉址到 443。ALB 到 Fargate 仍在 VPC 內使用 HTTP，並由 Security Group 限制只有 ALB 可連 Task 應用埠。公開展示與開放註冊前，必須實測瀏覽器沒有憑證警告、登入傳輸使用 HTTPS。

**成本**：免費子網域若可用，無網域購買費；ACM 非匯出公開憑證供 ALB 使用不另收憑證費。原本規劃的 ALB、流量和 Public IPv4 費用仍存在。此方案不增加 CloudFront、Route 53 Hosted Zone 或 NAT Gateway。

**限制與 M3 驗證點**：免費 DNS 服務沒有可用性承諾，可能限制帳號或記錄；是否能為實際取得的子網域建立 ACM 驗證記錄，尚未在使用者帳號實測。ALB 每次重建的 DNS 名稱可能改變，須手動更新 CNAME 並等待傳播；重開站無法保證立刻可用。先驗證 DNS 權限和 ACM 簽發，再實作 Listener。若免費 DNS 不能通過驗證，先停止公開登入展示，另評估其他可控制 DNS 的免費子網域；不以 HTTP 作為正式部署。CloudFront 預設 `cloudfront.net` HTTPS 雖不需網域，但若它到 ALB 使用 HTTP，登入資料在該段不具端到端加密，故本專題不採為首選。

## 3. Terraform 與 GitHub Actions 分工

- Terraform 管理 VPC、Subnet、Route、SG、ALB、Target Group、ECR、ECS Cluster／Service 的基礎設定、IAM／OIDC、RDS、SSM、CloudWatch／SNS 和 S3 state backend 所需的資源。保留層與按需運行層分開 state；state bucket 的 bootstrap 要有獨立記錄。
- Backend bootstrap 使用獨立的本機 Terraform state 建立 S3 bucket，開啟版本控制、伺服器端加密與封鎖公開存取，之後將此 bootstrap state 安全備份；保留層與運行層分別以不同 S3 key 儲存 state，啟用 S3 `use_lockfile = true`，不額外建立 DynamoDB 鎖定表。M3 以固定 Terraform 版本實測 init、plan、state lock 與清理順序；backend bucket 不納入運行層 destroy。
- GitHub Actions 在檢查通過後，以 Commit SHA 標記、掃描並推送映像，註冊新的 ECS Task Definition revision，更新 ECS Service 指向該 revision。**應用版本由 Actions 擁有**。
- Terraform 建立 ECS Service 時提供初始 Task Definition；在 `aws_ecs_service` 上只對 `task_definition` 設 `lifecycle.ignore_changes`，避免後續 `terraform apply` 將 Actions 部署的 v2 指回 v1。其餘基礎架構欄位繼續由 Terraform 管理。若 Terraform 改動 service 的其他欄位，仍需審查 plan。
- 運行層刪除後重建時，不依賴舊的 bootstrap 映像：操作者須指定已通過掃描的 Commit SHA／ECR image digest 作為初始版本，再部署或核對 ECS Task Definition。此步驟需有操作文件。
- M4 實驗順序：Terraform 建立 v1 → Actions 部署 v2 → `terraform plan`／`apply` → 確認 ECS 仍為 v2，且其他預期 Terraform 變更仍能套用。未做此實驗前不標記完成。

## 4. RDS 手動快照與還原

- 保留**手動**快照、隔離還原與資料驗證；暫不開發全自動關站／還原程式。正常容器更新後 RDS 資料持久化仍是核心驗收 C。
- 首次刪除原 RDS 前，先從手動快照建立隔離的**新** DB Instance，連上還原 DB，驗證舊會員及任務資料、更新應用資料庫 Endpoint，再核對 Terraform state 與實際資源的管理方式。失敗時保留原 RDS，記錄持續費用，不刪除。
- M3 優先讓 Terraform 運行層以選定的手動 snapshot identifier 建立還原後的 DB，避免在 Terraform 外建立正式 DB 後再補 import。隔離驗證使用獨立測試 state／資源名稱；刪除測試 DB 後，原正式 DB 的 state 必須仍一致。正式關站只在手動快照可用且隔離驗證通過後，依 Terraform 管理範圍清理原 DB。
- 還原測試可能短時間同時有兩個 DB Instance，須記錄開始與結束時間。之後關站時，停止寫入、建立最新手動快照並等到 Available，再依已驗證步驟清理運行資源；保留快照、映像、原始碼與 state。
- 圖 05 描述人工操作順序，不代表全自動化功能。M3 會完成首次隔離還原驗證；M5 只重複已驗證的人工程序並補證據，不另排完整自動化開發。

## 5. M1 起點與剩餘關卡

Vikunja 固定 `v2.8.0`（Commit `6e788bf87cebe50e2b8d034b213fcf94ae5449ee`），本機以 Compose + PostgreSQL 建立基線。M0 的架構決策不阻止 M1 本機工作。2026-11-27 已透過 AWS 唯讀 API 核對贈送額度、Free 方案與額度的不同到期日，以及專案主要服務的額度適用範圍；並依東京區域價目估算首次雙 RDS 還原演練的額外費用。帳戶財務數字不記入預計公開的程式庫，執行前仍須以 AWS Billing 即時資料複查。尚待確認課程老師的正式交付細則；免費 DNS 實際帳號及 ACM 驗證列為 M3 實測門檻。這些事項不阻止本機建置；目前仍不建立 AWS 資源。

## 來源

- [GitHub 公開 Repository 的 Ruleset 使用條件](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets)
- [AWS ACM DNS 驗證](https://docs.aws.amazon.com/acm/latest/userguide/dns-validation.html)
- [AWS ACM 非匯出公開憑證價格](https://aws.amazon.com/certificate-manager/pricing/)
- [AWS ALB HTTPS Listener](https://docs.aws.amazon.com/elasticloadbalancing/latest/application/create-https-listener.html)
- [dynv6 服務條款](https://dynv6.com/terms)、[DNS 記錄支援紀錄](https://dynv6.com/docs/changelog)
- [Terraform `ignore_changes`](https://developer.hashicorp.com/terraform/language/meta-arguments/lifecycle)
- [AWS RDS 從快照還原](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_RestoreFromSnapshot.html)
- [Vikunja v2.8.0 發行版](https://github.com/go-vikunja/vikunja/releases/tag/v2.8.0)
