# AWS 展示環境成本與資源保留

本文件以東京 `ap-northeast-1`、每月約 20 小時展示的第一階段為準。估算為稅前美元，未扣贈送額度。2026 年 12 月已依實際部署規格及 AWS 官方單價核對，實際費用以 AWS Billing 為準。

## 第一階段試算

| 計費項目 | 假設或單價 |
|---|---|
| EC2 | Linux x86 `t3.small` 按需，約 US$0.0272／小時 |
| 公有 IPv4 | 開機期間 1 個動態位址，US$0.005／小時 |
| EBS | 加密 gp3 系統碟 16 GiB、資料碟 20 GiB，共 36 GiB 保留整月，US$0.096／GiB 月，約 US$3.46／月 |

| 每月上線時間 | EC2＋IPv4＋EBS 基礎小計 | 既有進階方案基礎小計 |
|---|---:|---:|
| 20 小時 | US$4.10 | 約 US$1.70 |
| 80 小時 | US$6.03 | 約 US$6.70 |
| 730 小時 | US$26.96 | 約 US$61 |

進階試算為既有單一 Fargate Task、Single-AZ RDS 與 ALB 方案，依 [進階架構前置核對](M3_PREFLIGHT_CHECK.md) 的單價，假設僅在使用時建立運行資源。兩側另計 S3／EBS 或 RDS 快照、ECR、CloudWatch、SNS、流量與可能的 CPU credits；進階另計 ALB 用量費、切換並行費。若進階架構未實作，其欄位是比較用預估。以 EC2 每月 20 小時計，三個月基礎小計約 US$12.30。

若使用 Elastic IP，關站期間保留的 IPv4 仍會計費。每月 20 小時情境約增加 US$3.55。初期沿用動態 IPv4 手動更新 Dynu A 記錄。若 EC2 改用 `t3.medium`，以每小時約多 US$0.0272 重新估算。[東京區 EC2 區域單價](https://instances.usage.ai/aws/ec2/region/ap-northeast-1) · [AWS EBS 定價](https://aws.amazon.com/ebs/pricing/) · [AWS 公有 IPv4 定價](https://aws.amazon.com/vpc/pricing/)

## 關站、重啟與長期清理

2026 年 12 月 28 日已完成首次停機，確認 PostgreSQL 正常關閉、EC2 為 `stopped`，動態公有 IPv4 已釋放。兩顆 EBS 仍掛接，ECR 映像、SSM 機密及 S3 State 保留。若整月停機，36 GiB EBS 約 US$3.46，ECR 與 S3 的儲存及請求另計。Dynu 已暫時指向保留測試位址。[停機驗證](M3_EC2_TERRAFORM.md#m35-首次上線與停機驗證)

- **上線前**。核對帳戶、Tokyo Region、贈送額度、適用服務及到期日。確認專題 AWS Budget 門檻與通知接收人，並記錄展示和排錯的預計時數。預算通知有更新延遲，用實際停機與資源清單控費。
- **日常關站**。停止應用寫入、核對最新的 PostgreSQL 備份可查，再乾淨停止服務與 EC2。保留加密 EBS、Caddy 憑證資料、私有備份、可用映像、必要 SSM 機密與 Terraform state。EC2 停機後 EBS、快照及保留的服務仍可能計費。
- **再次啟用**。啟動同一 EC2，核對資料卷和服務，再以新公有 IPv4 更新 Dynu、查公開 DNS、確認有效 HTTPS 與原資料。憑證資料在原 EBS，由 Caddy 使用並續期。
- **換機與長期清理**。先驗證備份、依計畫停寫並移交原卷，且確認只有運行層被清理。要保留的 EBS、快照、S3 bucket、ECR 與 state 逐一盤點。解除保護與刪除資料另外審查。具體驗收見 [專題計畫](PROJECT_PLAN.md) 和 [A3／A7／A8／A9](CLASSIC_ACCEPTANCE.md)。

[EC2 停止與啟動](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/Stop_Start.html) · [AWS Budgets](https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-managing-costs.html)
