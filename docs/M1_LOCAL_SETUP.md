# M1 本機環境

## 固定版本與來源

- Vikunja：`v2.8.0`，上游 Commit `6e788bf87cebe50e2b8d034b213fcf94ae5449ee`，原始碼在 `app/`；主要授權為 AGPL-3.0-or-later，詳見 `app/LICENSE` 與 `app/README.md`。
- 本機基線先使用官方 `vikunja/vikunja:2.8.0` 映像；M2 修改上游程式後再從 `app/` 建置自己的映像。避免在驗證本機資料庫時，同時處理前端與 Go 編譯問題。
- PostgreSQL：Compose 使用 `postgres:17-alpine`；本次拉取 digest `sha256:f9cf3e1f0066f0eb0c48707d864f0ac5941e9ff454a072077d97a4d278d07d73`。此標籤只固定主版本，尚未固定補丁版。Vikunja 映像本次 digest 為 `sha256:35d937baf3b5d5803bed6b9e11d007448b7b536df9e4346dc35551e1072636c3`。

## 啟動

1. 啟動 Docker Desktop，確認 `docker info` 可成功。
2. 將 `.env.example` 複製為 `.env`，把兩項密碼改為各自產生的長隨機值。`.env` 不提交到公開 Repository。
3. 在專案根目錄執行 `docker compose config --quiet`，再執行 `docker compose up -d`。
4. 開啟 `http://localhost:4567/`，建立測試會員，登入並建立、修改、完成、刪除任務。這個 HTTP 網址僅供本機使用；AWS 公開展示須先完成 HTTPS。

## 驗證資料保留

建立會員與至少一筆任務後，執行 `docker compose up -d --force-recreate vikunja`，再用同一會員登入、查詢任務。會員與任務資料保存在 PostgreSQL 的 `postgres_data` named volume。執行 `docker compose down` 只停止與移除容器；**不要加 `-v`**，否則會刪除本機資料庫 volume。

可執行 `python tools/verify_local.py` 重複 API 驗證：它會建立隨機測試會員，執行登入、任務 CRUD、重建 Vikunja 容器並再次讀取完成的任務；測試密碼不會輸出。

## 本機安全界線

Vikunja 容器內仍使用 3456 埠，但只將主機的 `127.0.0.1:4567` 對應到它；PostgreSQL 不對主機公開連接埠。Compose 啟用本機自行註冊，方便驗收；AWS 展示環境預設關閉，短暫驗收時才開啟。

2026-11-28：Windows 將 TCP 3407–3506 列為保留範圍，原主機埠 3456 因而無法綁定。改用當時未被占用且不在保留範圍的 4567；這不會改動資料庫 volume 或容器內部埠。若之後出現相同錯誤，先檢查 Windows 保留埠及目前占用情況，再選新的主機埠，並同步修改公開 URL 和本機驗證腳本。

## 實測紀錄

2026-12-11 補上重建前後的瀏覽器畫面與 Docker Compose 操作截圖，見 [M1 與 M2 本機驗收圖說](M1_M2_TEST_EVIDENCE.md)。

| 項目 | 結果 | 證據 |
|---|---|---|
| Compose 設定檢查 | 通過（2026-11-27） | `docker compose config --quiet`，exit 0 |
| 兩容器啟動與健康檢查 | 通過（2026-11-27） | `docker compose ps`：PostgreSQL healthy；Vikunja 運行並綁定 `127.0.0.1:3456`；首頁 HTTP 200 |
| 註冊、登入、任務 CRUD | 通過（2026-11-27，API） | `python tools/verify_local.py`：registration、login、project and task create/update/delete 均 OK |
| 重建 Vikunja 後資料仍在 | 通過（2026-11-27，API） | 同一腳本：`--force-recreate vikunja` 後再次登入，原任務標題及完成狀態仍在 |
| 瀏覽器註冊、登入與任務操作 | 通過（2026-11-27，UI） | 在 `localhost:3456` 建立本機測試會員、新增任務、登出後重新登入確認任務仍在，並標記任務完成；畫面擷取尚未存檔 |

目前可在本機開啟 `http://localhost:4567/` 自行註冊並查看 UI。API 與瀏覽器主要操作已驗證。Windows 已有 Node.js 24.17.0、pnpm 11.25.0；本機尚無 Go／Mage，且 Vikunja 前端宣告 pnpm 12.16.1。上游規定後端測試透過 `mage test:web`、`mage test:feature` 或 `mage test:filter` 執行，前端建置腳本位於 `app/frontend/package.json`。M2 的容器測試方式見 [M2 測試案例](M2_TEST_CASE.md)。
