# AWS 專題架構與流程圖

## 第一階段必做：EC2 經典架構

[預覽 PNG](classic_ec2.png) · [可編輯 SVG](classic_ec2.svg) · [專題計畫與 State 歸屬](../docs/PROJECT_PLAN.md) · [九項維運驗收](../docs/CLASSIC_ACCEPTANCE.md)

圖示從瀏覽器到 Caddy、Vikunja、PostgreSQL 的請求路徑。M3.5 已驗證 HTTPS、EBS 掛載與首次人工發布。圖中的自動發布、私有 S3 備份與監控屬於後續里程碑。目標是 2027 年 1 月 23 日前完成 A1～A9。[首次上線實測](../docs/M3_EC2_TERRAFORM.md#m35-首次上線與停機驗證)

## 第二階段選做：既有 ECS／RDS／ALB 設計

以下五張圖保留原進階架構基線。圖 01 是服務協作，圖 02～04 說明網路、交付與維運，圖 05 是進階環境的按需開關站。實作前需重新審查 state 歸屬和 EC2 資料遷移方式。

| 圖 | 用途 | 可編輯向量檔 | 預覽圖 |
|---|---|---|---|
| 01 從瀏覽器到 AWS 服務協作 | 使用者請求、Task 啟動與運行、部署身分、Terraform 管理之間的完整關係 | [SVG](01_end_to_end.svg) | [PNG](01_end_to_end.png) |
| 02 網路位置與安全規則 | AZ-A／AZ-B 各自的 Public／Private Subnet、單一跨 AZ ALB、單一 Task、Single-AZ RDS、SG 與 Task 出站 | [SVG](02_network.svg) | [PNG](02_network.png) |
| 03 CI/CD 與 IAM 權限 | PR 必過檢查和合併限制、正式映像掃描、ECR／ECS 部署、GitHub OIDC、STS 與兩種 IAM Role | [SVG](03_delivery_identity.svg) | [PNG](03_delivery_identity.png) |
| 04 Terraform、監控與故障復原 | Terraform 管理 AWS 與讀寫 S3 state 的不同路徑、指標／日誌告警來源、SNS 通知與部署後回滾 | [SVG](04_operations_iac.svg) | [PNG](04_operations_iac.png) |
| 05 按需開站與資料保留 | 保留的基礎與版本、快照還原後新 Endpoint／state 核對、按需部署、首次刪除前還原演練 | [SVG](05_on_demand_lifecycle.svg) | [PNG](05_on_demand_lifecycle.png) |

### 第二階段基線備註

- 圖 01–04 描述網站**上線時**的架構與操作。ALB 與 ECS Fargate 使用 Public Subnet，Task 指派 Public IP；RDS 在 Private Subnet 且不公開。目前方案沒有 NAT Gateway 或 Interface VPC Endpoint。
- 圖 02 將瀏覽器畫在 VPC 外、IGW 畫在 VPC 邊界。AZ-A 與 AZ-B 各有 Public／Private Subnet，單一 ALB 橫跨兩個 Public Subnet。Task 和 Single-AZ RDS 各只有一份，圖中放在 AZ-A 作示意，各自的 AZ 以部署結果為準。
- SG 是附加於 ALB、Task 網路介面與 RDS 的規則，不是子網中的獨立設備。Task 應用埠只接受 ALB SG；RDS 的 PostgreSQL 埠只接受 Task SG。
- 圖 03 的 PR 必過檢查限制合併；合併後對實際準備部署的映像掃描，通過才推送與部署。圖 04 的 ECS 回滾在**部署後**發生，而且要先有一個成功完成的版本。
- 圖 04 說明 Terraform 的管理範圍與監控流程。Bootstrap 建立 S3 bucket 並在本機保存自己的 state，Foundation 與 Runtime 在 S3 分開保存 state。人員建立兩筆 SSM SecureString，Terraform 和 ECS 依各自用途引用。CloudWatch 告警與 SNS 排在 M5。若要對日誌錯誤告警，先用 Metric Filter 轉成指標。ALB／ECS 指標可直接用於告警。
- 圖 05 記錄進階展示的個人費用策略。第一次刪除原 RDS 前要實測快照還原、更新 Endpoint、核對 Terraform state 及舊資料。第一階段使用 EC2 和 EBS 的保留流程，見 [展示環境方案](../docs/AWS_DEMO_RESOURCE_PLAN.md)。
- 註冊功能保留；AWS 展示環境平時關閉自行註冊，驗收時在 HTTPS 可用的前提下短暫開啟，測完再次關閉。

圖面由 [generate.py](generate.py) 產生 SVG，再用 [render_png.js](render_png.js) 產生 PNG。只重繪第一階段預覽可指定 `node diagrams/render_png.js classic_ec2.svg`。更新後核對預覽與[專題計畫](../docs/PROJECT_PLAN.md)。
