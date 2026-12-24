# 專題總覽與進度追蹤

**第一階段採 EC2 經典架構，目標在 2027 年 1 月 23 日前完成 A1～A9。** M1、M2 已完成，M3 已完成前三個步驟，下一步待審查與授權。既有 ECS／RDS／ALB 設計保留作第二階段選做基線。AWS 專題資源尚未建立。

- [專題計畫](PROJECT_PLAN.md) · [九項維運驗收](CLASSIC_ACCEPTANCE.md) · [排程](PROJECT_SCHEDULE.md) · [成本與資源保留](AWS_DEMO_RESOURCE_PLAN.md)
- [第一階段架構與第二階段參考](../diagrams/README.md) · [M1／M2 驗收圖說](M1_M2_TEST_EVIDENCE.md)

## 目前工作進度

| 里程碑 | 目前狀態 | 證據或下一個完成條件 |
|---|---|---|
| M0 方案定案 | 已更新為 EC2 優先、進階遷移選做 | [專題計畫與 State 歸屬](PROJECT_PLAN.md) |
| M1 本機基線 | 已完成本機驗收 | 網站與 PostgreSQL 可由 Compose 啟動，重建應用容器後任務仍在。[M1 圖說](M1_M2_TEST_EVIDENCE.md#m1-evidence) |
| M2 自動化測試 | 已完成本機驗收 | 純空白任務標題測試在修正前失敗、修正後通過。[M2 圖說](M1_M2_TEST_EVIDENCE.md#m2-evidence) |
| M3 EC2 部署 | M3.1～M3.3 已完成，含本機驗證、Terraform 宣告及 AWS 前置預覽 | 目前停在 M3.4 審查與授權。之後完成主機設定、公網 HTTPS 及重啟查原任務。[六步狀態](PROJECT_SCHEDULE.md#m3-六個步驟) |
| M4 正式發布流程 | 待開始 | 測試失敗阻擋、Trivy 報告、ECR digest 和 EC2 部署前後紀錄 |
| M5 維運及復原 | 待開始 | 告警及 SNS、隔離還原、EC2 換機、憑證沿用與失敗版本回滾 |
| M6 專題交付 | 規劃文件已更新，實作證據待補 | A1～A9 全數通過，附測試圖說、部署與回復紀錄及費用 |
| 第二階段進階遷移 | 選做，待第一階段完成後決定 | 既有進階 Terraform 通過本機格式和語法檢查，保留供後續調整，尚未部署 |

## 第一階段驗收狀態

[完整通過標準與證據格式](CLASSIC_ACCEPTANCE.md) 為準。已驗證的本機結果列作前置證據，雲端結果依實測登錄。

| 編號 | 驗收 | 狀態 |
|---|---|---|
| A1 | 網站、HTTPS、登入及任務 | 本機登入及任務操作已驗證，公網 HTTPS 待驗證 |
| A2 | PostgreSQL 較慢時的啟動順序 | EC2 專用 Compose 的本機延遲演練通過，待核對 AWS 部署 |
| A3 | 容器、主機重啟／替換後資料與憑證 | 本機重建後資料與憑證保留、缺卷拒絕啟動已驗證，EC2 換機及 EBS 待驗證 |
| A4 | 測試失敗阻擋並在修復後發布 | 本機 M2 紅綠測試完成，GitHub Actions 阻擋與發布待驗證 |
| A5 | 實際映像通過安全門檻 | 首版人工掃描完成，自動放行及阻擋待驗證 |
| A6 | 失敗發布與相容版本回滾 | 待開始 |
| A7 | PostgreSQL 備份與隔離還原 | 本機備份與隔離還原通過，S3 備份與 EBS 快照待驗證 |
| A8 | CloudWatch／SNS 與預算 | 專題驗收待開始 |
| A9 | Terraform、網路界線與資料保留 | Bootstrap／Shared 已做初步預覽，Data／Runtime 已模擬。正式部署與清理驗證待進行 |

## 下一個實作步驟

在 M3.4 審查 Bootstrap 的 5 項新增。獲准後依序進行各層正式 Plan 和部署。M0～M6 的完成條件及 M3 六步見[專題排程](PROJECT_SCHEDULE.md)。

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
