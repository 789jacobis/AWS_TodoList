# M3 經典架構部署與驗證

第一階段使用 Terraform 1.17.1 和 AWS Provider 6.74.0 部署 Bootstrap、Shared、Classic Data 和 Classic Runtime。2026 年 12 月 28 日完成 M3.5 的主機準備、首次公網 HTTPS 驗證與停機。M3.6 的雲端登入及資料保留驗收待下次開站。

## 各層管理的資源

| Terraform root | State 位置 | 本次涵蓋的資源 |
|---|---|---|
| `infra/bootstrap`（既有） | 本機 State | Terraform State 用的 S3 bucket、版本控制、加密、封鎖公開存取和強制 TLS 政策。 |
| `infra/shared` | `aws-todolist/shared.tfstate` | VPC `10.42.0.0/16`、一個公有子網 `10.42.0.0/24`、Internet Gateway、公有路由及私有 ECR `aws-todolist/vikunja`。 |
| `infra/classic-data` | `aws-todolist/classic/data.tfstate` | 一顆獨立的 20 GiB 加密 gp3 EBS 資料碟。沿用公有子網的 AZ，並用 `prevent_destroy` 保護已由本層管理的資料卷。 |
| `infra/classic-runtime` | `aws-todolist/classic/runtime.tfstate` | EC2、16 GiB 加密 gp3 系統碟、Security Group、資料 EBS 掛接，以及操作主機、拉取映像和讀取指定機密的 IAM 權限。 |

新三層共用 Bootstrap 的 S3 bucket，各層用不同的 State key 和各自的 S3 鎖檔。部署人員依序把 Shared 的 `classic_public_subnet_id` 傳給 Data 和 Runtime，再把 Data 的 `data_volume_id` 傳給 Runtime。兩層透過唯讀 AWS 資料來源核對資源 ID 和專題標籤。Runtime 只管理掛接關係，因此替換 EC2 時可保留原資料碟。既有 `infra/foundation` 與 `infra/runtime` 仍是第二階段基線，第二階段實作前須調整為引用 Shared 持有的共用資源。[Terraform S3 Backend](https://developer.hashicorp.com/terraform/language/backend/s3)

## 主要檔案和設計

| 檔案 | 用途 |
|---|---|
| [shared/network.tf](../infra/shared/network.tf) | 建立公有路網。子網預設不替所有主機分配公有 IPv4，由 Runtime 的 EC2 個別要求。 |
| [shared/containers.tf](../infra/shared/containers.tf) | 建立使用 AES256 加密且標籤不可覆寫的私有 ECR。 |
| [classic-data/volume.tf](../infra/classic-data/volume.tf) | 建立獨立加密資料碟，從共用子網讀取 AZ。 |
| [classic-runtime/references.tf](../infra/classic-runtime/references.tf) | 唯讀查詢共用子網、資料碟、ECR 與指定的 Amazon Linux 2023 x86_64 AMI。 |
| [classic-runtime/instance.tf](../infra/classic-runtime/instance.tf) | 建立 `t3.small`，使用 Standard CPU 點數模式、動態公有 IPv4、加密系統碟和 IMDSv2。規劃時核對資料碟加密及 AZ 一致。 |
| [classic-runtime/network.tf](../infra/classic-runtime/network.tf) | 公開入站只允許 TCP 80／443，出站允許 TCP 80／443。管理走 SSM，未開放 SSH、Vikunja 或 PostgreSQL 的內部埠。 |
| [classic-runtime/iam.tf](../infra/classic-runtime/iam.tf) | 配置 Session Manager、指定 ECR 拉取及兩筆 SSM 機密讀取權限。操作者須另具開啟 Session 的權限。[AWS Session Manager 自訂角色](https://docs.aws.amazon.com/systems-manager/latest/userguide/getting-started-create-iam-instance-profile.html) |

每層的 `versions.tf` 宣告東京 Region、State 位置和 AWS 帳戶限制。實際帳戶及資源 ID 填入本機的 `terraform.tfvars`，範例只放佔位值。

### 掛接與掛載分開驗收

`aws_volume_attachment` 讓 AWS 將資料碟掛接給 EC2。主機端以 EBS volume ID 辨識 NVMe 裝置，再以檔案系統 UUID 掛到 `/srv/aws-todolist`。[start.sh](../deploy/ec2/start.sh) 在啟動 Compose 前核對掛載的 UUID 及資料目錄。替換 EC2 前先停寫、正常關閉資料庫並卸載。解除 AWS 掛接時會停止 EC2，避免強制卸離。[AWS EBS 裝置辨識](https://docs.aws.amazon.com/ebs/latest/userguide/identify-nvme-ebs-device.html)

## 本機驗證及後續

- 三層均用本機 Provider 快取執行 `init -backend=false`、`fmt -check` 及 `validate`。
- 三組本機模擬 Plan 通過。同 AZ 的加密資料碟可掛接，跨 AZ 或未加密的資料碟會被拒絕。也檢查了公開入站只有 80／443、IMDSv2 必須使用 token、解除掛接前會停止 EC2。
- 後續 Shared 加入預算、Classic Data 加入備份 S3、Classic Runtime 加入自動部署所需權限與監控告警。[完整資源歸屬](PROJECT_PLAN.md) · [正式驗收標準](CLASSIC_ACCEPTANCE.md)

## M3.3 AWS 唯讀核對與 Plan 預覽

已核對部署帳戶、東京區的可用區和 AWS 官方 Amazon Linux 2023 x86_64 映像。三個可用區均列有 `t3.small`，本次採用 `ap-northeast-1a`。當時未查到本專題的 State bucket 或既有的經典架構資源。

| 層級 | 預覽方式 | 預計新增 |
|---|---|---:|
| Bootstrap | 以 AWS Provider 在隔離工作目錄預覽，使用空白本機 State | 5 |
| Shared | 以 AWS Provider 在隔離工作目錄預覽，使用空白本機 State | 6 |
| Classic Data | 用模擬的子網 ID 做 Plan | 1 |
| Classic Runtime | 用模擬的子網和資料碟 ID 做 Plan | 10 |

四份結果均為 0 項修改、0 項刪除。[M3 完整步驟](PROJECT_SCHEDULE.md#m3-六個步驟)

## M3.4 Bootstrap 與 Shared Plan

2026 年 12 月 27 日重跑 Bootstrap Plan，確認只有 5 項新增後套用。從 AWS 核對 bucket 位於東京區、版本控制為 Enabled、預設加密為 AES256、四項公開存取封鎖全開、bucket policy 判定非公開且拒絕非 TLS 請求。Bootstrap State 存放本機，另留一份雜湊核對過的本機副本。

當時 Shared 已接上正式的 S3 backend 並完成 Plan。規劃新增 6 項，修改及刪除各 0 項，提交部署審查。

## M3.4 Shared 部署與 Data Plan

2026 年 12 月 27 日重跑 Shared Plan，逐項確認只有核准的 6 項新增後套用。從 AWS 查到 VPC `10.42.0.0/16` 和公有子網 `10.42.0.0/24`（`ap-northeast-1a`）均可用。已查驗子網與公有路由表的關聯，預設路由 `0.0.0.0/0` 有效並指向同一 VPC 的 Internet Gateway。VPC DNS 支援和 DNS 主機名稱均已啟用，子網不會自動分配公有 IPv4。Shared State 已寫入 S3，並從 AWS 核對加密與版本。

當時 Data 正式 Plan 使用 Shared 的真實子網查詢 AZ，預計在 `ap-northeast-1a` 新增 **1 顆 20 GiB 加密 gp3 EBS**，修改 0 項、刪除 0 項，提交部署審查。

## M3.4 Data 部署與 Runtime Plan

2026 年 12 月 27 日重跑 Data Plan，確認只新增一顆資料碟後套用。從 AWS 核對資料碟為 **20 GiB、gp3、已加密、狀態 available**，位於真實子網所在的 `ap-northeast-1a`，尚未掛接。Data State 已儲存在 S3，並查驗加密及版本。

當時 Runtime 正式 Plan 已讀取實際子網、資料碟和選定的 Amazon Linux 2023 AMI，預計新增 **10 項**。包含一台 `t3.small` EC2（16 GiB 加密系統碟、IMDSv2），掛接現有資料碟，Security Group 與四條 80／443 進出站規則，以及供 SSM 使用的 IAM Role、Policy 和 Instance Profile。修改及刪除各 0 項，提交部署審查。

## M3.4 Runtime 驗證與 M3.5 上線順序

2026 年 12 月 27 日重跑 Runtime Plan，核對只有 10 項新增後套用。AWS 查驗 EC2 在 Shared 子網及 `ap-northeast-1a` 運行，系統與執行個體的狀態檢查都通過，並要求 IMDSv2。Security Group 的 IPv4 進站和出站均只有 TCP 80／443。Session Manager 回報 `connected`，SSM Agent 回報 `Online`。原有的 20 GiB 加密 EBS 已掛接，AWS 設定確認主機終止時會保留這顆資料碟。Runtime State 已在 S3 驗證加密與版本。

M3.5 依序進行以下工作。

1. 經 SSM 進入 EC2，以 EBS ID 確認 Linux 內的資料碟裝置。確認是空白磁碟才初始化，然後以檔案系統 UUID 持久掛載至 `/srv/aws-todolist`，建立 PostgreSQL、Caddy 資料與設定目錄。
2. 安裝 Docker 和 Compose，準備加密的 SSM 機密以及 ECR 和限定拉取權限。上傳已掃描的 Vikunja 映像，並確認要部署的映像 digest。
3. 將 Dynu DNS 指向目前的 EC2 公有 IPv4，透過 [start.sh](../deploy/ec2/start.sh) 驗證掛載後再啟動 Compose。確認 Caddy 簽發受信任的憑證、公網 HTTPS 和網站健康端點，之後進入 M3.6 的登入、任務與重啟驗證。

## M3.5 資料碟查驗

第一次透過 SSM 登入，依 NVMe 序號確認 20 GiB 資料碟與系統碟分開。未辨識到分割表或檔案系統簽章，但抽查讀到非零位元組，因此先暫停初始化。

後續在 CloudTrail 核對新建及掛接事件，建立時沒有來源快照。直接讀取與一般讀取一致，CloudWatch 查驗時段內的 24 筆寫入樣本均為零，Linux 當時的寫入計數也是零。AWS 定義的邏輯空白磁碟可以呈現全零或偽隨機資料，因此非零位元組本身不是故障判據。[AWS EBS 資料安全說明](https://docs.aws.amazon.com/ebs/latest/userguide/EBSFeatures.html#data-security)

2026 年 12 月 28 日，重新核對磁碟 ID、20 GiB 容量、未掛載、無簽章、直接讀取正常及 EBS 健康狀態 `ok`。通過後沿用原碟建立 XFS，使用 UUID 寫入 `/etc/fstab`。另一次開機實測確認 `/srv/aws-todolist` 自動掛載同一顆資料碟。

## M3.5 首次上線與停機驗證

2026 年 12 月 28 日，完成下列實測。公開紀錄保留驗收結果與映像 digest，原始環境和操作紀錄留存本機。

| 項目 | 實測結果 |
|---|---|
| 主機及資料目錄 | Docker Engine 25.0.18 與 Compose v5.8.1 成功執行臨時容器。`postgres`、`caddy-data`、`caddy-config` 均建立於已驗證的資料碟。 |
| ECR 與權限 | Shared Plan 只新增私有 ECR，Classic Runtime Plan 只新增 EC2 的應用權限。實例角色成功按 digest 拉取 [通過掃描的映像](M3_IMAGE_SCAN.md#m35-ec2-首次發布掃描)。 |
| SSM 機密 | `/todolist/classic/db-password` 與 `/todolist/classic/vikunja-secret` 已建立為 Standard SecureString。實例角色成功解密兩筆參數，Terraform 只管理讀取權限。 |
| 服務啟動 | PostgreSQL 和 Vikunja 均為 `healthy`，Caddy 運行。已核對所啟動的 Vikunja 對應同一份 ECR 映像。 |
| 公網驗證 | Dynu 正確解析到當時的 EC2 公有 IPv4。外部用戶端驗證 Let’s Encrypt 憑證、TLS 1.3、HTTP `308` 轉 HTTPS，首頁與 `/health` 回傳 `200`。健康端點回應 `OK`。 |
| 註冊政策 | `/api/v1/info` 顯示自行註冊停用，未登入呼叫註冊端點回傳 `404`。 |
| 關站 | 依序停止 Caddy、Vikunja、PostgreSQL，確認資料庫正常關閉，EC2 進入 `stopped`。兩顆 EBS 仍掛接，ECR 映像與兩筆機密仍在，Dynu 已指回保留測試位址。 |

下次開站先核對 EBS 自動掛載與新公有 IPv4，再更新 Dynu，以相同映像恢復服務並重驗 HTTPS。M3.6 實測登入、建立任務，以及重啟後原任務與憑證是否保留。[進度與排程](PROJECT_SCHEDULE.md#m3-六個步驟)
