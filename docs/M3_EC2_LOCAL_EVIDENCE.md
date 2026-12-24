# M3 第一步｜EC2 Compose 本機驗證

這一步先在本機驗證單台 EC2 將來要跑的三個服務。Caddy 接收 HTTPS 請求並轉給 Vikunja，Vikunja 再透過容器網路讀寫 PostgreSQL。驗證範圍對應 A2、A3、A7 的本機部分。

## 2026 年 12 月 24 日驗收結果

最終演練使用 Docker Engine 29.9.3、Compose 5.7.0、PostgreSQL 17 Alpine、Caddy 2.11.9，以及已包含 M2 修正的本機 Vikunja 映像 `aws-todolist:local-e3c4d0303820`。演練編號為 `aws-todolist-m3-bbc43ba4`。

| 項目 | 測試方式 | 實際結果 |
|---|---|---|
| **A2 啟動順序** | 用暫時的 Compose 覆寫檔把 PostgreSQL 啟動延後 15 秒。 | PostgreSQL 還在 `starting` 時，Vikunja 容器停在 `created`。第一次成功的 SQL 探測於 14:24:26.391 完成，Vikunja 於 14:24:26.460 啟動（台灣時間）。Caddy 的 HTTPS `/health` 回應 200，登入後可建立並查到任務。 |
| **A3 資料及憑證保留** | 移除並重建 Caddy、Vikunja、PostgreSQL 三個容器，沿用底層資料目錄。另用缺少資料目錄的 Compose 專案，以及 WSL 上未獨立掛載的現有目錄測試拒絕啟動。 | 原帳號可登入，任務 ID 1 的標題與完成狀態相同，HTTPS 伺服器憑證的 SHA-256 指紋相同。缺目錄測試中三個服務都沒有啟動。WSL 測試的啟動腳本回傳 1。 |
| **A7 備份及隔離還原** | 從來源 PostgreSQL 做自訂格式備份，檢查目錄及校驗和。先確認另一組 PostgreSQL 沒有任務表，再用單一交易還原。 | 備份為 123,683 位元組，目錄含會員與任務資料。還原環境和原站都可用原測試帳號登入，查到同一筆已完成任務。備份起算到完成比對約 21.5 秒，單計啟動還原環境到完成比對約 20.5 秒。這是本機合成資料的演練時間。 |

- A3 憑證指紋 SHA-256 為 `823a9755a598568843178940b200d410fd2b631ef6493ce627ef4a2cd26d71e7`。
- A7 備份 SHA-256 為 `5fdf11fc2522fbf5d9a316c7768db75fbc74b3cef1b1ce5f09fe708abd109dae`。
- 原始終端紀錄存於本機 `.tools/m3-classic-local-final.log`。Docker 測試專案與資料卷均已清理，M1 資料卷仍在。這次沒有建立 AWS 資源。

## 設定怎麼運作

- [EC2 專用 Compose](../deploy/ec2/compose.yaml) 只發布 Caddy 的連接埠。PostgreSQL 必須先通過 TCP 登入與 `SELECT 1` 檢查，Vikunja 才會啟動。Caddy 待 Vikunja 健康檢查通過才啟動。
- PostgreSQL、Caddy 憑證資料、Caddy 設定分別存於 `postgres`、`caddy-data`、`caddy-config`。Docker 的本機具名卷指向這些已存在的 Linux 路徑。日後在 EC2 上，將三個目錄放在獨立掛載的 EBS 檔案系統內。
- [啟動腳本](../deploy/ec2/start.sh) 先用 `findmnt` 比對預期掛載點與檔案系統 UUID，也檢查三個目錄屬於同一個檔案系統，確認後才呼叫 Compose。未設定 Docker 自動重啟，日後 EC2 開機服務也應透過此入口。
- [環境變數樣板](../deploy/ec2/.env.example) 放的是示例與佔位值。正式站預設關閉自行註冊，測試程式只對本機來源站暫時開放註冊以建立測試帳號。正式映像由變數指定，之後可填入經掃描的 ECR digest。

## 重做本機測試

啟動 Docker Desktop 並備妥 M2 修正後的本機映像。從專案根目錄使用下列指令，若本機映像標籤不同，替換 `--image` 的值。

```powershell
python -B tools/verify_classic_local.py --image aws-todolist:local-e3c4d0303820
```

[驗證程式](../tools/verify_classic_local.py) 每次建立新的 Compose 專案與 Docker 測試資料卷。網站只綁定本機，憑證由 Caddy 的本機 CA 簽發，測試只在該程式內信任這張 CA 憑證。備份檔和本機 CA 公開憑證存於 Git 忽略的 `.tools/aws-todolist-m3-<識別碼>/`。程式結束時清理由該次演練建立的容器和 Docker 資料卷。

在 WSL 可另外測試主機啟動檢查。下例傳入存在但未獨立掛載的專案路徑，預期回傳 1 並顯示 `Refusing startup`。

```powershell
wsl -d Ubuntu-24.04 --exec bash deploy/ec2/start.sh . missing-volume-test deploy/ec2/.env.example
```

正式上 AWS 後還需驗證真正的 EBS 掛載與換機、公網 HTTPS、S3 備份及 EBS 快照。本機測試完成後，才能用這份設定作為 Terraform 運行層的起點。[正式驗收標準](CLASSIC_ACCEPTANCE.md)
