# M3 步驟 3：Runtime Terraform（本機撰寫）

> **版本說明。** 第二階段的原 Runtime 基線。ALB、ECS 和 RDS 保留為進階選做。 [EC2 優先專題計畫](PROJECT_PLAN.md)

> 狀態：已寫入 Runtime 資源宣告並通過本機 `fmt`／`validate`；尚未執行 `terraform plan` 或 `apply`，沒有建立 AWS 資源。以下是**設計與待驗證程序**，不是部署紀錄。

## 這一層做什麼

Runtime 是展示時才需要、會持續產生費用的運行層。它讀取 [Foundation](M3_STEP2_FOUNDATION.md) 已建立的 VPC、Subnet、Security Group、ECR、ECS Cluster 和 IAM Role 輸出，建立 ALB、單一 ECS Fargate Service、Single-AZ RDS，以及應用日誌。ALB 同時使用兩個 Public Subnet；目前只有**一個 Task** 和**一個 Single-AZ DB**，不能稱為跨 AZ 備援。Task 配 Public IP，在 Public Subnet 經 Internet Gateway 存取 ECR、SSM 和 CloudWatch；Task 應用埠只接受 ALB Security Group，DB 只接受 Task Security Group。

## 逐檔用途

| 檔案 | 用途 |
|---|---|
| `infra/runtime/versions.tf` | 固定 Terraform／Provider 版本及獨立的 S3 state key；bucket 名稱日後在 `init` 時提供。 |
| `infra/runtime/variables.tf` | 限制 bucket、公開主機名、初始映像 digest、PostgreSQL 版本與選用的快照 ID。 |
| `infra/runtime/terraform.tfvars.example` | 提供輸入範例；占位值刻意無法直接部署，實際 `terraform.tfvars` 不提交。 |
| `infra/runtime/foundation.tf` | 從 Foundation state 讀取非機密資源 ID／ARN；此操作需要讀取整份 Foundation state 的權限。 |
| `infra/runtime/load_balancer.tf` | 查找已簽發的 ACM 憑證；建立跨兩個 Public Subnet 的 ALB、Target Group、443 HTTPS Listener 及 80→443 轉址。健康檢查使用 Vikunja `/health`。 |
| `infra/runtime/database.tf` | 透過 ephemeral SSM 讀取密碼並以 RDS `password_wo` 建新 DB；或從指定手動快照還原 DB。DB 不公開、Single-AZ，預設有刪除保護。 |
| `infra/runtime/logs.tf` | 建立 ECS 應用程式 CloudWatch Log Group，保留 7 天。 |
| `infra/runtime/ecs.tf` | 查找指定 digest 的 ECR Image；註冊首版 Task Definition 並建立單一 Task 的 Fargate Service。設定 SSM 機密引用、公開 IP、ALB、部署健康檢查與 circuit breaker。 |
| `infra/runtime/outputs.tf` | 輸出網址、ALB DNS、Service 名稱、DB 識別碼／Endpoint 和 Log Group；不輸出密碼。 |

## 預計建立的資源與關係

Runtime 程式目前宣告 **8 個 AWS 資源實例**：一個 ALB、一個 Target Group、兩個 Listener、一個 RDS DB Instance、一個 CloudWatch Log Group、一個 ECS Task Definition、一個 ECS Service。ACM 憑證、兩個 SSM SecureString、ECR 映像和手動 RDS 快照是**外部前置條件或保留資料**，不在 Runtime state。`aws_acm_certificate`／`aws_ecr_image` 是唯讀查詢，不會建立資源。

資料路徑：瀏覽器 → HTTPS ALB → `/health` 正常的 Task → 私有 RDS。Task 使用 Execution Role 拉取 ECR 映像、讀取指定 SSM 機密並傳送 CloudWatch Logs。HTTP 80 只轉址到 HTTPS，ALB 到 Task 的 VPC 內部連線是 HTTP 3456。Task 的 `VIKUNJA_SERVICE_ENABLEREGISTRATION` 預設為 `false`；日後驗收期間短暫開啟註冊，需要用受控的新 Task Definition 部署，驗收後再關閉。任務附件功能關閉。

## 未來 `plan`／部署前要準備

1. Bootstrap bucket 和 Foundation state／資源已存在，Terraform 操作者可讀取兩個 state key、相關 AWS 服務與兩個 SSM 參數。既有 GitHub OIDC Provider 和 Repository subject 已於 2026-11-30 唯讀核對，結果見[步驟 2](M3_STEP2_FOUNDATION.md)；Foundation 資源仍未建立。
2. 免費子網域必須可控制 DNS 驗證記錄，東京區域 ACM 憑證已簽發，且憑證的網域與 `public_hostname` 一致。Runtime 在 `plan` 查找 `ISSUED` 憑證；ALB 建立後，將子網域 CNAME 指到新的 ALB DNS，並實測瀏覽器憑證和 HTTPS。若免費 DNS 或憑證不可用，就停止公開登入展示；不要把 HTTP 當作替代入口。
3. 手動建立 `/aws-todolist/demo/db-password` 與 `/aws-todolist/demo/vikunja-secret` 兩個 SSM Standard SecureString，值不進 Git、tfvars、一般 Terraform state 或日誌。建立新 DB 時，Runtime 以 ephemeral 讀取前者、以 write-only 欄位設定密碼；Task Definition 只保留參數 ARN。若日後旋轉 DB 密碼，需另行設計同步更新 RDS 與參數，不能只改 SSM 值。
4. Foundation ECR Repository 已有**經測試與安全掃描通過**的映像。`initial_image_digest` 必須是該映像的 SHA256 digest。Runtime 在 `plan` 可確認 digest 存在，**不會檢查掃描結果是否合格**；掃描品質閘門屬 M4，初次部署前仍要人工核對報告。
5. `postgres_engine_version` 填入東京區域 `db.t4g.micro` 可用的 PostgreSQL 17 minor version。範例檔沒有可直接套用的版本，以免過期或不可訂購。確認 AWS Billing／預算後才審查 `plan`，並明確授權 `apply`。

## Terraform 與 GitHub Actions 的分工

Terraform 建立 ECS Cluster（Foundation）、Service 與**初始** Task Definition（Runtime）。後續 GitHub Actions 在測試與掃描過關後註冊新 Task Definition 並更新 Service。Runtime Service 對 `task_definition` 設定 `ignore_changes`，避免後續 `terraform apply` 把 Service 指回 Terraform 最初註冊的舊版。這仍須在 M4 **實際部署 v2 後再執行 plan／apply 驗證**；本機 `validate` 無法證明 AWS 行為。

`ignore_changes` 也表示 Terraform 修改 Task Definition 的環境變數，不會自動讓既有 Service 切換到新版本。驗收時開關註冊、更新 DB Endpoint 等，需由受控部署流程更新正在運行的 Task Definition。重新建立整個 Runtime 時，Terraform 會以當時的 DB Endpoint 註冊新的初始版本。ECS deployment circuit breaker 已啟用，但第一次部署沒有前一個成功版本可回退；M5 必須在成功版本存在後才做失敗回滾驗收。

## RDS 快照與清理邊界

正式 DB Instance 在 Runtime state，**手動快照不在 Runtime state**。`deletion_protection = true` 且 `skip_final_snapshot = true`：直接 `destroy` 不能當作安全清理指令，後者也不會替你製作最後一份備份。首次刪除原 DB 前，先停止寫入，建立手動快照，等到 Available；以**不同 DB 識別碼和獨立 state**建立隔離測試 DB，確認會員／任務資料與新 Endpoint 可用，核對測試與正式資源各自的 state。任何檢查失敗就保留原 DB，接受暫時計費並修正問題。若驗證後又有新寫入，必須重新製作並驗證包含新資料的快照。

每次正式關站前確認已驗證的快照是本次正確備份，再**單獨審查**將 `deletion_protection` 暫時改為 `false` 的 plan／apply；重新審查 destroy plan 只會清除 Runtime 預期資源，才執行 destroy。下次重新開站時指定 `restore_snapshot_identifier`，快照還原會建立新的 DB Instance；核對 Terraform state、DB Endpoint 與應用連線後才能恢復使用。這些都是待 AWS 實測的**手動作業**，目前沒有自動關站或快照還原程式。不要把隔離測試 DB 納入 Runtime 的整層清理。

## 費用與目前界線

ALB、Public IPv4、Fargate Task、RDS Instance／儲存與 CloudWatch Logs 可能在 Runtime 存在期間計費；首次隔離還原時會短暫同時有兩個 RDS DB。手動快照、ECR 映像與 S3 state 在關站後仍可能有儲存費。本層不宣告 NAT Gateway、Interface VPC Endpoint 或 Multi-AZ DB。告警與 SNS 尚未宣告，依 M5 選定可重現的指標後補上，不能把 Log Group 誤稱已完成告警。

本機 `fmt`／`validate` 只能檢查語法與 Provider schema，無法確認東京規格可用、DNS／ACM、VPC 路由、ECR 掃描結果、RDS 還原、應用健康、費用或回滾。公開 GitHub OIDC subject 與帳戶既有 Provider 已核對；下一步先檢視本層設計與其餘輸入條件。**此文件不授權執行 `plan`、`apply` 或建立 AWS 資源**。

## 參考

- [Terraform ECR Image data source](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/data-sources/ecr_image)
- [Terraform ACM Certificate data source](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/data-sources/acm_certificate)
- [Terraform RDS DB Instance](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/db_instance)
- [Terraform ephemeral SSM Parameter](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/ephemeral-resources/ssm_parameter)
- [Amazon ECS deployment circuit breaker](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/deployment-failure-detection.html)
