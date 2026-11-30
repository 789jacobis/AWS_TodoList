# M3 步驟 1：Terraform 分層與計費檢查

> 狀態：本機準備。本文及 `infra/` 只定義結構；尚未執行 `terraform plan`／`apply`，也沒有建立 AWS 資源。M3 其他步驟才會補齊基礎設施與運行服務的 Terraform 定義。

## 為什麼分成三個 root

每個目錄是一個獨立的 Terraform root module，也有自己的 state。`bootstrap` 使用**本機 state** 建立保存 state 的 S3 bucket；`foundation` 和 `runtime` 使用**同一個 bucket 的不同 key**。S3 backend 只存放 state，AWS Provider 才會管理 AWS 資源。

| Root | State 位置 | 預定管理範圍 | 展示結束 |
|---|---|---|---|
| `infra/bootstrap` | 本機 `terraform.tfstate`（忽略提交，另做安全備份） | S3 state bucket、版本控制、AES256 加密、封鎖公開存取 | 保留；bucket 設有 `prevent_destroy`，不可當作一般清理項目 |
| `infra/foundation` | S3 `aws-todolist/foundation.tfstate` | VPC、兩個 AZ 各一個 Public／Private Subnet、IGW／路由、Security Group、DB Subnet Group、ECR、ECS Cluster、必要 IAM／GitHub OIDC、需保留的機密命名與權限 | 保留，讓下次開站可沿用 |
| `infra/runtime` | S3 `aws-todolist/runtime.tfstate` | ALB／Listener／Target Group、ECS Service／Task Definition、一個 Public IP Task、私有 Single-AZ RDS、展示期間的 CloudWatch／SNS；需要時從指定手動快照建立新 RDS | 完成資料安全檢查後才清理 |

目前只寫好 `bootstrap` 的 S3 定義及三個 root 的版本／backend 設定；`foundation` 和 `runtime` **尚無資源宣告**，因此它們的 `validate` 通過只能證明設定語法有效，不能代表 VPC、ECS 或 RDS 已完成。S3 backend 使用 `use_lockfile = true`，不建立 DynamoDB 鎖定表。Bucket 名稱在 `init` 時提供，不把帳號專屬名稱寫入公開程式庫。

## 資源關係與後續介面

1. `bootstrap` 建立 state bucket 後，先備份其本機 state，再分別初始化 `foundation` 和 `runtime` 的 S3 backend。
2. `foundation` 將 VPC／Subnet／Security Group／ECR／Cluster 等必要 ID 輸出給 `runtime`。後續實作時使用 Terraform remote state 讀取必要的**非機密**輸出；不要把密碼、Token 或機密值放在 output。
3. `runtime` 的 ALB 跨兩個 Public Subnet；目前只運行一個 Fargate Task，在 Public Subnet 取得 Public IP。Task 的應用埠只接受 ALB Security Group。RDS 使用兩個 Private Subnet 組成 DB Subnet Group，但 DB Instance 是 Single-AZ，不宣稱跨 AZ 故障切換。第一版不建 NAT Gateway 或 Interface VPC Endpoint。
4. GitHub Actions 負責應用映像及已部署的 Task Definition 版本；Terraform 負責 ECS Service 的基礎設定。後續在 Service 的 `task_definition` 欄位實作 `ignore_changes`，並於 M4 實測再次 `apply` 不會退回舊版。重建運行層時要先指定已掃描的 ECR 映像 digest。
5. RDS 登入密碼預計放在 SSM Parameter Store Standard SecureString；Terraform 若直接建立帶有機密值的參數，該值可能進入 state。實作前先選定避免將明文機密寫入 state／Git 的方法，並檢查 Task Execution Role 的讀取權限。
6. HTTPS 仍是公開展示門檻。免費子網域的 DNS 控制與 ACM 驗證尚待 M3 實測；憑證簽發與瀏覽器 HTTPS 未通過前不公開登入或註冊。

## 哪些資源何時計費

這是**檢查清單**，不是定價或帳單上限。建立前需用東京 `ap-northeast-1` 的當期價格與 AWS Billing 再核對。

| 資源 | 主要計費觸發／需觀察的量 | 關站後處理 |
|---|---|---|
| VPC、Subnet、路由、IGW、Security Group、IAM Role、ECS Cluster | 這些配置本身通常沒有執行個體小時費；附帶資源須逐一檢查 | 保留 |
| S3 Terraform state bucket | 物件儲存、版本歷史及請求；版本控制會累積舊版 | 保留，定期檢查容量 |
| ECR | 映像儲存及相關傳輸 | 保留必要 digest，定期清除不需要的映像 |
| SSM Parameter Store | Standard 參數的用量條件、API throughput、選用 KMS 金鑰 | 保留必要機密；若改 Advanced／KMS 重新估價 |
| ALB | 存在期間的小時、LCU、公開 IPv4 等 | 運行層清理 |
| Fargate Task | 執行期間的 vCPU／記憶體、Public IPv4、網路流量 | 運行層清理 |
| RDS PostgreSQL | DB 執行個體、儲存／備份、可能的 I/O | 通過還原門檻後清理 DB；保留手動快照 |
| 隔離還原用的第二個 RDS | 與原 DB 同時存在期間增加的執行個體及儲存費 | 驗證完成立即清理測試 DB |
| RDS 手動快照 | 原 DB 刪除後仍可能持續計費的快照儲存 | 保留已核對的快照，定期檢查 |
| CloudWatch Logs／Alarm、SNS | 日誌寫入／保存、告警與通知用量 | 匯出證據後按運行層策略清理或設定短保留期 |

每月預計展示約 20 小時，但**建立、還原、測試、展示、清理完成**都算上線時間；忘記刪除 ALB 或 RDS 不受這個時數假設限制。既有三個月 US$15–40 粗估見 [個人展示成本方案](AWS_DEMO_RESOURCE_PLAN.md)，實際規格完成後重新計算。

## 建立與清理順序

### 建立

1. 複查 AWS Billing、預算及將使用的 Region；確認 DNS／HTTPS 的實測方案，尚未通過時只做本機 Terraform 檢查。
2. `bootstrap`：選擇全球唯一 bucket 名稱，先審查 plan，建立 bucket；備份本機 state 到安全位置。此步會建立 AWS 資源，**目前尚未執行**。
3. `foundation`：以 bucket 名稱初始化 S3 backend，審查 plan 後建立保留層。確認四個 Subnet 分布於兩個 AZ，且沒有 NAT Gateway／Interface Endpoint。
4. `runtime`：核對指定映像 digest 與可用快照，初始化獨立 backend，審查 plan 後建立運行層。檢查公開 HTTPS、ALB→Task→RDS、直接存取 Task 被阻擋、資料持久化。

### 第一次清理前的硬性門檻

1. 停止新的寫入，建立**手動** RDS 快照，等狀態為 `Available`。
2. 從快照建立**隔離的新 DB Instance**；使用不同名稱／獨立 state，避免影響正式運行層。連線確認會員與任務資料完整，並驗證應用改用新 Endpoint 後可正常讀取。
3. 核對測試 DB 與正式 DB 各自的 Terraform state、實際資源及清理目標。若任何一步失敗，**保留原 RDS**，記錄繼續計費並修正問題。
4. 通過後清理隔離 DB；正式關站時再建立最新手動快照並確認可用，才允許清理正式運行層。不可將快照放在會被 `runtime destroy` 一起刪除的管理範圍。

### 正式關站

先確認快照／資料與 state，再審查 `runtime` 的 destroy plan，確認目標只有可刪的 ALB、ECS Service／Task、RDS 與運行期監控資源。完成後查看 AWS Console／Billing，核對 ALB、Task、RDS、公開 IPv4 及隔離測試 DB 都已清理。`foundation`、`bootstrap`、ECR 必要映像與手動快照繼續保留。這是待實測的人工程序，**不是已完成的自動關站功能**。

## 本機驗證與目前界線

Terraform 版本固定在 1.17.x；AWS Provider 限定 6.x。2026-11-30 本機使用 Terraform 1.17.1，下載官方 ZIP 並核對 SHA256；三個 root 的 `.terraform.lock.hcl` 固定 AWS Provider 6.74.0。可將相同版本的 `terraform.exe` 放進忽略提交的 `.tools/terraform-1.17.1/`，再於專案根目錄執行下列指令；若已安裝到 PATH，也可將路徑改成 `terraform`。各 root 在**不連接 backend**的情況執行：

```powershell
$tf = '.\.tools\terraform-1.17.1\terraform.exe'
& $tf -chdir=infra/bootstrap init -backend=false
& $tf -chdir=infra/bootstrap fmt -check
& $tf -chdir=infra/bootstrap validate
& $tf -chdir=infra/foundation init -backend=false
& $tf -chdir=infra/foundation fmt -check
& $tf -chdir=infra/foundation validate
& $tf -chdir=infra/runtime init -backend=false
& $tf -chdir=infra/runtime fmt -check
& $tf -chdir=infra/runtime validate
```

**本次結果（2026-11-30）**：三個 root 的 `init -backend=false`、`fmt -check`、`validate` 均通過。本機一般受限程序第一次載入 Provider schema 沒有回應；改以允許該子程序啟動的執行權限重跑後三個 `validate` 均成功。這是本機工具啟動問題，並非 AWS 服務驗證。`init -backend=false` 仍可能下載 Provider，但不會初始化 S3 backend；`fmt`／`validate` 不會建立 AWS 資源。`plan` 需在後續資源定義完成、backend 及 AWS 存取條件就緒後執行，不能用本步的語法通過冒充部署驗收。

## 參考

- [Terraform S3 backend 與 lockfile](https://developer.hashicorp.com/terraform/language/backend/s3)
- [Terraform partial backend configuration](https://developer.hashicorp.com/terraform/language/backend)
- [Terraform 官方版本下載](https://releases.hashicorp.com/terraform/1.17.1/)
- [AWS Provider S3 bucket](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/s3_bucket)
- [AWS ALB 定價](https://aws.amazon.com/elasticloadbalancing/pricing/)、[Fargate 定價](https://aws.amazon.com/fargate/pricing/)、[RDS 定價](https://aws.amazon.com/rds/postgresql/pricing/)
