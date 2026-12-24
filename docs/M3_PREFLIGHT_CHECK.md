# M3 部署前檢查（2026-12-01；DNS 實測補充於 2026-12-02）

> **版本說明。** 保留原進階架構的前置檢查證據。Dynu 基本 DNS 與掃描準備可沿用；第一階段的 HTTPS 與費用以 EC2 新計畫另行驗證。 [EC2 優先專題計畫](PROJECT_PLAN.md)

> 2026-12-01 的檢查只執行本機檢查、公開文件查證與 AWS 唯讀查詢；2026-12-02 另外建立並測試 Dynu DNS 名稱。**未執行 `terraform plan`／`apply`，未建立或修改 AWS 資源。** 下列「可用」不代表網站已部署或已通過實測。

## 已核對

| 項目 | 結果 | 邊界 |
|---|---|---|
| Terraform | Bootstrap、Foundation、Runtime 的 `fmt -check` 與 `validate` 均通過；使用專案內 Terraform 1.17.1／AWS Provider 6.74.0 | 只驗證本機格式、語法與 Provider schema，不驗證 AWS 建立結果 |
| 東京 AZ | 此帳戶在 `ap-northeast-1` 可用 `1a`、`1c`、`1d`；Foundation 選前兩個 AZ，可放兩組 Public／Private Subnet | 一個 ECS Task 與 Single-AZ RDS 仍無跨 AZ 備援 |
| RDS 規格 | 唯讀 `describe-orderable-db-instance-options` 顯示東京的 `db.t4g.micro` 支援 PostgreSQL 17.7–17.12 搭配 gp3；20 GiB 符合 [RDS gp3 起始容量](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/CHAP_Storage.html) | 實際建立前再次查詢可訂購 minor version；尚未建立資料庫 |
| 網路宣告 | ALB 跨兩個 Public Subnet；Fargate 在 Public Subnet 配 Public IP，應用埠只接 ALB SG；RDS 在 Private Subnet 且只接 Task SG；無 NAT 或 Interface Endpoint | 真實連線、直接 IP 阻擋、ECR／SSM／Logs 出站仍待部署後測試 |
| OIDC | 既有 GitHub OIDC Provider 及公開儲存庫實際 `aud`／`sub` 已在先前唯讀核對；Foundation 用資料來源引用 Provider | AWS Role 建立後仍須做一次實際 AssumeRole 與最小權限驗證 |
| HTTPS 路線 | [ACM DNS 驗證](https://docs.aws.amazon.com/acm/latest/userguide/dns-validation.html)需要可控制的 CNAME；ALB 使用的 [ACM 非匯出公有憑證](https://aws.amazon.com/certificate-manager/pricing/)本身不另收費。2026-12-02 已取得 Dynu 免費名稱，並實測兩筆 CNAME 公開解析，詳見下節 | 尚未申請或簽發 ACM 憑證，也未建立 ALB；不能宣稱 HTTPS 已完成。第三方免費網址仍有服務條款、帳戶安全與可用性風險 |
| 費用保護 | 帳戶已有全帳戶月度預算提醒，沒有本專題專用預算；本次唯讀核對仍有未到期的促銷額度 | 預算提醒**不是**停止計費的上限；額度的實際抵扣仍依個別條款和帳單結算。公開儲存庫不記錄帳戶餘額或帳號 |

## 免費 DNS 選型

本專題需免費且至少維持三個月的可控名稱，並能建立網站入口 CNAME 與 ACM 驗證 CNAME；在帳戶不活躍時不能輕易失去名稱。

| 服務 | 核對結果 | 對本專題的判斷 |
|---|---|---|
| [Dynu](https://www.dynu.com/en-US/membership) | 官方免費方案列出 4 個子網域和 4 筆自訂 DNS 記錄；[FAQ](https://www.dynu.com/en-US/FAQ/Dynamic-DNS-Service) 明列第三層免費網域可用 CNAME；官方表示免費帳戶不因時間到期，並提供[免費雙重驗證](https://www.dynu.com/Blog/Article?Article=How-to-avoid-getting-locked-out-when-using-two-factor-authentication)。[ICANN 名單](https://www.icann.org/en/contracted-parties/accredited-registrars/list-of-accredited-registrars?filter-letter=d&page=86&sort-direction=asc&sort-param=name)列出 Dynu Systems Incorporated | **已選用並驗證基本 DNS 功能**：免費名稱、網站 CNAME、底線開頭的子名稱 CNAME 均成功解析；實際 ACM 簽發仍待驗證。免費方案沒有 DNSSEC，且第三方服務無法保證永久不變 |
| [dynv6](https://dynv6.com/) | 免費主機名與 CNAME 可用；[條款](https://dynv6.com/terms)允許刪除不活躍帳戶，特別提及 IP 不常變動的情況 | 本專題使用固定 DNS 指向 AWS ALB、每月僅按需展示，名稱保留風險較高 |
| [No-IP](https://www.noip.com/support/knowledgebase/free-enhanced-limitations) | 免費名稱需[每 30 天確認](https://www.noip.com/support/knowledgebase/confirm-my-hostname-free-account-support-question-day)，免費名稱不允許更深一層子網域上的 CNAME | 不適合本站入口與 ACM 驗證兩筆記錄的配置 |
| [deSEC dedyn.io](https://desec.io/faq/) | 官方 FAQ 表示 dedyn.io 新註冊暫停，且需定期更新 IP；久未更新會進入通知及刪除程序 | 目前不適合作為新專題的免費名稱來源 |

**決策界線：** Dynu 的基本 DNS 能力已實測，但 ACM 簽發及正式 HTTPS 仍未驗證。應為 Dynu 帳戶開啟雙重驗證；DNS 帳戶不需持有 AWS 憑證。免費 Dynu 沒有 DNSSEC，但正式網站仍必須通過 ACM 憑證與瀏覽器 HTTPS 驗證。若實際 ACM 驗證失敗，不能開始公開登入部署，需查明原因或改選供應商。

## 2026-12-02 Dynu DNS 實測

- 使用 Dynu 官方 API 建立 `aws-todolist-789jacobis.ddnsfree.com`。建立請求明確指定 [文件保留測試位址 `192.0.2.1`](https://datatracker.ietf.org/doc/html/rfc5737#section-3)，沒有把使用者目前的對外 IP 寫入 DNS。Google Public DNS 查詢到此 A 記錄指向 `192.0.2.1`。
- `app.aws-todolist-789jacobis.ddnsfree.com` 的 CNAME 指向 `example.com`，以及 `_acm-probe.app.aws-todolist-789jacobis.ddnsfree.com` 的 CNAME 指向 `example.com`，均由 Dynu API 建立成功，且經 Google Public DNS 查到。這只證明一般及底線開頭的 CNAME 可用；`_acm-probe` 並非真正的 ACM 驗證名稱。
- 兩筆純測試 CNAME 在查詢後均已停用，Dynu API 回報 `state=false`；它們不應作為正式網站或 ACM 記錄。停用前查詢的 DNS 快取最多仍可能依先前 300 秒 TTL 暫時回傳舊答案。
- Dynu 名稱與記錄在 AWS／Terraform 之外手動管理；日後 ALB 建立後，須把 `app.` CNAME 改指 ALB DNS 名稱並啟用，再以 ACM 提供的**實際**驗證名稱與目標建立另一筆 CNAME。刪除 AWS Runtime 不會刪除 Dynu 名稱。
- Dynu API 文件頁面的臨時授權已清除。尚未申請 ACM 憑證、沒有正式網站入口目標，亦沒有建立 AWS 資源。

## 東京區域粗估

使用 [AWS Price List API](https://docs.aws.amazon.com/awsaccountbilling/latest/aboutv2/using-price-list-query-api.html) 唯讀查得：Single-AZ PostgreSQL `db.t4g.micro` 約 **US$0.025／小時**、RDS gp3 約 **US$0.138／GiB·月**、ALB 約 **US$0.0243／小時 + US$0.008／LCU·小時**、x86 Fargate 約 **US$0.05056／vCPU·小時 + US$0.00553／GiB·小時**。[公有 IPv4](https://aws.amazon.com/vpc/pricing/)約 **US$0.005／IP·小時**。目前配置是一個 0.25 vCPU／0.5 GiB Task、20 GiB DB、兩個 ALB AZ IP 與一個 Task IP。

用上述規格估算，運行層最低固定量級約 **US$0.084／小時**；每月展示 20 小時約 **US$1.7**，三個月共 60 小時約 **US$5**。若忘記關站而連續運行 730 小時，約 **US$61／月**。此數字**尚未包含** ALB LCU、流量、ECR／S3／快照／CloudWatch 儲存或請求，以及首次還原演練期間第二個 DB 的費用；正式預算須保留餘裕。手動快照與保留層即使 Runtime 關閉，仍可能計費。

## 部署前仍需完成

1. **取得可控制的免費 DNS 名稱（基本測試已完成）。** 已取得 `aws-todolist-789jacobis.ddnsfree.com`，並證實 `app.` 與 `_acm-probe.app.` CNAME 可公開解析；測試記錄現已停用。真正的 ACM 驗證 CNAME 必須在申請憑證後以 ACM 提供的名稱與目標建立，並以憑證狀態及 HTTPS 實測為準。
2. **HTTPS 與第一位會員。** Runtime 預設 `VIKUNJA_SERVICE_ENABLEREGISTRATION=false`，空資料庫不會自行產生會員。需在 HTTPS 憑證與入口實測後，依既定政策短暫部署一個開放註冊的 Task Definition、建立第一位會員，再部署關閉註冊的版本；保留測試紀錄。由於 Service 忽略 `task_definition` 變動，單改 Terraform 原始碼不會切換正在運行的版本。此操作程序尚未實作；不得在純 HTTP 或憑證無效時開放註冊。
3. **依層次準備輸入。** Bootstrap 的 S3 backend 尚未存在；Foundation 的 AWS 資源尚未建立；Runtime 另需已簽發的東京 ACM 憑證、兩個 SSM SecureString，以及經測試與掃描的 ECR image digest。因此目前無法完成 Runtime 的真實 `plan`；準備順序為 Bootstrap → Foundation → 憑證／機密／映像 → Runtime。每次計畫與建立都要單獨審查。
4. **驗證清理與還原。** 正式 RDS 有刪除保護，Runtime `destroy` 不能直接當關站指令。首次刪除前，需用另一個 DB 識別碼及獨立 state 做手動快照還原，核對會員／任務資料、Endpoint、Terraform state，再審查解除刪除保護與清理的計畫。這段實際演練尚未完成。
5. **費用監控。** 建議部署前加入此專題專用的預算提醒，並於每次展示結束後核對 Runtime、第二個測試 DB、快照與保留層是否符合清理清單；全帳戶預算提醒不能區分其他專案支出。

## 本次結論

本機 Terraform 宣告、東京區域規格及免費 DNS 的基本 CNAME 測試已通過，可以繼續**不建立 AWS 資源**的部署準備。M3 還不能標為驗收完成；特別是實際 ACM 簽發與 HTTPS、首位會員流程、真實連線、RDS 還原及費用關站，都須後續驗證。
