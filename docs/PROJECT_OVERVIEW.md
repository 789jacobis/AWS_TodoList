# 專題總覽與進度追蹤

> 專題：AWS 容器化任務管理系統與 CI/CD 自動化部署平台  
> 用途：雲端工程師線上課程作業、轉職作品集  
> 狀態：M1、M2 本機驗證完成；M3 Terraform 宣告、部署前檢查、免費 DNS 基本 CNAME 實測、首版自訂映像本機建置與人工掃描完成；尚未建立 AWS 資源
> 最後更新：2026-12-06
> 詳細計畫：[PROJECT_PLAN.md](PROJECT_PLAN.md)；排程：[PROJECT_SCHEDULE.md](PROJECT_SCHEDULE.md)；分圖架構：[diagrams/README.md](../diagrams/README.md)

## 1. 專題目標

以 Vikunja 為現成應用程式，展示雲端工程師將應用程式容器化、部署到 AWS、建立 CI/CD，並驗證安全檢查、監控告警及故障復原的能力。成果應能由他人依文件重現，並以實際紀錄證明關鍵流程運作。

**完成定義：** 目標在 **2027-01-23 前**完成下方全部必做驗收；README 包含架構、部署、成本、故障復原與清理方式，且各項驗收均有可查看的證據。每週可投入 18 小時；日期與預估工時見[排程表](PROJECT_SCHEDULE.md)。

**範圍界線：** 不重新開發任務管理網站；EKS、大量前端功能開發及任務檔案上傳不在本專題範圍。任務檔案上傳指在待辦任務中加入圖片或檔案；本專題只驗證會員與任務資料。

## 2. 目前方向與決策狀態

| 項目 | 目前方向 | 狀態 | 確定前需要驗證 |
|---|---|---|---|
| 應用程式 | Vikunja v2.8.0，Commit `6e788bf87cebe50e2b8d034b213fcf94ae5449ee` | 已固定，M1／M2 本機實測完成 | 上游 AGPL-3.0-or-later；本機 Compose 及業務操作 |
| 會員功能 | 使用 Vikunja 內建註冊與登入；AWS 展示環境平時關閉自行註冊，驗收時短暫開啟 | 政策已定，未實作 | 本機驗證註冊／登入；AWS 驗收時測試開啟、註冊、關閉；既有帳號仍可登入 |
| 本機環境 | Docker Compose + PostgreSQL 17 | M1 已驗證 | 登入、任務 CRUD、重建容器後資料保留；見 [M1 本機說明](M1_LOCAL_SETUP.md) |
| AWS 運行 | ECR + ECS Fargate；Task 在 Public Subnet 並指派 Public IP | 方案已定，未實作 | ALB 健康檢查、ECR／日誌／機密連線、Task 直接存取阻擋 |
| 對外入口 | Public ALB；Dynu 免費子網域 + ACM 憑證 + 443 HTTPS Listener 為預選方案 | Dynu 名稱與兩種 CNAME 已實測；ACM／HTTPS 未實作 | 實際 ACM 簽發、瀏覽器 HTTPS、ALB 重建後 CNAME 更新；見 [M3 部署前檢查](M3_PREFLIGHT_CHECK.md) |
| 資料庫 | Private Subnet 中不公開的 RDS for PostgreSQL，保存會員與任務資料 | 方案已定，未實作 | DB Subnet Group、Task 專用連線、容器更新後資料仍在 |
| 網路出口 | 目前方案無 NAT Gateway、無 Interface VPC Endpoint | 方案已定，未實作 | Public IP、Internet Gateway、路由與 Task 出站連線 |
| 基礎架構 | Terraform 管理 AWS 基礎設定；Actions 管理應用 Task Definition 版本；分層 state | 分工已定，Foundation 與 Runtime 宣告通過本機驗證；AWS 實測未做 | `ignore_changes = [task_definition]` 已寫入，防止 apply 回退的效果仍待 M4 實測；見 [Runtime 說明](M3_STEP3_RUNTIME.md) |
| CI/CD | Public GitHub Repository + Active Ruleset + Actions／OIDC／ECR／ECS | Public 儲存庫已建立並推送；OIDC subject 已核對；Ruleset 與正式 CI/CD 尚未設定 | PR 必過測試與安全檢查；合併後掃描實際部署映像，通過才部署 |
| 安全檢查 | Trivy 映像掃描；可修補的 HIGH／CRITICAL 漏洞阻擋推送及部署；完整報告人工複核 | [M3 首版映像人工掃描](M3_IMAGE_SCAN.md)已通過門檻；M4 自動化未做 | 正式映像重掃、剩餘發現複核、PR／部署品質閘門實測 |
| 監控與復原 | CloudWatch + SNS；ECS 健康檢查及回滾 | 規劃中 | 選定實際指標來源與可重現告警；若以日誌告警，先經 Metric Filter 轉換 |

「規劃中」代表方向已列入專題，但**尚未驗證或建立**；不等於技術選型已全部定案。

## 3. 必做驗收與證據

進度代碼：`未開始`、`進行中`、`已驗證`、`受阻`。只有實測通過並留下證據，才標為 `已驗證`。

| ID | 驗收項目 | 通過條件 | 預計證據 | 進度 |
|---|---|---|---|---|
| A | 本機運行 | Compose 啟動；可註冊、登入、建立及查詢任務 | [M1 本機實測紀錄](M1_LOCAL_SETUP.md)、`tools/verify_local.py`；作品集截圖待補 | 已驗證（API 與瀏覽器） |
| B | AWS 運行 | ECS 服務正常，可透過 ALB 存取；Task 公開 IP 不能直接進入應用程式埠；RDS 不公開 | 架構圖、路由／SG、服務狀態、正反向連線測試 | 未開始 |
| C | 資料持久化 | 更新或替換應用容器後，既有會員仍可登入，任務資料仍存在 | [M1 本機重建驗證](M1_LOCAL_SETUP.md)；AWS RDS 部分待 M3 | 進行中（本機已驗證） |
| D | 正常 CI/CD | 修改程式後，檢查、建置、推送、部署成功 | Commit SHA、Actions 執行紀錄、ECS 版本 | 未開始 |
| E | 業務規則阻擋 | 故意違反明確規則，測試失敗且未部署 | 測試差異、失敗紀錄、部署版本未變 | 未開始 |
| F | 修復後部署 | 修復同一錯誤，測試通過且成功部署 | 修復差異、成功紀錄、新版本 | 未開始 |
| G | 安全檢查 | 掃描報告可讀；不合門檻時阻止部署 | [M3 人工掃描結果](M3_IMAGE_SCAN.md)、M4 自動閘門與阻擋紀錄待補 | 進行中（人工掃描通過；自動阻擋未驗證） |
| H | 異常告警 | 可重現異常使告警進入 ALARM 並通知 | 指標、告警歷史、通知紀錄 | 未開始 |
| I | 部署後復原 | 失敗版本未通過健康檢查，服務回到可用版本 | 部署事件、健康檢查、復原後存取 | 未開始 |
| J | Terraform | 主要資源可規劃、建立、修改及清理；保留層、運行層與快照策略可重現 | `fmt`／`validate`／`plan`、apply、快照及清理紀錄 | 進行中（Foundation、Runtime 程式碼與本機檢查完成；plan／AWS 實測未做） |

> 證據存放位置與格式待 Git 儲存庫建立時決定。公開作品集中的截圖與日誌須先移除密碼、Token、帳號等敏感資料。

## 4. 里程碑與依賴

每個里程碑完成後更新本節及上方驗收表。AWS 資源僅在架構、費用與清理方式確認後建立。

| 里程碑 | 主要工作 | 完成條件 | 依賴 | 進度 |
|---|---|---|---|---|
| M0：定案與技術審查 | 固定 Vikunja 版本；確認授權、HTTPS 低成本路線、Public Repository、Terraform／Actions 分工與手動還原門檻 | 技術決策已記錄；免費 DNS 與課程細則留待實測／外部確認 | 無 | 已完成規劃，外部驗證待 M3 |
| M1：本機基線 | 取得上游原始碼；Compose + PostgreSQL；確認建置及測試指令 | 驗收 A、C 的本機部分通過 | M0 | 已驗證；M2 工具鏈與 M6 作品集截圖另待補 |
| M2：測試案例 | 選一條現有業務規則；建立可重現的失敗及修復案例 | 本機可重現兩種測試結果 | M1 | 已驗證：建立任務時拒絕空白標題；失敗及修復紀錄見 [M2 測試案例](M2_TEST_CASE.md) |
| M3：AWS 基礎架構 | Terraform 定義兩個 Public Subnet、兩個 Private Subnet、IGW、ALB、公開 Fargate、私有 RDS、SG、ECR、IAM 與日誌；實作並驗證 HTTPS；不建立 NAT／Interface Endpoint；首次刪除 RDS 前手動驗證快照還原、端點更新與 state | `plan` 可審查，HTTPS 與最小部署通過 B、C 及直接存取阻擋測試；刪除原 RDS 前還原演練通過 | M0、M1 | [步驟 1 分層](M3_STEP1_TERRAFORM_LAYOUT.md)、[步驟 2 Foundation](M3_STEP2_FOUNDATION.md)、[步驟 3 Runtime](M3_STEP3_RUNTIME.md)、[部署前檢查](M3_PREFLIGHT_CHECK.md)、[部署操作手冊](M3_DEPLOYMENT_RUNBOOK.md)草稿及[首版映像人工掃描](M3_IMAGE_SCAN.md)完成；Dynu DNS 基本 CNAME 已實測；ACM／HTTPS、首位會員、plan／apply 與 AWS 實測未做；隔離還原的獨立 state 程序待補 |
| M4：CI/CD 與安全 | PR 必過檢查與合併限制；合併後掃描實際部署映像；OIDC、映像推送與自動部署 | D、E、F、G 通過 | M2、M3 | 未開始 |
| M5：監控與復原 | 確認告警指標來源；告警通知、健康檢查、部署失敗及回滾示範；重複人工關站還原程序 | H、I 通過；手動資料還原紀錄可重現 | M3、M4 | 未開始 |
| M6：作品集交付 | README、架構圖、操作與排障紀錄、成本及清理指令 | 2027-01-23 前 A–J 證據齊全，文件可供他人重現 | M1–M5 | 未開始 |

Terraform 在 M3 開始管理 AWS 主要資源；M1 的本機驗證不依賴 AWS。若某個 AWS 資源需先手動建立作為 Terraform backend，須在文件中記錄其建立與清理方式。

## 5. 決策與待確認事項

| ID | 問題 | 決策所需資訊 | 目前處理方式 |
|---|---|---|---|
| D1 | 使用哪個 Vikunja 版本／Commit？ | 已定：v2.8.0 / `6e788bf87cebe50e2b8d034b213fcf94ae5449ee` | M1 以固定版本實測，不追隨浮動標籤 |
| D2 | 個人 AWS 展示環境要常駐還是按需開啟？ | 已決定：東京區域，至少三個月內可反覆部署，每月上線約 20 小時，關站後保留資料與版本 | 按[資源保留與關閉方案](AWS_DEMO_RESOURCE_PLAN.md)執行；此為個人成本策略，不列入專題功能或必做驗收 |
| D3 | ALB 的 HTTPS 與網域如何配置？ | 不購買網域；已取得 Dynu 免費名稱 `aws-todolist-789jacobis.ddnsfree.com`，網站預定用 `app.` 子名稱、ACM DNS 驗證與 ALB HTTPS Listener | 一般及底線開頭 CNAME 已實測；正式 ACM 驗證與 HTTPS 待 M3。失敗時不得公開登入展示 |
| D4 | 使用何種掃描門檻？ | M3 已選 Trivy；可修補的 HIGH／CRITICAL 漏洞阻擋推送與部署，完整報告人工複核 | [M3 人工掃描](M3_IMAGE_SCAN.md)已執行；M4 實作自動阻擋並驗證例外紀錄 |
| D5 | 異常與失敗版本如何模擬？ | 可重現性、對資料與費用的影響 | 在 M5 寫操作步驟及恢復方式 |
| D6 | AWS 展示時是否開放任何人註冊？ | 已決定：功能保留，本機可驗證；AWS 展示環境平時關閉自行註冊，驗收時短暫開啟 | 驗收時實際測試新帳號註冊，完成後關閉；既有帳號可登入。公開註冊時段須先有 HTTPS |

決策定案時，將結論、日期及理由寫入「決策紀錄」，並同步更新第 2–4 節。

## 6. 主要風險與成本來源

| 項目 | 影響 | 對應措施 |
|---|---|---|
| Vikunja 版本變動 | 建置、測試及環境變數可能不同 | 固定版本；以該版本原始碼與官方文件核對 |
| 測試依賴及耗時 | CI 過慢或測試案例無法穩定重現 | M1 先跑現有測試；M2 再選規則與 fixture |
| 持久化 | 容器重建後遺失會員或任務資料 | 會員與任務資料使用 PostgreSQL，並實測容器更新後仍存在 |
| AWS 費用 | 無 NAT／Interface Endpoint 固定費，仍有 Fargate、RDS、ALB、Public IPv4、日誌等費用 | M0 做區域及運行時數估算；設定預算告警；按需部署與清理 |
| 公開 Task | Fargate 有 Public IP；SG 規則若放寬，可能被直接存取 | Task 入站只允許 ALB SG；RDS 入站只允許 Task SG；實測直接存取遭拒 |
| 網路與權限 | Fargate 無法拉映像、讀機密或送日誌；權限過大 | 驗證 IGW／路由／DNS／出站規則；區分 execution role、task role、GitHub 部署 role |
| 機密及 Terraform state | 密碼可能出現在版本庫、state、plan 或日誌 | 使用受控機密服務；限制 state 存取及加密；不提交敏感輸出 |
| 上游授權 | 公開修改版時有授權義務 | 固定版本後核對其 LICENSE，保留上游來源 |
| 回滾示範 | 健康檢查或前一版部署條件不符 | 先保留成功版本，再測試失敗部署與復原 |

個人展示環境已選東京 `ap-northeast-1`，採三個月內按需上線、每月約 20 小時的假設。三個月粗估 **US$15–40**（未扣贈送額度），個人預算預留 **US$50–60**；這不是 AWS 帳單上限。估算包含少量快照、映像、state 等保留成本，規格及用量確定後仍須用 AWS Pricing Calculator 與實際帳單校正。關站須刪除 ALB、Task，並在確認手動快照後刪除 RDS 執行個體；只停止 RDS 可能於七天後自動啟動。詳細步驟見[個人 AWS 展示環境方案](AWS_DEMO_RESOURCE_PLAN.md)。

**個人展示成本操作（非專題驗收）**：為控制個人 AWS 支出，可在展示後按需關閉或移除環境。若希望下次開啟時保留個人測試資料，可選擇保留 RDS 快照並在重建時還原；GitHub 原始碼與版本紀錄獨立保存。這是展示環境的操作選擇，不代表模擬中的正式服務需要定期刪除資料庫再還原。

## 7. 下一步：M0 待辦

- [x] 選定並固定 Vikunja v2.8.0 / Commit，記錄上游網址及 LICENSE。
- [x] 依該版本確認 Compose 範例、必要環境變數與本機 API 操作；原始碼建置／上游測試工具鏈留待 M2。
- [ ] 確認課程老師的正式交付細則；目前已有 P3-1 題目描述，仍待確認關 0–3 的證據是否為必交。
- [x] 確認期限及可用 AWS 預算；2026-11-27 已唯讀核對贈送額度、方案到期日與適用服務，並估算首次雙 RDS 還原演練的額外費用。帳戶財務數字以 AWS Billing 即時資料為準。
- [x] 選定 AWS Region 與展示運行時段，粗估 Fargate、RDS、ALB、網路及保留資料費用；實作規格確定後再精算。
- [x] 決定目前網路方案：Public ALB + Public Fargate／Public IP + Private RDS；不使用 NAT／Interface Endpoint。
- [x] 評估低成本 HTTPS 路線並更新 D3；免費 DNS／ACM 實際簽發列為 M3 驗證門檻。
- [x] 決定 AWS 展示期間的註冊政策；更新 D6。
- [x] 畫出待實作的網路、CI/CD、Terraform、服務協作與按需開關站流程圖；實作後核對圖面。
- [x] 記錄 Terraform backend bootstrap、分層 state 與清理邊界；實際指令和 state 驗證在 M3。

## 8. 決策紀錄與變更紀錄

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
