# M3 步驟 1：Terraform 分層與計費檢查

> **版本說明。** 第二階段的原 Terraform 基線。經典架構的資源歸屬與 state 規劃見新計畫。 [EC2 優先專題計畫](PROJECT_PLAN.md)

> 狀態：M3 步驟 1 的本機分層與驗證已完成；Foundation 資源宣告見[步驟 2](M3_STEP2_FOUNDATION.md)，Runtime 資源宣告見[步驟 3](M3_STEP3_RUNTIME.md)。尚未執行 `terraform plan`／`apply`，也沒有建立 AWS 資源。

## 為什麼分成三個 root

每個目錄是一個獨立的 Terraform root module，也有自己的 state。`bootstrap` 使用**本機 state** 建立保存 state 的 S3 bucket；`foundation` 和 `runtime` 使用**同一個 bucket 的不同 key**。S3 backend 只存放 state，AWS Provider 才會管理 AWS 資源。

| Root | State 位置 | 預定管理範圍 | 展示結束 |
|---|---|---|---|
| `infra/bootstrap` | 本機 `terraform.tfstate`（忽略提交，另做安全備份） | S3 state bucket、版本控制、AES256 加密、封鎖公開存取 | 保留；bucket 設有 `prevent_destroy`，不可當作一般清理項目 |
| `infra/foundation` | S3 `aws-todolist/foundation.tfstate` | VPC、兩個 AZ 各一個 Public／Private Subnet、IGW／路由、Security Group、DB Subnet Group、ECR、ECS Cluster、必要 IAM／GitHub OIDC、機密參數的名稱與讀取權限；不將機密值寫入 state | 保留，讓下次開站可沿用 |
| `infra/runtime` | S3 `aws-todolist/runtime.tfstate` | ALB／Listener／Target Group、ECS Service／Task Definition、一個 Public IP Task、私有 Single-AZ RDS、展示期間的 CloudWatch／SNS；需要時從指定手動快照建立新 RDS | 完成資料安全檢查後才清理 |

步驟 1 起初只寫了 `bootstrap` 的 S3 定義及三個 root 的版本／backend 設定；步驟 2、3 分別加入 Foundation 與 Runtime 資源宣告。目前的 `validate` 只證明本機語法與 Provider schema 檢查通過，不能代表 VPC、ECS 或 RDS 已建立或可正常運行。S3 backend 使用 `use_lockfile = true`，不建立 DynamoDB 鎖定表。Bucket 名稱在 `init` 時提供，不把帳號專屬名稱寫入公開程式庫。

## 資源關係與後續介面

1. `bootstrap` 建立 state bucket 後，先備份其本機 state，再分別初始化 `foundation` 和 `runtime` 的 S3 backend。現在尚未建立 bucket，也尚無可備份的 bootstrap state。
2. `foundation` 將 VPC／Subnet／Security Group／ECR／Cluster 等必要 ID 輸出給 `runtime`。若使用 `terraform_remote_state` 讀取這些非機密 output，**讀取者仍可存取整份 foundation state**；output 不含密碼並不等於 state 權限被限制。Foundation state 不存機密值，且只讓受信任的 Terraform 操作者讀取；GitHub 應用部署 Role 不授予 state bucket 讀取權。若後續需讓不同角色只讀取資源 ID，改用 AWS data source 或其他非機密設定來源。
3. `runtime` 的 ALB 跨兩個 Public Subnet；目前只運行一個 Fargate Task，在 Public Subnet 取得 Public IP。Task 的應用埠只接受 ALB Security Group。RDS 使用兩個 Private Subnet 組成 DB Subnet Group，但 DB Instance 是 Single-AZ，不宣稱跨 AZ 故障切換。第一版不建 NAT Gateway 或 Interface VPC Endpoint。
4. GitHub Actions 負責應用映像及已部署的 Task Definition 版本；Terraform 負責 ECS Service 的基礎設定。Runtime 已在 Service 的 `task_definition` 欄位寫入 `ignore_changes`，仍需於 M4 實測再次 `apply` 不會退回舊版。重建運行層時要先指定已掃描的 ECR 映像 digest。
5. RDS 登入密碼與 Vikunja 應用密鑰預計分別放在 SSM Parameter Store Standard SecureString。Terraform 只管理固定參數名稱／ARN 的引用及最小 IAM 權限；機密值如何建立與更新，依下方「機密管理」執行。
6. HTTPS 仍是公開展示門檻。現在可撰寫 Foundation 網路與權限的 Terraform 程式；日後取得建立資源的授權後，也可先部署不提供公開登入的基礎層。免費子網域的 DNS 控制與 ACM 驗證尚待 M3 實測；憑證簽發及瀏覽器 HTTPS 未通過前，不公開登入或開放註冊。

## State 存取與 Bootstrap 備份

- **目前已寫入程式碼、尚未部署**：Bootstrap bucket 宣告版本控制、AES256 伺服器端加密、四項 S3 Block Public Access，以及拒絕非 TLS 存取的 bucket policy；`force_destroy = false`、`prevent_destroy = true`。這些設定不會保護尚未建立的 bucket，也不能取代 IAM 權限審查。
- **IAM 邊界**：執行 Bootstrap／Foundation／Runtime Terraform 的操作者需有各自所需的 AWS API 權限；S3 backend 只給受信任的 Terraform 操作者使用。對 bucket 授予必要的 `s3:ListBucket`，對各 state key 授予 `s3:GetObject`、`s3:PutObject`；啟用 `use_lockfile` 時，對對應 `.tflock` 物件另授予 `s3:GetObject`、`s3:PutObject`、`s3:DeleteObject`。`DeleteObject` 不需授予 state 物件。Foundation 與 Runtime 的 key 分開授權，GitHub OIDC 應用部署 Role 不讀寫 Terraform state。Bootstrap 剛建立 bucket 時，IAM 權限可能需要由現有操作者先取得；不能依賴尚未建立的 Foundation Role 來建立 Foundation 自己的 backend。
- **傳輸與本機資料**：`infra/bootstrap/main.tf` 已補上拒絕非 TLS 存取的 bucket policy 宣告，尚未在 AWS 驗證。S3 端加密不會自動加密電腦上的 `terraform.tfstate`。日後首次 Bootstrap `apply` 成功後，立即將本機 state 複製到**專案與 Git 以外、受作業系統加密及權限保護**的位置，核對備份檔雜湊，並記錄還原到隔離目錄的做法。每次修改 Bootstrap 後更新備份；不得把 state、備份或憑證提交到公開 Repository。此程序尚未執行，也尚未驗證還原。

## 機密管理：避免明文進入 Terraform State

- `sensitive = true` 只遮蔽部分命令列輸出，**不保證值不進 state**。一般 `aws_ssm_parameter.value` 即使類型為 SecureString，明文仍可能留在 Terraform state；`aws_db_instance.password` 也是如此。因此不使用這兩個一般欄位傳遞實際密碼，也不把密碼放進 `tfvars`、output、GitHub Repository 或日誌。
- **目前選定的低成本做法**：在日後獲准建立 AWS 資源時，人工建立兩個 SSM **Standard SecureString**（RDS 密碼與 Vikunja 應用密鑰）；記錄參數名稱、ARN、建立者及更新程序，值本身不進文件或 Git。Foundation Terraform 定義引用這些固定 ARN 的 IAM 權限，**不管理參數值**；這是有意記錄的 Terraform 管理範圍例外，不把手動建立說成 IaC 已完成。
- Runtime 已宣告以 ephemeral SSM 讀取密碼，再送入 RDS 的 `password_wo`（write-only），避免密碼保存到 plan／state；尚待 AWS 實測確認。從快照還原時須確認密碼沿用與參數一致。執行 Runtime Terraform 的操作者需有讀取該參數的權限。ECS Task Definition 的 `secrets` 只記錄 SSM 參數 ARN，Task Execution Role 僅對指定參數給 `ssm:GetParameters`；若使用客戶管理的 KMS key，另評估 `kms:Decrypt` 與費用。

## RDS 快照的 Terraform 管理邊界

正式 RDS DB Instance 屬於 Runtime；**手動快照不放入 Runtime state**，也不讓 `runtime destroy` 管理唯一備份。隔離還原測試 DB 使用不同識別碼與獨立 state。Runtime 已提供選用的快照識別碼輸入，讓重新開站可以從已核對的手動快照建立新 DB，並記錄新 Endpoint；實際還原尚待驗證。

`terraform destroy` 本身不會檢查會員與任務是否已成功還原，不能只靠「快照在另一個 state」作為刪除許可。首次刪除原 DB 前，必須完成下方隔離還原門檻；後續每次關站仍須確認最新快照可用並審查 destroy plan。Runtime 已預設 RDS deletion protection，解除時必須單獨審查；`skip_final_snapshot` 不會替你保留資料。AWS 手動快照在刪除 DB 後仍會保留，但會持續占用儲存費。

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

1. 現階段只寫程式碼與執行本機 `fmt`／`validate`。日後決定執行 `plan`／`apply` 前，再複查 AWS Billing、預算、Region、操作者權限及免費 DNS／HTTPS 的實測安排。Foundation 可先於 HTTPS 建立；網站公開登入仍須等 HTTPS 驗證通過。
2. `bootstrap`：選擇全球唯一 bucket 名稱，先審查 plan，建立 bucket；備份本機 state 到安全位置。此步會建立 AWS 資源，**目前尚未執行**。
3. `foundation`：以 bucket 名稱初始化 S3 backend，審查 plan 後建立保留層。確認四個 Subnet 分布於兩個 AZ，且沒有 NAT Gateway／Interface Endpoint。
4. `runtime`：核對指定映像 digest 與可用快照，初始化獨立 backend，審查 plan 後建立運行層。檢查公開 HTTPS、ALB→Task→RDS、直接存取 Task 被阻擋、資料持久化。

### 第一次清理前的硬性門檻

1. 停止新的寫入，建立**手動** RDS 快照，等狀態為 `Available`。
2. 從快照建立**隔離的新 DB Instance**；使用不同名稱／獨立 state，避免影響正式運行層。連線確認會員與任務資料完整，並驗證應用改用新 Endpoint 後可正常讀取。
3. 核對測試 DB 與正式 DB 各自的 Terraform state、實際資源及清理目標。若任何一步失敗，**保留原 RDS**，記錄繼續計費並修正問題。
4. 通過後清理隔離 DB。若從步驟 1 停止寫入起直到刪除原 DB 都沒有新資料，已驗證的同一份快照即可作為本次保留備份，無須多做一份。若期間恢復寫入，先建立更新的手動快照並驗證新資料可還原；未完成前保留原 DB 與先前已驗證的快照。確認清理目標中沒有唯一備份，才允許清理正式運行層。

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

## 下一步交付與停止點

Foundation 與 Runtime 的本機資源宣告已完成，逐檔用途見 [M3 步驟 2](M3_STEP2_FOUNDATION.md)和[步驟 3](M3_STEP3_RUNTIME.md)。GitHub OIDC subject 與既有 AWS Provider 已核對。**沒有建立 RDS、ALB、運行中的 Task、NAT Gateway、Interface VPC Endpoint 或其他計畫外計費資源**；也未執行 `plan`／`apply`。下一個停止點是核對 HTTPS 等其餘外部前置條件、審查程式碼與資源清單，再決定是否執行 `plan` 或 `apply`。

## 參考

- [Terraform S3 backend 與 lockfile](https://developer.hashicorp.com/terraform/language/backend/s3)
- [Terraform partial backend configuration](https://developer.hashicorp.com/terraform/language/backend)
- [Terraform remote state 的完整 state 存取提醒](https://developer.hashicorp.com/terraform/language/state/remote-state-data)
- [Terraform ephemeral 與 write-only 欄位](https://developer.hashicorp.com/terraform/language/manage-sensitive-data/ephemeral)
- [AWS Provider SSM SecureString 與 `value_wo`](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/ssm_parameter)
- [AWS Provider RDS `password_wo`](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/db_instance)
- [ECS Task Execution Role 讀取 SSM 權限](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/task_execution_IAM_role.html)
- [RDS 刪除與手動快照保留](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_DeleteInstance.html)
- [Terraform 官方版本下載](https://releases.hashicorp.com/terraform/1.17.1/)
- [AWS Provider S3 bucket](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/s3_bucket)
- [AWS ALB 定價](https://aws.amazon.com/elasticloadbalancing/pricing/)、[Fargate 定價](https://aws.amazon.com/fargate/pricing/)、[RDS 定價](https://aws.amazon.com/rds/postgresql/pricing/)
