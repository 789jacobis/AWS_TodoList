# AWS 容器化任務管理系統與 CI/CD 自動化部署平台

> 文件類型：專題規劃與技術需求文件（供 Codex 評估及修訂）  
> 狀態：M0 技術決策已記錄，M1 本機基線建置中；尚未建立 AWS 資源  
> 最後更新：2026-11-27
> 完成目標：2027-01-23；每週可投入 18 小時；詳細日期與工時見 [PROJECT_SCHEDULE.md](PROJECT_SCHEDULE.md)

## 1. 專題背景與目標

本專題以開源任務管理軟體 **Vikunja** 為既有應用程式，模擬 DevOps／雲端工程師接手專案後，將系統容器化、部署至 AWS，並建立可靠的 CI/CD、自動化測試、安全檢查、監控告警與故障復原機制。

**核心不是自行開發任務管理網站，而是展示雲端部署及維運能力。** 在可行範圍內修改少量原始碼，以驗證完整的程式變更到部署流程。

預期展示能力：Docker、Git/GitHub、CI/CD、AWS 容器服務、IaC、監控、測試、安全與問題排查。

## 2. 專題範圍

### 必做

1. **本機環境**：取得合法可使用的 Vikunja 原始碼；使用 Docker Compose 啟動應用程式與資料庫，驗證登入、任務 CRUD 與資料持久化。
2. **容器化與 AWS 部署**：建立／調整 Docker Image，推送至 Amazon ECR；以 Amazon ECS Fargate 執行 Vikunja。目前方案將 ALB 與 Fargate 放在 Public Subnet，Fargate 指派 Public IP，但應用程式入站僅允許來自 ALB Security Group。
3. **資料持久化**：以 Amazon RDS for PostgreSQL 保存會員及任務資料；確認容器重建或更新後，既有會員仍可登入且任務仍存在。
4. **CI/CD**：GitHub 程式碼變更觸發 GitHub Actions，依序執行檢查、測試、安全掃描、Docker 建置、推送 ECR，以及部署至 ECS。任何必須通過的檢查失敗時，應中止後續發布與部署。
5. **自動化測試及商業邏輯阻擋示範**：沿用或擴充 Vikunja 可用的測試工具，至少包含針對一條明確業務規則的測試；故意引入不符合規則的改動，使測試失敗並阻止部署；修復後再次執行且成功部署。具體規則、測試框架和指令需依所選 Vikunja 版本及原始碼確認。
6. **部署安全檢查**：對應用程式及 Docker Image 進行適合的程式碼／依賴／漏洞檢查（可評估 Trivy）；GitHub Actions 對 AWS 採 OIDC 加 IAM Role 短期憑證；機密資訊不得寫入 Git 儲存庫，需使用合適的 AWS 機密管理機制；採最小權限原則。
7. **監控及告警通知**：CloudWatch 收集應用程式日誌與主要監控指標；設計至少一個可重現的異常情境，讓告警能實際通知（例如 CloudWatch Alarm + SNS／Email；部署事件可另評估 EventBridge）。需展示告警的條件、觸發證據與通知結果。
8. **故障復原**：設定 ECS 健康檢查及可用的部署失敗保護／回滾機制，模擬失敗版本並證明服務可恢復；區分應用程式測試失敗（部署前阻擋）與執行環境失敗（部署後復原）。
9. **Terraform（IaC）**：以 Terraform 定義主要 AWS 資源，展示 `terraform fmt`、`validate`、`plan`、`apply` 與安全清理程序；基礎層與按需運行層分開 state，記錄 backend bootstrap、資料庫快照保留與敏感輸出處理。只定義本專題實際使用的資源。

### 選做／暫不納入

- **Kubernetes／Amazon EKS**：目前不必做；AWS 正式部署先以 ECS Fargate 為主。如需學習 K8s，可在本機以 kind／Minikube 額外驗證，不強制導入 EKS。
- **大量網站功能開發**：不重新製作 Vikunja 既有的會員、任務管理及完整 UI。
- **任務檔案上傳**：指在待辦任務中加入圖片或檔案；本專題只驗證會員與任務資料，不實作或驗收檔案上傳與儲存。

## 3. 初步技術架構

- **應用程式**：Vikunja（使用前先確認選用版本的官方建置、測試方式和開源授權）。
- **本機**：Docker、Docker Compose、PostgreSQL。
- **程式碼與流程**：GitHub、GitHub Actions。
- **容器映像**：Docker／Amazon ECR。
- **AWS 執行環境**：VPC 跨至少兩個 Availability Zone；ALB 使用兩個 Public Subnet；ECS Fargate 使用 Public Subnet 並設定 `assignPublicIp=ENABLED`；RDS 使用跨兩個 AZ 的 Private Subnet Group，設定 `publicly_accessible=false`。目前方案不建立 NAT Gateway 或 Interface VPC Endpoint。
- **網路規則**：Internet 僅進入 ALB 的預定入口；Fargate Security Group 的應用程式及健康檢查連接埠僅接受 ALB Security Group；RDS Security Group 的 PostgreSQL 連接埠僅接受 Fargate Security Group。Fargate 透過 Internet Gateway 對外連線以拉取映像、讀取機密及送出日誌；須驗證路由、DNS、出站規則與 Task Execution Role。
- **資料儲存**：Amazon RDS for PostgreSQL，保存會員與任務資料。
- **監控告警**：CloudWatch、SNS；視需求加入 EventBridge。
- **基礎架構即程式碼**：Terraform（必做；具體資源以實作驗證）。
- **安全與機密**：GitHub OIDC、IAM、AWS Secrets Manager 或 SSM Parameter Store（依成本與需求選擇）。

以上為候選設計，不代表所有服務皆已驗證可用或成本可接受。

### 目前網路方案及取捨

**採用方案：Public Fargate + Public IP，RDS 保持私有。** 這是課程展示及按需部署時的成本優先選擇，不代表與私有 Fargate 有相同的網路隔離。Fargate 具公開 IP，若 Security Group、路由或其他控制設定錯誤，可能產生直接暴露；因此 Terraform 與驗收須明確檢查：Task 入站沒有 `0.0.0.0/0`、只有 ALB Security Group 可連應用程式／健康檢查埠、RDS 不公開且只允許 Task Security Group。對外正式展示還須確認 HTTPS 與註冊政策。

**比較方案：Private Fargate + NAT Gateway。** Task 不指派 Public IP，具較清楚的網路隔離；但 NAT Gateway 有持續的小時計費與流量處理費，且仍需 ALB、RDS、Fargate 等資源。目前不採用；若日後需要長期運行或更嚴格隔離，再以實際 Region、AZ 數、流量和運行時數重新估算。

Public IP 也有每個位址的小時計費，部署期間可能短暫有多個 Task；省去 NAT 並非零網路費。ALB、RDS、Fargate、公開 IPv4、ECR、CloudWatch、機密服務與資料傳輸仍須估算。個人展示時採本機開發、按需開站、展示後清理的成本操作；這不屬於模擬正式服務的功能需求。詳細架構、服務協作與開關站流程見 [五張分圖](../diagrams/README.md)。

| 比較面向 | 目前方案：Public Fargate + Public IP | 對照：Private Fargate + NAT Gateway |
|---|---|---|
| 網路路徑 | Task 經 Public Subnet 的 Internet Gateway 存取公開 AWS 服務端點；ALB 轉送至 Task 私有位址 | Task 無 Public IP；出站經 NAT Gateway；入站仍由 ALB 轉送 |
| 入站風險 | Task 有公開 IP，須以 SG 僅允許 ALB SG，並實測不能直接存取；接受設定錯誤時風險較高 | Task 不具直接網際網路入站路徑，隔離較強；仍須正確設定 SG |
| 固定成本 | 每個運行 Task 的 Public IPv4 計費；不付 NAT／Interface Endpoint 固定費 | NAT Gateway 按可用時數計費，另有其 Public IPv4；可能需依 AZ 增加 NAT 數量 |
| 驗收影響 | 不減少 CI/CD、OIDC、掃描、日誌、告警或 ECS 回滾；新增直接存取阻擋證據 | 同樣可完成核心驗收；多驗證 Private Subnet 的出口路由 |

**部署前檢查**：AZ-A 與 AZ-B 各有 Public Subnet 和 Private Subnet。單一 ALB 跨兩個 Public Subnet；目前一個 Fargate Task 放在其中一個 Public Subnet，Single-AZ RDS 放在其中一個 Private Subnet，DB Subnet Group 包含兩個 Private Subnet。這不代表 Task 或資料庫已有跨 AZ 備援。Fargate 服務設定 Public IP，ALB Target Group 使用適合 Fargate 的 IP target；三組 SG 的入站規則明確寫入 Terraform。確認所有 Task 出站所需端點可達、CloudWatch Logs 有日誌、SSM 機密可讀。部署失敗回滾須先有前一個已完成的成功部署。

**專題核心的資料與版本管理**：正式服務更新或替換 ECS Task 時，RDS 保留會員與任務資料；GitHub 原始碼、Commit SHA 與 ECR 映像讓部署版本可追溯。必做驗收是容器更新後舊會員仍可登入、任務仍存在，以及正常 CI/CD／失敗回滾。

**個人展示環境的成本操作（非專題需求）**：現行標準為東京 `ap-northeast-1`，至少三個月內需要時可反覆部署及啟用，每月上線約 20 小時，不要求全天候可用。三個月 AWS 費用粗估 US$15–40（未扣贈送額度），個人預算預留 US$50–60；此非帳單上限。展示後刪除 ALB、Task，並在確認手動快照後刪除 RDS 執行個體，保留可還原的會員／任務資料與程式版本。具體資源清單、關站／重開順序及持續儲存成本見[個人 AWS 展示環境方案](AWS_DEMO_RESOURCE_PLAN.md)。此操作不列入 A–J 驗收，也不把定期刪除資料庫視為公司正式環境的正常運作。

**會員註冊政策**：Vikunja 的註冊與登入功能保留。本機驗證可開放註冊；AWS 展示環境平時關閉自行註冊，既有會員仍可登入。驗收時在 HTTPS 可用的前提下短暫開啟，實測新會員註冊、登入及任務操作，完成後關閉。這不是全天候對陌生人開放註冊的正式營運服務；Vikunja 註冊開關、郵件與密碼重設行為以固定的 v2.8.0 版本核對。

**M0 新決策**：GitHub Repository 採 Public，`main` 設 Active Ruleset，要求 PR 及測試／安全 status checks 通過；公開作品集保留 Vikunja AGPL 授權與上游來源。暫不購買網域，預選免費第三方子網域 + ACM 非匯出公開憑證 + ALB HTTPS Listener；能否建立 ACM 驗證 DNS 記錄須在 M3 實測，未通過前不得公開登入展示。詳細成本、限制與替代處理見 [M0 技術決策](M0_TECH_DECISIONS.md)。

**官方依據**：[Fargate 公開／私有子網網路](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/fargate-task-networking.html)、[ECS 與 ALB SG](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/troubleshoot-service-load-balancers.html)、[RDS DB Subnet Group](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_VPC.WorkingWithRDSInstanceinaVPC.html)、[AWS VPC 定價](https://aws.amazon.com/vpc/pricing/)、[ECS 回滾](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/deployment-circuit-breaker.html)。

## 4. 預定 CI/CD 工作流程

1. 開發者建立分支、修改程式並送出 Pull Request。
2. CI 執行格式／Lint、單元或整合測試及依賴安全檢查；測試環境與依賴應可重現。
3. **PR 合併閘門**：對指定部署分支設定必要檢查與合併限制。關鍵測試或掃描未通過時不得合併；掃描阻擋門檻及例外準則需明確定義，並驗證規則真的生效。
4. 合併後建置帶有 Git commit SHA 標籤的 Docker Image，對這個**實際準備部署的映像**執行安全掃描。未通過門檻時停止推送與部署；通過後推送 ECR，部署時固定映像版本或 digest，不使用浮動的 `latest`。
5. CD 更新 ECS Task Definition／Service，部署已掃描的映像並確認健康狀態。
6. 若新版本在執行環境中未能通過健康檢查，依配置觸發部署失敗保護／回滾，並保留部署紀錄。

**需特別區分**：測試失敗阻止部署，與部署後健康檢查失敗觸發回滾，是兩種不同驗收情境。

**Terraform／Actions 管理邊界**：Terraform 管理 ECS Service 的基礎設定，Actions 負責註冊新 Task Definition 並切換 Service 的應用版本。Terraform 在 `aws_ecs_service` 僅對 `task_definition` 使用 `lifecycle.ignore_changes`，避免後續 apply 回退到舊版；其他基礎設定仍由 Terraform 管理。M4 須實測 v1 → Actions v2 → Terraform plan/apply 後仍為 v2；按需重建時要指定已通過掃描的映像版本。見 [M0 技術決策](M0_TECH_DECISIONS.md)。

**Terraform 與監控關係**：Terraform 透過 AWS Provider 建立與修改 AWS 資源，另向 S3 Backend 讀寫 state；S3 state 本身不負責建立資源。CloudWatch 可直接使用選定的 ALB／ECS 指標設定 Alarm；若以 Vikunja 錯誤日誌作告警來源，需先建立 CloudWatch Logs Metric Filter 轉換成指標。實作只需先選一個可重複觸發、可留下 SNS 通知證據的異常。

**快照還原與清理順序**：從 RDS 快照還原通常會建立新的 DB Instance。重開站時須取得新 Endpoint、更新 Vikunja 連線設定，並核對 Terraform state 與實際資源一致；基礎層及運行層生命週期分開。第一次刪除原 RDS 前，先在隔離的還原測試中驗證舊會員與任務可讀、Endpoint 更新有效、state 處理可重現；否則保留原資料庫，不執行刪除。

快照、還原、關站和重開站均採**人工程序**並留下紀錄；目前不開發完整自動化關站或還原機制。此個人成本操作不取代容器更新後 RDS 持久化的核心驗收。

技術參考：[GitHub Ruleset 必過檢查](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets)、[CloudWatch Logs Metric Filter](https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/MonitoringLogData.html)、[Terraform S3 Backend](https://developer.hashicorp.com/terraform/language/backend/s3)、[RDS 快照還原](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_RestoreFromSnapshot.html)。

## 5. 預定展示與驗收標準

| 編號 | 展示項目 | 可驗證成果 |
|---|---|---|
| A | 本機部署 | Compose 啟動成功；可登入、建立及查詢任務 |
| B | AWS 部署 | ALB 經 Public Subnet 轉送至具 Public IP 的 Fargate；使用者可透過 ALB 存取，Task 公開 IP 不能直接進入應用程式埠；RDS 不公開 |
| C | 資料持久化 | 替換應用程式容器後，既有會員仍可登入且任務仍存在 |
| D | 正常 CI/CD | 修改少量程式碼、Push／Merge 後，自動測試、建置、推送並部署成功 |
| E | **商業邏輯測試失敗** | 故意引入違反既定規則的程式改動，測試失敗，Pipeline 不部署 |
| F | **修復後成功部署** | 修復同一錯誤，再次測試通過並成功部署 |
| G | **安全檢查** | 展示掃描報告與設定好的阻擋門檻；可證明不合格版本無法部署 |
| H | **CloudWatch 告警** | 模擬可重現的異常，告警進入 ALARM 並發送通知 |
| I | **部署故障復原** | 模擬新版本健康檢查失敗，展示回滾或復原結果 |
| J | Terraform | 主要資源可由程式碼規劃、建立與管理；分層 state、快照保留及清理流程有可驗證證據 |

## 6. 建議實作順序

1. 調查 Vikunja 原始碼、測試、授權、目前可用的 Docker 部署方式，選定版本並固定版本號。
2. 本機 Docker Compose + PostgreSQL 成功運行，確認會員與任務資料能在容器重建後保留。
3. 先設計 Terraform backend、state 分層、RDS 快照還原與 Endpoint 更新的程序；再建立最小 AWS 部署，驗證 Public Subnet 的 Fargate 能拉取映像、讀取機密、送日誌、接受 ALB 健康檢查，並透過私有位址連接 RDS；測試直接連 Task Public IP 的應用程式埠遭拒。第一次刪除 RDS 前完成還原演練。
4. 建立 GitHub Actions CI，完成 PR 必要檢查、合併限制、商業邏輯失敗示範。
5. 合併後建置並掃描實際部署映像；通過門檻才推 ECR，再串接 ECS 自動部署。
6. 加入 CloudWatch 異常告警與通知，驗證故障復原流程。
7. 整理 Terraform 的 `fmt`、`validate`、`plan`、`apply`、安全清理與資料保留程序，補齊可供他人重現的操作紀錄。

## 7. 主要風險與限制

- **學習與工作量**：避免同時投入大量 Vikunja 功能開發與 EKS；先完成可驗證的 CI/CD 與監控。
- **程式測試可行性**：需先檢查 Vikunja 的建置工具、現有測試、測試資料庫與 CI 執行時間，才能決定修改哪條業務規則作為示範。
- **ECS 的持久化**：應用程式與資料庫資料需分離，會員與任務資料存於 RDS。
- **雲端費用**：目前方案省去 NAT Gateway／Interface VPC Endpoint，但 Fargate、RDS、ALB、公開 IPv4、CloudWatch 等仍可能產生費用；先估算與設定預算告警，按需部署並在測試結束後清理非必要資源。
- **公開 Task 風險**：Fargate 具 Public IP，雖以 Security Group 限制應用程式入站，仍須防止規則漂移；以 Terraform 設定和實測結果證明不能繞過 ALB 直接存取 Task。此為課程成本取捨，未宣稱符合私有子網的隔離水準。
- **系統安全**：不在公開 GitHub、Workflow、Terraform state 或日誌中洩漏密碼和存取憑證；正式對外服務須配置 HTTPS 與合理網路限制。
- **授權合規**：使用或修改 Vikunja 原始碼時，檢查所選版本的授權義務及相依套件授權。
- **版本相容**：Vikunja、Terraform Provider、ECS 部署方式及測試指令可能隨版本改變，實作前需以官方文件與實際程式碼確認。

## 8. 預期交付物

- GitHub 原始碼儲存庫（保留上游來源及修改紀錄）
- 本機 Docker Compose 設定與 Dockerfile／映像建置說明
- GitHub Actions CI/CD Workflow
- AWS ECS、ECR、資料庫、監控及相關安全設定
- Terraform 設定檔（依最終確定的 IaC 範圍）
- 自動化測試／安全掃描結果及失敗阻擋示範
- CloudWatch 告警及故障復原實測證據
- README：部署、操作、成本注意事項、復原與清理步驟
- 簡要架構說明與成果展示紀錄

## 9. 執行與變更管理

本文件定義專題的技術範圍與驗收目標；[PROJECT_OVERVIEW.md](PROJECT_OVERVIEW.md)追蹤實際進度，[PROJECT_SCHEDULE.md](PROJECT_SCHEDULE.md)追蹤至 2027-01-23 的排程，[AWS_DEMO_RESOURCE_PLAN.md](AWS_DEMO_RESOURCE_PLAN.md)記錄個人展示環境的開關站與資料保留。實作後以操作紀錄、測試結果與 AWS 實際設定修正文件，未驗證的設計不得寫成已完成。

已固定 Vikunja v2.8.0；待確認課程交付細則、免費 DNS 的 ACM 驗證結果、AWS 贈送額度與掃描門檻。這些不阻止 M1 本機工作。若變更重要技術選型，先在總覽的決策紀錄寫下理由、成本與對驗收的影響，再同步更新受影響文件。目前沒有建立 AWS 資源。
