# M3 步驟 2：Foundation Terraform 宣告與審查

> **版本說明。** 第二階段的原 Foundation 基線。目前第一階段先做 EC2，共用資源的歸屬見新計畫。 [EC2 優先專題計畫](PROJECT_PLAN.md)

> 2026-11-30：已寫好本機 Terraform 宣告，`fmt -check`、`validate` 通過；**未執行 `plan`／`apply`，未建立 AWS 資源**。本文件列出程式預計建立的內容，不是 AWS 實測紀錄。

## 這一層負責什麼

Foundation 保留跨展示時段仍要使用的網路、存放映像的 ECR、空的 ECS Cluster 及 IAM 權限。它不建立 ALB、運行中的 Fargate Task 或 RDS DB Instance。ALB 需要兩個 Public Subnet，所以此層會在東京區域選兩個可用 AZ，各建一個 Public 與一個 Private Subnet。**兩個 AZ 的子網路不代表目前已有兩個 Task 或 Multi-AZ RDS 備援。**

| 位置 | CIDR | 用途 |
|---|---|---|
| Public A／B | `10.42.0.0/24`、`10.42.1.0/24` | 日後 ALB 跨兩個子網；ECS Service 在其中運行一個有 Public IP 的 Task |
| Private A／B | `10.42.10.0/24`、`10.42.11.0/24` | 組成 RDS DB Subnet Group；日後只建立一個 Single-AZ DB |

AZ 名稱由 AWS 在未來的 `plan` 階段查詢，依帳戶可用 AZ 選前兩個；目前尚未連接 AWS 核對。Public route table 有通向 Internet Gateway 的預設路由；Private route table 只有 VPC 內部路由。沒有 NAT Gateway 或 VPC Endpoint。Public Subnet 的 `map_public_ip_on_launch` 設為 `false`；日後 ECS Service 須明確設定 `assignPublicIp = ENABLED`。

## Terraform 檔案用途

| 檔案 | 作用 |
|---|---|
| `infra/bootstrap/main.tf` | 原有 S3 state bucket、版本控制、AES256 加密和封鎖公開存取；本次補上拒絕非 TLS 存取的 bucket policy 宣告。Bootstrap 仍以本機 state 管理。 |
| `infra/foundation/versions.tf` | 固定 Terraform／AWS Provider 版本，將 Foundation state 指向獨立 S3 key 並使用 `.tflock`；bucket 名稱留待日後 `init` 提供。 |
| `infra/foundation/.terraform.lock.hcl` | 鎖定已下載的 AWS Provider 6.74.0 與校驗值，避免自動換成不同版本。 |
| `infra/foundation/locals.tf` | 集中放專案名稱、四個 CIDR、AZ 對應、標籤及預定的兩個 SSM 參數名稱；不含密碼。 |
| `infra/foundation/variables.tf` | 要求填入 GitHub OIDC 的**完整且精確** `sub` claim，只接受 `main` 分支，禁止萬用字元。 |
| `infra/foundation/terraform.tfvars.example` | 記錄已由 GitHub Actions 實測的本儲存庫 OIDC `sub`；真正的 `terraform.tfvars` 會被 Git 忽略。若儲存庫更名、移轉或改 OIDC 模板，需重新核對。 |
| `infra/foundation/network.tf` | 宣告 VPC、IGW、四個 Subnet、公開與私有路由表／關聯，以及跨兩個 Private Subnet 的 DB Subnet Group。 |
| `infra/foundation/security_groups.tf` | 宣告 ALB／Task／DB 三個 Security Group 與各自明確的入站、出站規則。 |
| `infra/foundation/containers.tf` | 宣告保留的 ECR Repository（映像標籤不可覆寫、不強制刪除）及空的 ECS Cluster。 |
| `infra/foundation/iam.tf` | 宣告 ECS Task Execution Role、無額外 AWS API 權限的 Task Role、查詢既有 GitHub OIDC Provider，以及受限的部署 Role／Policy。 |
| `infra/foundation/outputs.tf` | 輸出 Runtime 需要的 VPC、Subnet、SG、DB Subnet Group、ECR、Cluster、Role ARN 與 SSM 參數 ARN；不輸出機密值。 |

## 預計建立的 AWS 資源

若日後執行 Foundation `apply` 且設定通過審查，Terraform 預計建立 **32 個 Foundation 資源實例**：

| 類別 | 預計資源 | 數量 |
|---|---|---:|
| 網路 | VPC、Internet Gateway、四個 Subnet、公開／私有 Route Table、一條公開預設 Route、四個 Route Table Association、DB Subnet Group | 14 |
| Security Group | ALB／Task／DB 三組 SG，七條獨立規則 | 10 |
| 容器基礎 | 一個 ECR Repository、一個 ECS Cluster | 2 |
| IAM | 三個 Role、一個 AWS managed policy attachment、兩個 inline policy；既有 OIDC Provider 只查詢 | 6 |

本次另在 Bootstrap 宣告 **一個 S3 bucket policy**；原有的 S3 bucket、版本控制、加密及公開存取封鎖仍尚未建立。`data` blocks 會在未來查詢 AZ、AWS Partition、帳號 ID 和既有 OIDC Provider，不會建立資源。以上數量是根據程式碼的預期展開值，尚未以 AWS `plan` 核對。

### 實際網路規則

| SG | 入站 | 出站 |
|---|---|---|
| ALB | 網際網路 → 80、443；80 日後只供轉址 HTTPS | → Task SG 的 TCP 3456 |
| Task | 僅 ALB SG → TCP 3456 | → 公開 HTTPS 443（ECR、SSM、CloudWatch 等）；→ DB SG 的 TCP 5432 |
| DB | 僅 Task SG → TCP 5432 | 不加開出站規則；已建立連線的回應由 SG 的 stateful 行為處理 |

Task 未來雖有 Public IP，仍不能由網際網路直接連其應用埠。這需要日後以實際連線測試證明；`validate` 只能檢查語法。ALB 的 80／443 SG 規則目前也沒有 ALB 或 Listener；**HTTPS 驗證通過前不得提供公開登入或註冊**。

## IAM、State 與機密的邊界

- **GitHub OIDC**：公開儲存庫已建立於 [`789jacobis/AWS_TodoList`](https://github.com/789jacobis/AWS_TodoList)。[實際 GitHub Actions 紀錄](https://github.com/789jacobis/AWS_TodoList/actions/runs/46436087817/job/141908365152) 顯示 `aud=sts.amazonaws.com`、`sub=repo:789jacobis@126335657/AWS_TodoList@1477944560:ref:refs/heads/main`。部署 Role 只信任此 `main` 分支的精確值。AWS 帳戶已有 `token.actions.githubusercontent.com` Provider，且受信任 audience 包含 `sts.amazonaws.com`；Foundation 改為唯讀查詢並檢查 audience，不建立或接管這個帳戶層級 Provider。若儲存庫更名、移轉或改 OIDC 模板，需重跑驗證並更新信任條件。
- **部署權限**：只可向本專題 ECR Repository 推送映像、註冊指定 task family、更新指定 ECS Service，以及把本專題兩個 Task Role 傳給 ECS。`ecr:GetAuthorizationToken` 與 `ecs:DescribeTaskDefinition` 因 API 權限模型使用 `Resource = "*"`；其餘資源盡量限到 ARN。M4 使用實際 GitHub Actions 後再核對是否需要調整動作權限。部署 Role **沒有 S3 Terraform state 權限**。
- **映像版本**：ECR 標籤不可覆寫，符合以 Commit SHA 固定映像的方向；M4 Workflow 重跑同一 Commit 時，須先判斷該標籤／digest 是否已存在，避免重複推送失敗。保留可回滾版本，清理舊映像前先核對引用關係。
- **ECS 權限**：Execution Role 掛 AWS 的 ECR／CloudWatch 基本政策，另外只可讀兩個指定 SSM Parameter ARN；Task Role 暫無應用程式 AWS API 權限。若之後選客戶管理 KMS key，須另設解密權限並重新估費。
- **SSM 機密**：Foundation 不建立 SecureString 值，只預留名稱和 IAM ARN。日後獲准建立資源時人工建立 Standard SecureString，將值留在 AWS；RDS 密碼與 Vikunja 密鑰不進 Terraform state。Runtime 已宣告以 ephemeral SSM 讀取密碼及 RDS write-only 欄位，通過本機 `validate`；AWS 行為仍待實測，詳見[步驟 3](M3_STEP3_RUNTIME.md)。
- **State 權限**：Bootstrap backend 的操作者必須先有 S3 bucket／state key／`.tflock` 所需權限。這個既有身分由操作者管理，不能靠 Foundation 自己尚未建立的 Role 取得初始 backend 權限。`terraform_remote_state` 讀取 output 也代表能讀取整份 Foundation state；只讓受信任的 Terraform 操作者使用。詳細權限與本機 Bootstrap state 備份順序見 [步驟 1 文件](M3_STEP1_TERRAFORM_LAYOUT.md)。
- **RDS 快照**：Foundation 只建 DB Subnet Group 和 DB SG，**不管理 DB Instance 或快照**。正式 DB 在 Runtime；唯一手動快照不得納入可整層 `destroy` 的 Runtime state。首次刪除 DB 前須完成隔離還原與資料檢查。

## 費用與停止點

本層沒有 ALB、Fargate Task、RDS Instance、NAT Gateway、Interface VPC Endpoint 或 ACM 憑證。VPC、Subnet、路由、SG、IAM 和空的 ECS Cluster 通常沒有這些運行資源的小時計費；ECR 映像儲存與 S3 state 儲存／請求仍可能計費。沒有 `plan` 前，不能把這份清單當成實際帳單或保證不會有費用。

本機使用 Terraform 1.17.1 與 AWS Provider 6.74.0，`infra/bootstrap`、`infra/foundation` 的 `fmt -check` 與 `validate` 已通過；`git diff --check` 通過。2026-11-30 已**唯讀查詢** AWS 帳戶既有 OIDC Provider，並從 GitHub Actions 核對實際 claim。**沒有執行 `plan`／`apply` 或建立任何 AWS 資源。** 下一個停止點是檢視檔案用途、資源清單與 Bootstrap 權限，再決定是否開始 `plan` 或 `apply`。

## 技術依據

- [GitHub OIDC 對 AWS 的信任條件與 immutable subject](https://docs.github.com/en/actions/how-tos/secure-your-work/security-harden-deployments/oidc-in-aws)
- [AWS ECS Execution Role 與 SSM 權限](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/task_execution_IAM_role.html)
- [AWS ECR push 所需 IAM 權限](https://docs.aws.amazon.com/AmazonECR/latest/userguide/image-push-iam.html)
- [Terraform AWS Provider 的 Security Group 獨立規則](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/vpc_security_group_ingress_rule)
- [Terraform S3 backend 的 IAM 與 lockfile 權限](https://developer.hashicorp.com/terraform/language/backend/s3)
