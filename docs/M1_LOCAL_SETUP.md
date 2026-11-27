# M1 本機環境

## 固定版本與來源

- Vikunja：`v2.8.0`，上游 Commit `6e788bf87cebe50e2b8d034b213fcf94ae5449ee`，原始碼在 `app/`；主要授權為 AGPL-3.0-or-later，詳見 `app/LICENSE` 與 `app/README.md`。
- 本機基線先使用官方 `vikunja/vikunja:2.8.0` 映像；M2 修改上游程式後再從 `app/` 建置自己的映像。避免在驗證本機資料庫時，同時處理前端與 Go 編譯問題。
- PostgreSQL：Compose 使用 `postgres:17-alpine`；本次拉取 digest `sha256:f9cf3e1f0066f0eb0c48707d864f0ac5941e9ff454a072077d97a4d278d07d73`。此標籤只固定主版本，尚未固定補丁版。Vikunja 映像本次 digest 為 `sha256:35d937baf3b5d5803bed6b9e11d007448b7b536df9e4346dc35551e1072636c3`。

## 啟動

1. 啟動 Docker Desktop，確認 `docker info` 可成功。
2. 將 `.env.example` 複製為 `.env`，把兩項密碼改為各自產生的長隨機值。`.env` 不提交到公開 Repository。
3. 在專案根目錄執行 `docker compose config --quiet`，再執行 `docker compose up -d`。
4. 開啟 `http://localhost:3456/`，建立測試會員，登入並建立、修改、完成、刪除任務。這個 HTTP 網址僅供本機使用；AWS 公開展示須先完成 HTTPS。

## 驗證資料保留

建立會員與至少一筆任務後，執行 `docker compose up -d --force-recreate vikunja`，再用同一會員登入、查詢任務。會員與任務資料保存在 PostgreSQL 的 `postgres_data` named volume。執行 `docker compose down` 只停止與移除容器；**不要加 `-v`**，否則會刪除本機資料庫 volume。

可執行 `python tools/verify_local.py` 重複 API 驗證：它會建立隨機測試會員，執行登入、任務 CRUD、重建 Vikunja 容器並再次讀取完成的任務；測試密碼不會輸出。

## 本機安全界線

Vikunja 只綁定 `127.0.0.1:3456`，PostgreSQL 不對主機公開連接埠。Compose 啟用本機自行註冊，方便驗收；AWS 展示環境預設關閉，短暫驗收時才開啟。

## 待補實測紀錄

| 項目 | 結果 | 證據 |
|---|---|---|
| Compose 設定檢查 | 通過（2026-11-27） | `docker compose config --quiet`，exit 0 |
| 兩容器啟動與健康檢查 | 通過（2026-11-27） | `docker compose ps`：PostgreSQL healthy；Vikunja 運行並綁定 `127.0.0.1:3456`；首頁 HTTP 200 |
| 註冊、登入、任務 CRUD | 通過（2026-11-27，API） | `python tools/verify_local.py`：registration、login、project and task create/update/delete 均 OK |
| 重建 Vikunja 後資料仍在 | 通過（2026-11-27，API） | 同一腳本：`--force-recreate vikunja` 後再次登入，原任務標題及完成狀態仍在 |

目前可在本機開啟 `http://localhost:3456/` 自行註冊並查看 UI。API 操作已驗證，人工瀏覽器操作與截圖尚未完成。Windows 已有 Node.js 24.17.0、pnpm 11.25.0；本機尚無 Go／Mage，且 Vikunja 前端宣告 pnpm 12.16.1。M2 修改原始碼與跑上游測試前，須安裝或使用可重現的相容工具鏈，並按 `app/AGENTS.md` 的測試方式執行。
