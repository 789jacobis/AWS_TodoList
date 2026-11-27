# 個人 AWS 展示環境：資源保留與關閉方案

> 狀態：個人展示環境的現行規劃標準；尚未建立 AWS 資源。這是個人展示的費用控制方案，**不是專題 A–J 的功能驗收，也不是模擬公司正式環境須定期刪除資料庫的設計**。以下以東京 `ap-northeast-1`、單一 ECS Task、Single-AZ RDS、無 NAT Gateway／Interface Endpoint 的目前方案為範圍。

## 現行使用與預算假設

本專題至少維持三個月內**需要時可部署及啟用**，不要求全天候可用。預計每月累計上線約 20 小時，三個月約 60 小時；上線時數須包含建立、還原、測試、展示到刪除完成的時間。以少量流量及資料為前提，三個月 AWS 費用粗估 **US$15–40**（尚未扣除贈送額度），個人預算預留 **US$50–60**；這不是帳單上限。現有約 US$150 贈送額度是否能抵扣，須以 AWS Billing 顯示的到期日與適用服務為準。若 ALB 或 RDS 忘記刪除、快照持續累積，費用可能明顯超過估算。

這段預算假設只描述個人展示環境的運行方式；專題本身仍須驗證正常部署、資料持久化、CI/CD、告警及回滾。第一次隔離還原演練可能短暫同時運行兩個 RDS 執行個體；原粗估尚未依實際規格重新計價，M0 確認演練時數後須校正。

**註冊政策**：Vikunja 註冊功能保留，但 AWS 展示環境平時設定為不接受自行註冊；既有帳號仍可登入。驗收時先確認 HTTPS，短暫開放新會員註冊並留下測試證據，完成後關閉。開放期間任何能存取網站的人都有機會註冊，因此只在受控展示時段操作；每次關站前檢查是否有不需要保留的測試帳號。

**公開網址與 HTTPS**：目前不購買網域。M3 優先實測免費第三方子網域的 DNS 控制權、ACM 非匯出公開憑證和 ALB 443 Listener；未確認憑證與瀏覽器 HTTPS 正常前，不公開登入或開放註冊。免費 DNS 服務可能不穩定；ALB 重建後須人工更新 CNAME，詳見 [M0 技術決策](M0_TECH_DECISIONS.md)。

## 1. 展示時會使用的服務

| 用途 | 服務／資源 | 目前做法 |
|---|---|---|
| 網路 | VPC、兩個 AZ 的 Public／Private Subnet、路由、Internet Gateway、Security Group | ALB 連兩個 Public Subnet；Task 有 Public IP；RDS 私有且不公開 |
| 網站入口 | 一個 Application Load Balancer（ALB）、Listener、Target Group | ALB 將請求送到 ECS Task；Task SG 只接受 ALB SG 的應用流量 |
| 程式運行 | ECS Fargate Service 與一個 Task | 執行 Vikunja；更新容器時保留 RDS 資料 |
| 資料 | RDS for PostgreSQL，Single-AZ | 保存會員和任務；兩個 Private Subnet 組成 DB Subnet Group，但只有一個資料庫執行個體 |
| 程式版本 | ECR 儲存庫與映像；GitHub 原始碼（非 AWS） | 映像以 Commit SHA 標記，保留需要重新部署／回滾的版本 |
| 機密與權限 | Systems Manager Parameter Store Standard SecureString（暫定）、IAM Role、GitHub OIDC | 保存必要機密；部署 Role 與 Task Execution Role 分開 |
| 監控 | CloudWatch Logs、指標／Alarm、SNS | 收集日誌，展示異常通知 |
| IaC 狀態 | S3 bucket 存放 Terraform state | 與按需建立的運行資源分開管理 |

## 2. 展示結束後的處理

| 處理 | 資源 | 原因／注意事項 |
|---|---|---|
| **刪除** | ECS Service 與運行中的 Task | 停止 Fargate 運行計費；ECS Cluster 可保留供下次使用 |
| **刪除** | ALB、Listener、Target Group | 停止 ALB 小時費及其公開 IPv4 使用；只刪 ECS Service 不會刪掉 ALB |
| **還原演練通過後，才可快照及刪除** | RDS DB instance | 第一次刪除原資料庫前，先用快照還原到隔離的測試執行個體，確認舊會員與任務可讀、連線設定及 Terraform state 程序可重現。關站時停止新寫入，建立最新手動快照並等狀態為 `Available`，再刪除原資料庫；刪除時避免無意間再建立一份重複的最終快照。快照可能持續計費 |
| **刪除或設定短保留期** | 此次展示的 CloudWatch Alarm、Log Group、SNS 通知資源 | 告警在網站關閉後不再有用途；需要的證據先匯出。若保留日誌，設定明確期限並計入費用 |
| **保留** | ECR Repository 與指定映像 | 下次可直接部署相同 Commit；定期清理舊映像，避免無限制累積 |
| **保留** | S3 Terraform state bucket、必要機密與金鑰、GitHub 原始碼 | 下次重建仍需狀態、資料庫／應用設定及程式版本；Terraform backend 不可先於運行資源刪除 |
| **保留** | VPC、Subnet、路由、IGW、SG、RDS DB Subnet Group、IAM／OIDC、ECS Cluster | 作為下次部署的基礎層；這些資源本身通常沒有 ALB／RDS／Task 的運行時數費，但須檢查是否附帶其他計費資源 |

實作時將 Terraform 分成**保留的基礎層**與**按需建立的運行層**，使用分開的 state。S3 Backend 只儲存 Terraform state；Terraform 透過 AWS Provider 管理資源。關站只對運行層執行清理，並另外管理 RDS 手動快照；不可在一個包含所有資源的 state 上直接執行全域 `destroy`。還原後由 Terraform 管理新資料庫的具體程序須在 M3 實測；手動驗證會員、任務、Endpoint 和 state 一致後，才能第一次刪除原 RDS。本期不開發完整自動化關站及還原。

只按下 RDS 的「停止」不符合三個月按需部署的預算假設：停止期間仍收取儲存費，而且連續停止七天後會自動重新啟動。跨週停機須依上表確認快照可用後刪除執行個體；短期暫停則可另外評估停止操作。

## 3. 下次開啟的順序

1. 確認最新可用的 RDS 手動快照、保留的機密及要部署的 Commit SHA／ECR 映像。
2. 從快照建立**新的** RDS 執行個體；記錄新 DB Instance 識別碼與 Endpoint，核對 Terraform 運行層 state 與實際執行個體一致。
3. 更新 Vikunja 使用的資料庫連線設定；建立 ALB、ECS Service、Task、告警與通知，部署指定映像。
4. 驗證舊會員可登入、舊任務仍在、新程式版本正確；驗收註冊結束後再次確認自行註冊已關閉。完成後再依第 2 節關站。

這是**停機後還原**，不是使用者隨時可連的高可用服務；建立 RDS 與部署 Task 都需要等待時間。RDS 快照保存會員與任務資料。本專題不實作在任務中上傳圖片或檔案，因此沒有額外的上傳檔案需要還原。

**刪除保護門檻**：如果快照狀態、隔離還原測試、應用程式連線、會員／任務資料或 Terraform state 核對有任何一項未通過，保留原 RDS，不執行刪除；先記錄持續計費並排查。這個手動演練不能省略。

免費子網域可保留同一對外名稱，但每次重建 ALB 後須人工將 CNAME 改指向新 ALB 並等待 DNS 傳播，因此不能承諾立即恢復。若免費 DNS 不可靠，再評估其他 DNS 方案與費用。

## 4. 停機期間仍可能計費的項目

RDS 快照、ECR 映像、S3 Terraform state、保留的 CloudWatch 日誌，以及選用的網域／託管區等仍可能產生費用。Parameter Store Standard 參數目前無額外參數儲存費，若改用 Advanced、較高 API throughput 或客戶自行管理的 KMS 金鑰，須另估。上方三個月粗估已為少量保留成本留出範圍；實作規格、資料量及帳單出現後須重新校正。

## 參考

- [AWS：建立 RDS 手動快照](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_CreateSnapshot.html)
- [AWS：刪除 RDS 與快照選項](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_DeleteInstance.html)
- [AWS：從快照還原 RDS](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_RestoreFromSnapshot.html)
- [AWS：RDS 停止後七天自動啟動及停止期間計費](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_StopInstance.html)
- [AWS：RDS 手動快照在刪除執行個體後仍計費](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_WorkingWithAutomatedBackups.html)
- [AWS：ALB 計費](https://aws.amazon.com/elasticloadbalancing/pricing/)
- [AWS：公用 IPv4 計費](https://aws.amazon.com/vpc/pricing/)
- [AWS：刪除 ECS Service 不會刪除 ALB](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/delete-service-v2.html)
- [AWS：ECS 使用 Parameter Store 機密](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/secrets-envvar-ssm-paramstore.html)
- [AWS：Terraform S3 backend](https://docs.aws.amazon.com/prescriptive-guidance/latest/terraform-aws-provider-best-practices/backend.html)
- [Vikunja：檔案儲存設定](https://vikunja.io/docs/config-options/)
