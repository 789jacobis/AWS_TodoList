# 專題總覽與進度追蹤

**第一階段採 EC2 經典架構，目標在 2027 年 1 月 23 日前完成 A1～A9。** 截至 2026 年 12 月 28 日，M1、M2 與 M3.1～M3.5 已完成。AWS 展示環境已停機，下次開站進行 M3.6。既有 ECS／RDS／ALB 設計保留作第二階段選做基線。

- [專題計畫](PROJECT_PLAN.md) · [九項維運驗收](CLASSIC_ACCEPTANCE.md) · [排程](PROJECT_SCHEDULE.md) · [成本與資源保留](AWS_DEMO_RESOURCE_PLAN.md)
- [第一階段架構與第二階段參考](../diagrams/README.md) · [M1／M2 驗收圖說](M1_M2_TEST_EVIDENCE.md)

## 目前工作進度

| 里程碑 | 目前狀態 | 證據或下一個完成條件 |
|---|---|---|
| M0 方案定案 | 已更新為 EC2 優先、進階遷移選做 | [專題計畫與 State 歸屬](PROJECT_PLAN.md) |
| M1 本機基線 | 已完成本機驗收 | 網站與 PostgreSQL 可由 Compose 啟動，重建應用容器後任務仍在。[M1 圖說](M1_M2_TEST_EVIDENCE.md#m1-evidence) |
| M2 自動化測試 | 已完成本機驗收 | 純空白任務標題測試在修正前失敗、修正後通過。[M2 圖說](M1_M2_TEST_EVIDENCE.md#m2-evidence) |
| M3 EC2 部署 | M3.5 已首次上線並驗證 HTTPS、健康檢查及停機 | M3.6 待驗證雲端登入、任務操作及重啟後資料。[上線與停機證據](M3_EC2_TERRAFORM.md#m35-首次上線與停機驗證) |
| M4 正式發布流程 | 待開始 | 測試失敗阻擋、Trivy 報告、ECR digest 和 EC2 部署前後紀錄 |
| M5 維運及復原 | 待開始 | 告警及 SNS、隔離還原、EC2 換機、憑證沿用與失敗版本回滾 |
| M6 專題交付 | 規劃文件已更新，實作證據待補 | A1～A9 全數通過，附測試圖說、部署與回復紀錄及費用 |
| 第二階段進階遷移 | 選做，待第一階段完成後決定 | 既有進階 Terraform 通過本機格式和語法檢查，保留供後續調整，尚未部署 |

## 第一階段驗收狀態

[完整通過標準與證據格式](CLASSIC_ACCEPTANCE.md) 為準。已驗證的本機結果列作前置證據，雲端結果依實測登錄。

| 編號 | 驗收 | 狀態 |
|---|---|---|
| A1 | 網站、HTTPS、登入及任務 | 公網憑證、HTTP 轉址與健康端點已驗證。雲端登入與任務操作待 M3.6 |
| A2 | PostgreSQL 較慢時的啟動順序 | 本機已通過延遲演練。EC2 首次開站已觀察到 PostgreSQL 就緒後才啟動 Vikunja |
| A3 | 容器、主機重啟／替換後資料與憑證 | 本機資料與憑證保留、缺卷防護，以及 EC2 開機自動掛載已驗證。帶任務重啟及換機仍待驗證 |
| A4 | 測試失敗阻擋並在修復後發布 | 本機 M2 紅綠測試完成，GitHub Actions 阻擋與發布待驗證 |
| A5 | 實際映像通過安全門檻 | 舊映像在人工掃描被攔下。修補後重掃通過，已部署同一 digest。自動放行與阻擋待 M4 |
| A6 | 失敗發布與相容版本回滾 | 待開始 |
| A7 | PostgreSQL 備份與隔離還原 | 本機備份與隔離還原通過，S3 備份與 EBS 快照待驗證 |
| A8 | CloudWatch／SNS 與預算 | 專題驗收待開始 |
| A9 | Terraform、網路界線與資料保留 | 四層已部署，已核對 State、網路、SSM、EBS 掛接及停機保留。清理計畫與換機重建待驗證 |

## 下一個實作步驟

M3.6 先重開 EC2、核對 EBS 掛載並更新 Dynu，恢復 HTTPS。接著用測試帳號登入並建立任務，重啟後核對原任務與憑證，保留實測證據。[上線與停機證據](M3_EC2_TERRAFORM.md#m35-首次上線與停機驗證)

## 歷史決策與變更

2026-12-24，採用經典 EC2 為第一階段，改以 A1～A9 驗收。以 70 小時工作加 10 小時緩衝重新排程。舊版 Fargate 優先與 A～J 驗收保留在以下歷史紀錄與 Git 歷史。

### 決策紀錄

| 日期 | 決策 | 理由／取捨 |
|---|---|---|
| 2026-11-26 | 目前方案採 Public ALB + Public Fargate／Public IP + Private RDS；無 NAT／Interface Endpoint | 課程專題成本優先、按需部署；以 SG 嚴格限制入站並實測，接受公開 Task 的隔離取捨 |
| 2026-11-27 | 將按需清理／快照還原與專題核心需求分開 | 個人展示成本策略不應成為模擬工作實務的必做驗收；核心驗收維持容器更新後資料持久化 |
| 2026-11-27 | 個人展示環境採東京區域，三個月內按需啟用，每月約 20 小時；關站保留資料快照與程式版本 | 粗估三個月 US$15–40，預留 US$50–60；保留專題核心驗收不變，詳見展示環境方案 |
| 2026-11-27 | 明確排除任務檔案上傳，並清除過時的部署方式與架構版本用語 | 對外計劃書應能獨立說清楚範圍；M0–M6 只表示工作里程碑 |
| 2026-11-27 | 完成目標改至 2027-01-23，每週投入 18 小時；AWS 展示平時關閉自行註冊、驗收時短暫開啟 | 重估 127 小時必做工作及約 20 小時緩衝；保留註冊功能驗收並控制陌生帳號風險 |
| 2026-11-27 | Public Repository + 必過 Ruleset；免費子網域 + ACM／ALB HTTPS 為預選；Terraform 管基礎、Actions 管應用版本；RDS 僅手動快照還原 | 以省錢、省時間為前提；HTTPS、版本不回退和刪除資料庫前還原均須實測；詳見 [M0 決策](M0_TECH_DECISIONS.md) |

### 變更紀錄

| 日期 | 變更 | 依據 |
|---|---|---|
| 2026-11-26 | 建立總覽、驗收表、里程碑與待決策清單 | 根據 `PROJECT_PLAN.md` 初稿及初步審閱 |
| 2026-11-26 | 明確記錄 Vikunja 內建註冊／登入與公開註冊待決策事項 | [Vikunja 設定文件](https://vikunja.io/docs/config-options/) |
| 2026-11-26 | 改採成本優先的公開 Fargate 網路方案，補充安全及費用驗收 | [PROJECT_PLAN.md](PROJECT_PLAN.md)、[架構分圖](../diagrams/README.md) |
| 2026-11-27 | 將三個月按需展示策略定為現行標準，更新五張分圖並建立完成排程 | [展示環境方案](AWS_DEMO_RESOURCE_PLAN.md)、[排程表](PROJECT_SCHEDULE.md) |
| 2026-11-27 | 統一文件用語，明確界定任務檔案上傳與目前網路方案 | 使用者回饋對外文件須能獨立理解 |
| 2026-11-27 | 依技術審查修正圖 02–05、註冊政策與完成排程 | 兩 AZ 的實際子網、PR 保護與映像掃描、state 箭頭、告警來源及 RDS 還原流程 |
| 2026-11-27 | 記錄 M0 新決策並開始 M1 本機基線 | [M0 決策](M0_TECH_DECISIONS.md)、[M1 說明](M1_LOCAL_SETUP.md) |
| 2026-11-27 | 本機 Compose 啟動；API 實測註冊、登入、任務 CRUD 及容器重建後資料保留 | [M1 實測紀錄](M1_LOCAL_SETUP.md)、`tools/verify_local.py`；未建立 AWS 資源 |
| 2026-12-02 | 取得 Dynu 免費名稱，使用保留測試位址建立 A 記錄；網站及底線開頭 CNAME 經公開 DNS 查證後停用 | [M3 部署前檢查](M3_PREFLIGHT_CHECK.md)；未建立 AWS 資源，正式 ACM／HTTPS 未驗證 |
| 2026-12-02 | 撰寫 M3 部署、驗證、清理的操作順序與停止條件；標出首次刪除 RDS 前隔離還原程序尚待完成 | [M3 部署操作手冊](M3_DEPLOYMENT_RUNBOOK.md)；未執行 plan／apply，未建立 AWS 資源 |
| 2026-12-06 | 建置首版自訂 Vikunja 映像，確認可啟動，使用 Trivy 完成人工掃描 | [M3 映像掃描紀錄](M3_IMAGE_SCAN.md)；可修補的 HIGH／CRITICAL 為 0，尚未推送 ECR 或建立 AWS 資源 |
| 2026-12-27 | 建立並驗證 Bootstrap，使用其 S3 backend 執行 Shared 正式 Plan | [M3.4 紀錄](M3_EC2_TERRAFORM.md#m34-bootstrap-與-shared-plan)。Shared 規劃新增 6 項，尚未執行 Shared Apply |
| 2026-12-27 | 部署並驗證 Shared 網路，用真實子網執行 Data 正式 Plan | [Shared 與 Data 紀錄](M3_EC2_TERRAFORM.md#m34-shared-部署與-data-plan)。Data 規劃新增 1 顆 EBS，未執行 Data Apply |
| 2026-12-27 | 部署並驗證 Data 資料碟，用真實子網、資料碟及 AMI 執行 Runtime 正式 Plan | [Data 與 Runtime 紀錄](M3_EC2_TERRAFORM.md#m34-data-部署與-runtime-plan)。Runtime 規劃新增 10 項，未執行 Runtime Apply |
| 2026-12-27 | 部署 Runtime，查驗 EC2、網路、資料碟掛接及 SSM 狀態 | [Runtime 驗證](M3_EC2_TERRAFORM.md#m34-runtime-驗證與-m35-上線順序)。主機設定和網站上線留在 M3.5 |
| 2026-12-28 | 完成原資料碟持久掛載、Docker 安裝、映像修補與首度部署，當天驗證後停機 | [資料碟與首次部署實測](M3_EC2_TERRAFORM.md#m35-資料碟查驗) · [發布掃描](M3_IMAGE_SCAN.md#m35-ec2-首次發布掃描) |

### 每次更新的最小流程

1. 寫下本次完成的工作及可查看的證據。
2. 更新驗收表與里程碑進度；未實測的項目保持 `未開始` 或 `進行中`。
3. 如有技術選型或範圍變更，更新決策紀錄、風險及受影響的里程碑。
4. 更新頁首「最後更新」及變更紀錄；下一次工作從尚未完成的最前置待辦開始。

## 9. 參考資料

- [Vikunja 建置文件](https://vikunja.io/docs/build-from-sources/)
- [Vikunja 測試文件](https://vikunja.io/docs/testing/)
- [Vikunja 設定選項](https://vikunja.io/docs/config-options/)
- [Amazon ECS 部署失敗偵測與回滾](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/deployment-circuit-breaker.html)
- [Terraform S3 backend](https://developer.hashicorp.com/terraform/language/backend/s3)
