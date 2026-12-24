# M3 部署、驗證與清理操作手冊（待執行）

> **版本說明。** 第二階段歷史草案。進入選做遷移前，須先依新計畫核對共用資源與 state 歸屬，再更新部署及資料遷移步驟。 [EC2 優先專題計畫](PROJECT_PLAN.md)

> 更新：2026-12-06。本文是未來操作順序與審查門檻，**不是部署紀錄**。撰寫本文時未執行 `terraform plan`／`apply`、未建立 AWS 資源。任何有 AWS 寫入效果的步驟，都須在實際執行前另行確認當時的帳戶、費用、計畫與清理範圍。

## 1. 目前位置與完成條件

本專題把既有的 Vikunja 任務管理網站部署到東京 `ap-northeast-1`：瀏覽器經 HTTPS 進入 ALB，再到單一 ECS Fargate Task；Task 讀寫位於 Private Subnet 的 Single-AZ PostgreSQL RDS。Terraform 分成三個獨立 root：`bootstrap` 建 S3 state bucket、`foundation` 建保留的網路／IAM／ECR、`runtime` 建展示期間的 ALB／Task／RDS。兩組子網路分布在兩個 AZ，是 ALB 與 DB Subnet Group 的配置要求；一個 Task 和一個 Single-AZ DB **沒有**跨 AZ 備援。沒有 NAT Gateway 或 Interface VPC Endpoint。

現在只有本機 Terraform 宣告及 `fmt`／`validate` 通過；Dynu 名稱 `aws-todolist-789jacobis.ddnsfree.com` 已建立，一般與底線開頭的 CNAME 曾公開解析成功，兩筆測試 CNAME 現已停用。尚無真正的 ACM 憑證、ECR 映像、SSM 機密或 AWS 專題資源。詳見[部署前檢查](M3_PREFLIGHT_CHECK.md)。

M3 只有在實際通過 HTTPS、ALB→Task→RDS、Task 直接存取阻擋、會員／任務持久化，以及首次關站前的隔離快照還原門檻後，才可標為完成。各步要保留**去識別化**的截圖、指令結果或測試紀錄；不得公開金鑰、密碼、Terraform state、完整 plan 或帳號資訊。

## 2. 所有 AWS 操作的共同停止點

| 檢查 | 應有結果 | 未通過時 |
|---|---|---|
| 帳戶與區域 | `aws sts get-caller-identity` 指向預期帳戶；CLI／Console 都選東京 | 停止，不跨帳戶或跨 Region 建立 |
| 費用 | 再看 AWS Billing 贈送額度、預算提醒和東京當期價格；記錄預計在線時數 | 費用不明時先停止 |
| 工作樹與輸入 | 程式碼版本固定；本機 `terraform.tfvars`、state 與 plan 均不提交；沒有明文密碼 | 先修正輸入及版本紀錄 |
| Terraform 計畫 | 每個 root 各自審查新增／修改／刪除清單，與下節資源範圍一致 | 發現計畫外資源、替換 RDS、刪除 state 或放寬 SG 就停止 |
| 公開入口 | 真正的 ACM 憑證為 `ISSUED`，瀏覽器確認 HTTPS 憑證有效後才使用登入／註冊 | 不以 HTTP 或無效憑證進行帳號操作 |

以下命令**僅是將來執行的範本，本次沒有執行**。在專案根目錄 PowerShell 使用專案固定的 Terraform 1.17.1；`terraform.tfvars` 和 `*.tfplan` 已由 `.gitignore` 排除，但仍須當作敏感本機檔案保護。`plan` 不會直接建立資源，仍會讀取 AWS 資訊；`apply` 才會寫入 AWS。使用保存的 plan 時，先 `show` 核對，且不要在檢視後修改輸入或程式碼。

```powershell
$tf = '.\.tools\terraform-1.17.1\terraform.exe'
aws sts get-caller-identity
```

## 3. Bootstrap：建立 Terraform state bucket

**先決條件：** 選定全球唯一、全小寫的 S3 bucket 名稱；Terraform 操作者有建立 S3 bucket、版本控制、加密、公開存取封鎖與 bucket policy 的權限。`infra/bootstrap/terraform.tfvars.example` 只含占位值，需複製成未提交的 `terraform.tfvars` 並填入真實 bucket 名稱。Bootstrap 使用**本機 state**，不能把它放進自己建立的 bucket。對照[分層說明](M3_STEP1_TERRAFORM_LAYOUT.md)及[Bootstrap 程式](../infra/bootstrap/main.tf)。

```powershell
Copy-Item infra/bootstrap/terraform.tfvars.example infra/bootstrap/terraform.tfvars
# 編輯 infra/bootstrap/terraform.tfvars，填入預先選定的唯一 bucket 名稱。
& $tf -chdir=infra/bootstrap init
& $tf -chdir=infra/bootstrap fmt -check
& $tf -chdir=infra/bootstrap validate
& $tf -chdir=infra/bootstrap plan -out=bootstrap.tfplan
& $tf -chdir=infra/bootstrap show bootstrap.tfplan
# 僅在審查確認後：& $tf -chdir=infra/bootstrap apply bootstrap.tfplan
```

計畫應只包含 S3 bucket、版本控制、AES256 加密、四項 Block Public Access 與拒絕非 TLS 的 bucket policy。建立後確認版本控制與封鎖公開存取已生效，並將 `infra/bootstrap/terraform.tfstate` **備份到專案與 Git 以外、受權限／磁碟加密保護的位置**；核對檔案雜湊並演練從備份在隔離目錄讀取。往後每次修改 Bootstrap 都更新備份。Bucket 設有 `prevent_destroy` 與 `force_destroy=false`，展示關站時保留。

**下一步條件：** bucket 可由指定操作者讀寫 state key，Foundation／Runtime 各自的 `.tflock` 可建立與刪除；GitHub 部署 Role 不應有 state 存取權。不要把 AWS 長期金鑰寫進 `-backend-config`、tfvars 或程式庫。

## 4. Foundation：建立保留層

複製 `infra/foundation/terraform.tfvars.example` 成本機 tfvars。範例中的 GitHub OIDC `sub` 已於 2026-11-30 核對；若儲存庫改名、轉移或 OIDC subject 模板變動，須重新核對精確 `aud`／`sub` 後再計畫。`$stateBucket` 必須與 Bootstrap 實際 bucket 相同；CLI 的身分需具備 S3 state 與 lockfile 權限。

```powershell
$stateBucket = '<實際 Bootstrap bucket 名稱>'
Copy-Item infra/foundation/terraform.tfvars.example infra/foundation/terraform.tfvars
& $tf -chdir=infra/foundation init -backend-config="bucket=$stateBucket"
& $tf -chdir=infra/foundation fmt -check
& $tf -chdir=infra/foundation validate
& $tf -chdir=infra/foundation plan -out=foundation.tfplan
& $tf -chdir=infra/foundation show foundation.tfplan
# 僅在審查確認後：& $tf -chdir=infra/foundation apply foundation.tfplan
```

預期為[Foundation 清單](M3_STEP2_FOUNDATION.md)所述的 VPC、兩個 AZ 各一個 Public／Private Subnet、IGW／路由、三個 SG、DB Subnet Group、ECR Repository、空 ECS Cluster、Task Roles 與 GitHub 部署 Role。既有 GitHub OIDC Provider 只查詢，不由本專題建立或接管。核對沒有 NAT Gateway、Interface Endpoint、ALB、RDS Instance 或執行中的 Task。確認 Task SG 僅收 ALB SG 的 TCP 3456，DB SG 僅收 Task SG 的 TCP 5432；ECR 標籤不可覆寫。保留 Foundation state，不在每次關站時 `destroy`。

## 5. Runtime 前置條件：HTTPS、機密與映像

下列三項都未完成；**任何一項缺少，Runtime 的真實 plan 就可能失敗或不應繼續**。

### 5.1 ACM 憑證與 Dynu

1. 在東京 ACM 申請 **Amazon 核發的公有憑證**，完整名稱只填 `app.aws-todolist-789jacobis.ddnsfree.com`，選 DNS 驗證。Runtime 的唯讀資料來源只接受此名稱、`AMAZON_ISSUED`、`ISSUED` 的憑證。
2. ACM 顯示真正的 CNAME **名稱與目標**後，在 Dynu 的 `aws-todolist-789jacobis.ddnsfree.com` 之下新增對應記錄。完整比對 Dynu 寫入後顯示的名稱，避免重複接上區域後綴。先前停用的 `_acm-probe.app` 只是一筆示範記錄，不能拿來驗證憑證。
3. 從公開 DNS 查詢真正的 CNAME，再看 ACM 狀態變為 `ISSUED`。**驗證記錄要保留啟用**，供後續憑證續期。若 Dynu 免費記錄額度不足，先核對並清理純測試記錄；不要刪除實際驗證記錄。
4. 此時尚無 ALB DNS 名稱；`app.` 的正式 CNAME 要等 Runtime 建立 ALB 後才改指其輸出並啟用。此前不要公開登入或註冊。

### 5.2 SSM 機密

在東京 Systems Manager Parameter Store **人工**建立以下兩筆，Tier 選 `Standard`、Type 選 `SecureString`，使用預設 AWS managed key；兩值各自產生且保存在個人安全的密碼管理器。不要在 shell 命令列、tfvars、Git 或截圖中輸入／顯示值。

| 名稱 | 用途 | Terraform／ECS 如何使用 |
|---|---|---|
| `/aws-todolist/demo/db-password` | 新 RDS 的 `vikunja` 使用者密碼 | Runtime ephemeral 讀取並送入 RDS `password_wo`；Task 從 SSM 注入 |
| `/aws-todolist/demo/vikunja-secret` | Vikunja 應用密鑰 | Task 從 SSM 注入；不進 Terraform state |

建立後只核對名稱、Region、類型、Tier 與 ARN。`password_wo_version` 目前固定為 `1`；日後更換 DB 密碼必須另行規劃 RDS、SSM 與 Task 的同步更新，不能只改 SSM 值。從快照還原時也須確認快照內的 DB 密碼與保留的 SSM 值一致。

### 5.3 首版 ECR 映像

Foundation 的 ECR Repository 須先存在。從已固定的專案 Commit 建置 `linux/amd64` 映像，完成本機功能測試與**人工安全掃描**後才推送，記下不可變的完整 `sha256:` digest。M3 的 [Trivy 掃描規則與本機結果](M3_IMAGE_SCAN.md)已記錄；M4 再將門檻自動化。映像存在不等於掃描通過，且每次推送前都要重掃當次映像。下列只是未來推送命令範本，本次沒有執行 AWS 指令。

```powershell
$repoUrl = (& $tf -chdir=infra/foundation output -raw ecr_repository_url).Trim()
$registry = $repoUrl.Split('/')[0]
$commit = (git rev-parse HEAD).Trim()
$imageRef = "${repoUrl}:$commit"
docker build --platform linux/amd64 --build-arg "RELEASE_VERSION=local-$commit" -t $imageRef app
# 在此依 M3_IMAGE_SCAN.md 對 $imageRef 完成完整報告與 HIGH／CRITICAL 可修補漏洞門檻，並記錄結果。
aws ecr get-login-password --region ap-northeast-1 | docker login --username AWS --password-stdin $registry
# 僅在掃描通過後：docker push $imageRef
# 推送後：aws ecr describe-images --region ap-northeast-1 --repository-name aws-todolist-demo/vikunja --image-ids "imageTag=$commit" --query 'imageDetails[0].imageDigest' --output text
```

## 6. Runtime：建立展示環境

從 `infra/runtime/terraform.tfvars.example` 建立本機 tfvars，填入 `$stateBucket`、`app.aws-todolist-789jacobis.ddnsfree.com`、上節已掃描映像的完整 digest、當時東京可訂購的 PostgreSQL 17 minor version。首次全新 DB 的 `restore_snapshot_identifier = null`；重新開站才填**已驗證**的手動快照識別碼。Runtime 會讀取整份 Foundation state，操作者須有權限。

```powershell
Copy-Item infra/runtime/terraform.tfvars.example infra/runtime/terraform.tfvars
# 編輯 infra/runtime/terraform.tfvars；使用已核對的實際值。
& $tf -chdir=infra/runtime init -backend-config="bucket=$stateBucket"
& $tf -chdir=infra/runtime fmt -check
& $tf -chdir=infra/runtime validate
& $tf -chdir=infra/runtime plan -out=runtime.tfplan
& $tf -chdir=infra/runtime show runtime.tfplan
# 僅在審查確認後：& $tf -chdir=infra/runtime apply runtime.tfplan
```

首次計畫應與[Runtime 清單](M3_STEP3_RUNTIME.md)一致：ALB、Target Group、80／443 Listener、Single-AZ 私有 RDS、CloudWatch Log Group、ECS Task Definition、單一 ECS Service。RDS 預設 `deletion_protection=true`，Service 預設一個 Task、關閉自行註冊。首次建立沒有前一個成功版本，ECS circuit breaker **不能**證明回滾已通過。若 `plan` 會建立 NAT／Endpoint、公開 RDS、把機密值寫入一般 state，或修改現有非專題資源，停止。

成功後讀取 `alb_dns_name`，把 Dynu 停用的 `app.` CNAME 從 `example.com` 更新為該 ALB DNS 名稱並啟用；不要把主區域的測試 A 記錄當作網站入口。等待公開 DNS 解析到新目標，然後在瀏覽器確認 `https://app.aws-todolist-789jacobis.ddnsfree.com/` 的憑證有效。只有這項通過，才繼續帳號操作。

**運行驗收：** 看 ECS Service 穩定、Target Group `/health` 健康、Task 能拉映像／讀 SSM／寫 CloudWatch Logs；由 HTTPS 存取網站，HTTP 80 轉到 HTTPS。從網路規則與實測確認 Task 的 Public IP 無法直接連 TCP 3456，RDS 沒有 Public Access 且僅 Task SG 可連 5432。保存截圖時遮蔽帳號與機密。

**第一位會員：** 空資料庫且註冊預設關閉，無法自行建立首位使用者。HTTPS 驗證後，以受控的 ECS Task Definition 新修訂暫時把 `VIKUNJA_SERVICE_ENABLEREGISTRATION` 設為 `true`，更新 Service，等待新 Task 健康；短暫建立一位會員並測試任務 CRUD，再部署 `false` 的新修訂，確認陌生人不能註冊、既有會員仍可登入。M4 正式 CI/CD 尚未建立時，可用 ECS Console 手動註冊／更新修訂並記下前後 revision；操作前先把此步驟細化成可逐項核對的畫面／命令。由於 Terraform Service 設定 `ignore_changes=[task_definition]`，單改 Terraform 的環境變數**不會**切換已運行的版本。

## 7. 版本與資料驗證

- 固定 Commit SHA、ECR digest、ECS Task Definition revision 和 Service 當前 revision；更新映像後驗證網站顯示新版本，會員和任務資料仍在 RDS。
- M4 建立 GitHub Actions 後，先讓 Actions 成功部署 v2，再執行一次 Runtime plan／apply；確認 ECS Service **沒有**被 Terraform 指回最初 Task Definition。`ignore_changes` 只是設計，尚未完成這項 AWS 實測。
- M5 才建立 CloudWatch Alarm／SNS 並做可重現告警、健康檢查失敗與回滾。Runtime 現階段只有 Log Group，不能把日誌收集當作告警完成。

## 8. 展示後清理與下次開站

### 首次刪除 RDS 前：不可省略的還原門檻

1. 停止應用寫入；建立**手動** RDS 快照，等到 `Available`，記錄來源 DB、時間和識別碼。快照不放進 Runtime state。
2. 以**不同 DB 識別碼**從該快照還原第二個隔離 DB；核對其 Private Subnet／SG、Endpoint、DB 密碼，以及會員與任務資料。驗證應用切換到新 Endpoint 後可以讀取資料。這段期間兩個 DB 同時計費。
3. 核對正式 DB 的 Runtime state、隔離 DB 的獨立管理記錄／state 與 AWS 實際資源一致。**目前尚未有隔離還原專用的 Terraform root 或已實測的手動導入程序；此缺口完成前，不得第一次刪除原 DB。**
4. 清理隔離 DB 後，再核對原 DB 是否有新寫入。有新資料時重新製作並驗證最新快照；任何檢查失敗就保留原 DB，接受暫時計費並修正。

### 正式關站

在上述門檻通過、且本次最新快照可用後，單獨把 Runtime RDS 的 `deletion_protection` 改為 `false`，審查**這一項修改**的 plan／apply；再產生 `plan -destroy` 並逐項核對只刪 Runtime 預期資源。`skip_final_snapshot=true` 不會替你產生最後備份。確認刪除計畫沒有快照、Foundation 或 Bootstrap，才執行。清理後核對 ALB、Service／Task、RDS、公開 IPv4 與隔離 DB 均不存在；保留 S3 state、Foundation、必要 ECR 映像、SSM 參數、手動快照和 Dynu 名稱。恢復程式碼的 `deletion_protection=true`，供下次部署。

### 下次開站

確認最新已驗證快照、保留的兩個 SSM 值及 ECR digest。在 Runtime tfvars 設定 `restore_snapshot_identifier`，以審查過的 plan 建立新的 DB 與 Runtime；記錄新 RDS Endpoint。重建 ALB 後更新 Dynu `app.` CNAME，等 HTTPS 恢復，再測試舊會員／任務資料與新的程式版本。快照還原會建立**新的** DB Instance，不能把已刪除的舊 Endpoint 當作仍有效。以上關站與還原仍屬待 AWS 實測的人工程序，並非已完成的自動化功能。

## 9. 實際執行時的證據表

| 階段 | 至少留下的證據 | 目前狀態 |
|---|---|---|
| Bootstrap | plan 審查摘要、bucket 安全設定、本機 state 備份與還原核對 | 未開始 |
| Foundation | plan 審查摘要、兩 AZ／四 Subnet、SG、ECR、OIDC Role | 未開始 |
| HTTPS 前置 | 真正 ACM CNAME 的公開解析、`ISSUED` 狀態 | Dynu 格式測試完成；ACM 未開始 |
| 映像與機密 | 本機測試／掃描結果、ECR digest、SSM 名稱與類型（不含值） | 自訂映像本機建置、啟動及人工掃描完成；ECR／SSM 未開始 |
| Runtime | plan 審查摘要、健康目標、有效 HTTPS、Task／RDS 網路阻擋測試 | 未開始 |
| 會員與資料 | 註冊開關前後、登入／任務 CRUD、更新容器後資料保留 | AWS 未開始 |
| 清理與還原 | 手動快照、隔離還原、Endpoint／state 核對、清理後資源清單 | 程序待補並實測 |

## 參考

- [Terraform plan 與保存的計畫](https://developer.hashicorp.com/terraform/cli/commands/plan)、[S3 backend 與 lockfile 權限](https://developer.hashicorp.com/terraform/language/backend/s3)
- [ACM DNS 驗證](https://docs.aws.amazon.com/acm/latest/userguide/dns-validation.html)、[ALB HTTPS 憑證](https://docs.aws.amazon.com/elasticloadbalancing/latest/application/https-listener-certificates.html)
- [Parameter Store 建立 SecureString](https://docs.aws.amazon.com/systems-manager/latest/userguide/parameter-create-console.html)、[ECR 推送映像](https://docs.aws.amazon.com/AmazonECR/latest/userguide/docker-push-ecr-image.html)
- [RDS 手動快照與還原](https://docs.aws.amazon.com/AmazonRDS/latest/gettingstartedguide/managing-backup-restore.html)、[RDS 刪除保護與快照](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_DeleteInstance.html)
