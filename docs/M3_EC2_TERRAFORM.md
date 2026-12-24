# M3 經典架構 Terraform 本機準備

第一階段的最小 EC2、EBS 和網路宣告已用 Terraform 1.17.1 和 AWS Provider 6.74.0 完成本機檢查。完成後另做 AWS 唯讀核對及 Plan 預覽，目前尚未執行 Apply 或建立專題 AWS 資源。

## 各層管理的資源

| Terraform root | State 位置 | 本次涵蓋的資源 |
|---|---|---|
| `infra/bootstrap`（既有） | 本機 State | Terraform State 用的 S3 bucket、版本控制、加密、封鎖公開存取和強制 TLS 政策。 |
| `infra/shared` | `aws-todolist/shared.tfstate` | VPC `10.42.0.0/16`、一個公有子網 `10.42.0.0/24`、Internet Gateway、公有路由表、IPv4 預設路由及子網與路由表的關聯。 |
| `infra/classic-data` | `aws-todolist/classic/data.tfstate` | 一顆獨立的 20 GiB 加密 gp3 EBS 資料碟。沿用公有子網的 AZ，並用 `prevent_destroy` 保護已由本層管理的資料卷。 |
| `infra/classic-runtime` | `aws-todolist/classic/runtime.tfstate` | 一台 EC2、隨 EC2 終止清除的 16 GiB 加密 gp3 系統碟、Security Group 與規則、SSM 的 IAM Role／Policy／Instance Profile，以及將資料 EBS 掛接到 EC2 的 AWS 關係。 |

新三層共用 Bootstrap 的 S3 bucket，各層用不同的 State key 和各自的 S3 鎖檔。部署人員依序把 Shared 的 `classic_public_subnet_id` 傳給 Data 和 Runtime，再把 Data 的 `data_volume_id` 傳給 Runtime。兩層透過唯讀 AWS 資料來源核對資源 ID 和專題標籤。Runtime 只管理掛接關係，因此替換 EC2 時可保留原資料碟。既有 `infra/foundation` 與 `infra/runtime` 仍是第二階段基線，第二階段實作前須調整為引用 Shared 持有的共用資源。[Terraform S3 Backend](https://developer.hashicorp.com/terraform/language/backend/s3)

## 主要檔案和設計

| 檔案 | 用途 |
|---|---|
| [shared/network.tf](../infra/shared/network.tf) | 建立公有路網。子網預設不替所有主機分配公有 IPv4，由 Runtime 的 EC2 個別要求。 |
| [classic-data/volume.tf](../infra/classic-data/volume.tf) | 建立獨立加密資料碟，從共用子網讀取 AZ。 |
| [classic-runtime/references.tf](../infra/classic-runtime/references.tf) | 唯讀查詢共用子網、資料碟及指定的 Amazon Linux 2023 x86_64 AMI。AMI ID 固定於部署前審查的版本。 |
| [classic-runtime/instance.tf](../infra/classic-runtime/instance.tf) | 建立 `t3.small`，使用 Standard CPU 點數模式、動態公有 IPv4、加密系統碟和 IMDSv2。規劃時核對資料碟加密及 AZ 一致。 |
| [classic-runtime/network.tf](../infra/classic-runtime/network.tf) | 公開入站只允許 TCP 80／443，出站允許 TCP 80／443。管理走 SSM，未開放 SSH、Vikunja 或 PostgreSQL 的內部埠。 |
| [classic-runtime/iam.tf](../infra/classic-runtime/iam.tf) | 配置 EC2 使用 Session Manager 所需的最小角色權限。操作者須另具開啟 Session 的權限。後續再新增限定用途的機密、映像、備份與監控權限。[AWS Session Manager 自訂角色](https://docs.aws.amazon.com/systems-manager/latest/userguide/getting-started-create-iam-instance-profile.html) |

每層的 `versions.tf` 宣告東京 Region、State 位置和 AWS 帳戶限制。實際帳戶及資源 ID 填入本機的 `terraform.tfvars`，範例只放佔位值。

### 掛接與掛載分開驗收

`aws_volume_attachment` 讓 AWS 將資料碟掛接給 EC2。主機準備時須以 EBS volume ID 辨識裝置，確認檔案系統後以 UUID 掛到 `/srv/aws-todolist`。Terraform 指定的 `/dev/sdf` 是 AWS 掛接名稱，Linux 上可能顯示為 NVMe 裝置。Docker 安裝、資料碟格式化與掛載、透過 [start.sh](../deploy/ec2/start.sh) 啟動 Compose 都屬於下一步。替換 EC2 前先停寫、乾淨關閉資料庫並卸載。解除 AWS 掛接時會停止 EC2，不會強制卸離。[AWS EBS 裝置辨識](https://docs.aws.amazon.com/ebs/latest/userguide/identify-nvme-ebs-device.html)

## 本機驗證及後續

- 三層均用本機 Provider 快取執行 `init -backend=false`、`fmt -check` 及 `validate`。
- 三組本機模擬 Plan 通過。同 AZ 的加密資料碟可掛接，跨 AZ 或未加密的資料碟會被拒絕。也檢查了公開入站只有 80／443、IMDSv2 必須使用 token、解除掛接前會停止 EC2。
- 後續 Shared 加入 ECR 和預算、Data 加入備份 S3、Runtime 加入部署權限與監控告警。[完整資源歸屬](PROJECT_PLAN.md) · [正式驗收標準](CLASSIC_ACCEPTANCE.md)

## M3.3 AWS 唯讀核對與 Plan 預覽

已核對部署帳戶、東京區的可用區和 AWS 官方 Amazon Linux 2023 x86_64 映像。三個可用區均列有 `t3.small`，本次採用 `ap-northeast-1a`。未查到本專題的 State bucket 或既有的經典架構資源。

| 層級 | 預覽方式 | 預計新增 |
|---|---|---:|
| Bootstrap | 以 AWS Provider 在隔離工作目錄預覽，使用空白本機 State | 5 |
| Shared | 以 AWS Provider 在隔離工作目錄預覽，使用空白本機 State | 6 |
| Classic Data | 用模擬的子網 ID 做 Plan | 1 |
| Classic Runtime | 用模擬的子網和資料碟 ID 做 Plan | 10 |

四份結果均為 0 項修改、0 項刪除。正式 Shared Plan 需在 State bucket 建立後執行，Data 需要真實子網 ID，Runtime 還需要真實 EBS ID。目前停在 M3.4 的 Bootstrap Plan 審查與部署授權。[M3 完整步驟](PROJECT_SCHEDULE.md#m3-六個步驟)
