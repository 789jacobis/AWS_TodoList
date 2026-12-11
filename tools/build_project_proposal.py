"""Build the public-facing project proposal from the current plan and diagrams."""

from pathlib import Path
from PIL import Image
from docx import Document
from docx.enum.section import WD_ORIENT, WD_SECTION_START
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "AWS_任務管理專題計劃書.docx"
DIAGRAMS = ROOT / "diagrams"


def set_font(style, size, bold=False):
    style.font.name = "Microsoft JhengHei"
    style.font.size = Pt(size)
    style.font.bold = bold
    style.font.color.rgb = RGBColor(0, 0, 0)
    rpr = style.element.get_or_add_rPr()
    fonts = rpr.rFonts
    if fonts is None:
        fonts = OxmlElement("w:rFonts")
        rpr.insert(0, fonts)
    for key in ("ascii", "hAnsi", "eastAsia", "cs"):
        fonts.set(qn(f"w:{key}"), "Microsoft JhengHei")


def setup_section(sec, landscape=False, large=False):
    if large:
        sec.orientation = WD_ORIENT.LANDSCAPE
        sec.page_width = Inches(16.54)
        sec.page_height = Inches(11.69)
        sec.left_margin = Inches(0.70)
        sec.right_margin = Inches(0.70)
        sec.top_margin = Inches(0.65)
        sec.bottom_margin = Inches(0.65)
        return
    if landscape:
        sec.orientation = WD_ORIENT.LANDSCAPE
        sec.page_width = Inches(11)
        sec.page_height = Inches(8.5)
        sec.left_margin = Inches(0.55)
        sec.right_margin = Inches(0.55)
        sec.top_margin = Inches(0.55)
        sec.bottom_margin = Inches(0.55)
    else:
        sec.orientation = WD_ORIENT.PORTRAIT
        sec.page_width = Inches(8.5)
        sec.page_height = Inches(11)
        sec.left_margin = Inches(0.85)
        sec.right_margin = Inches(0.85)
        sec.top_margin = Inches(0.75)
        sec.bottom_margin = Inches(0.75)


def para(doc, text="", style=None):
    p = doc.add_paragraph(style=style)
    p.add_run(text)
    return p


def bullet(doc, text):
    return para(doc, text, "List Bullet")


def heading(doc, text, level=1):
    return doc.add_heading(text, level=level)


def shade(cell, fill):
    tcpr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tcpr.append(shd)


def borders(cell):
    tcpr = cell._tc.get_or_add_tcPr()
    b = OxmlElement("w:tcBorders")
    for edge in ("top", "left", "bottom", "right"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "4")
        el.set(qn("w:color"), "D9D9D9")
        b.append(el)
    tcpr.append(b)


def table(doc, headers, rows, widths, font_size=9):
    t = doc.add_table(rows=1, cols=len(headers))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    header_props = t.rows[0]._tr.get_or_add_trPr()
    header_props.append(OxmlElement("w:tblHeader"))
    for i, (label, width) in enumerate(zip(headers, widths)):
        c = t.rows[0].cells[i]
        c.width = Inches(width)
        c.text = label
        shade(c, "DCEAF4")
        borders(c)
    for n, values in enumerate(rows):
        cells = t.add_row().cells
        for i, (value, width) in enumerate(zip(values, widths)):
            c = cells[i]
            c.width = Inches(width)
            c.text = str(value)
            if n % 2:
                shade(c, "F5F8FB")
            borders(c)
    for row in t.rows:
        for c in row.cells:
            c.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            for p in c.paragraphs:
                p.paragraph_format.space_after = Pt(0)
                p.paragraph_format.space_before = Pt(0)
                for run in p.runs:
                    run.font.name = "Microsoft JhengHei"
                    run.font.size = Pt(font_size)
    return t


def figure(doc, number, title, filename, explanation):
    sec = doc.add_section(WD_SECTION_START.NEW_PAGE)
    setup_section(sec, large=True)
    # The SVG already contains the numbered title; keep one title per page.
    intro = para(doc, f"圖 {number:02d}：{explanation}")
    intro.paragraph_format.space_after = Pt(10)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(0)
    file = DIAGRAMS / filename
    with Image.open(file) as im:
        w, h = im.size
    scale = min(15.0 / w, 9.6 / h)
    p.add_run().add_picture(str(file), width=Inches(w * scale), height=Inches(h * scale))


doc = Document()
setup_section(doc.sections[0])
styles = doc.styles
set_font(styles["Normal"], 10.5)
set_font(styles["Title"], 19, True)
title_ppr = styles["Title"].element.get_or_add_pPr()
for border in title_ppr.xpath("./w:pBdr"):
    title_ppr.remove(border)
set_font(styles["Heading 1"], 14, True)
set_font(styles["Heading 2"], 11.5, True)
set_font(styles["Caption"], 9)
styles["Normal"].paragraph_format.space_after = Pt(6)
styles["Normal"].paragraph_format.line_spacing = 1.25
styles["Heading 1"].paragraph_format.space_before = Pt(14)
styles["Heading 1"].paragraph_format.space_after = Pt(6)
styles["Heading 2"].paragraph_format.space_before = Pt(9)
styles["Heading 2"].paragraph_format.space_after = Pt(4)

doc.add_paragraph("AWS 容器化任務管理系統專題計劃書", "Title")
para(doc, "雲端工程師課程作業與轉職作品集｜2026 年 12 月 11 日更新")
para(doc, "預計於 2027 年 1 月 23 日前完成，每週可投入 18 小時。這份計劃書說明網站用途、雲端服務分工、實作進度、驗收方式與排程。")

heading(doc, "實作進度")
para(doc, "M0 已記錄主要技術決策。M1 已用 Docker Compose 在本機驗證會員註冊、登入、任務操作與重建容器後的資料保留。M2 已用測試重現建立任務時接受純空白標題的問題，並確認修正後測試通過。")
para(doc, "M3 進行中。三層 Terraform 設定已通過本機格式和語法檢查，Dynu 的兩種 DNS 記錄已測試可公開解析，包含 M2 修正的首版映像已在本機建置並通過 Trivy 人工掃描門檻。")
para(doc, "下一步是審查 Terraform 計畫並分層建立 AWS 環境，再驗證 HTTPS、網站連線和資料保存。目前尚未建立專題 AWS 資源、推送 ECR 或完成正式部署。")

heading(doc, "一　這個專題要做什麼")
para(doc, "這是一個可讓會員註冊、登入並管理待辦任務的網站。網站功能採用現成的開源軟體 Vikunja；專題重點是把它安穩地放到 AWS，讓程式變更能經過測試和安全檢查後自動部署，並能監控問題、通知維運者和處理失敗版本。")
para(doc, "成品要同時證明三件事：使用者能正常操作網站；資料在更新程式後仍存在；工程流程能阻止有問題的版本上線，並在部署後出錯時復原。這是模擬雲端工程師接手現有服務的工作，而非從零重寫待辦網站。")
para(doc, "完成後，參觀者可以透過瀏覽器體驗會員與任務功能；評審也能從程式庫、部署紀錄和驗收證據，看出網站如何建立、更新、監控與復原。專題會交付可重現的設定和操作說明，不只是一個可開啟的網址。")

heading(doc, "二　使用者會看到什麼").paragraph_format.page_break_before = True
bullet(doc, "會員可使用 Vikunja 既有功能註冊、登入、登出，並建立、查看、修改、完成或刪除自己的待辦任務。註冊功能保留；AWS 展示環境平時關閉自行註冊，驗收時短暫開啟，測試後再關閉。")
bullet(doc, "使用者的瀏覽器連到 AWS 的 ALB。ALB 將請求交給執行 Vikunja 的 ECS Fargate Task；程式從 RDS PostgreSQL 讀取或保存會員與任務資料，再把結果回傳。")
bullet(doc, "資料庫和應用容器分開，因此更新容器後，舊會員及任務應保持可用。本專題驗證會員與任務資料；任務中上傳圖片或檔案的功能不在本次實作與驗收範圍。")

heading(doc, "三　AWS 服務如何分工")
table(doc, ["部分", "用途與預計設定"], [
    ("VPC 與子網", "建立專案的 AWS 網路。ALB 與 Fargate 使用 Public Subnet；RDS 使用 Private Subnet。ALB 和 RDS 子網群組跨兩個可用區，但目前只有一個 Task、單一可用區資料庫。"),
    ("ALB、ECS Fargate", "ALB 是網站入口；Fargate 運行 Vikunja 容器。Task 有 Public IP，但 Security Group 僅允許 ALB 連入應用埠。目前規劃不設 NAT Gateway 或 Interface VPC Endpoint。"),
    ("RDS PostgreSQL", "保存會員與任務資料；不公開到網際網路，只接受 Fargate Task 的資料庫連線。"),
    ("ECR、SSM、IAM", "ECR 保存版本化映像。人員在 SSM Parameter Store 建立兩筆 Standard SecureString，保存資料庫密碼與應用金鑰。IAM Role 控制部署與 Task 權限。"),
    ("CloudWatch、SNS", "收集日誌和指標，觸發告警，透過 SNS 發送通知。"),
], [1.5, 5.25], 9)
para(doc, "若單一 Task 或 Single-AZ RDS 所在的可用區故障，網站仍可能中斷。對外登入與短暫開放註冊前須確認 HTTPS。已選用 Dynu 免費子網域，基本 DNS 記錄測試已通過。M3 仍需用實際的 DNS 驗證記錄取得 ACM 憑證，並在 ALB 驗證 HTTPS。")

heading(doc, "四　程式改動如何上線")
para(doc, "開發者先在本機用 Docker Compose 與 PostgreSQL 驗證網站，再於公開的 GitHub Repository 建立程式變更。GitHub Actions 對 Pull Request 執行格式、測試及依賴掃描；main 分支設定 Active Ruleset，要求 Pull Request 與必要檢查通過，檢查失敗時不得合併。")
para(doc, "合併後建置實際準備部署的 Docker 映像，以 Git Commit SHA 標記，並用 Trivy 掃描。發現可修補的高危或嚴重漏洞就阻擋推送與部署，其餘發現保留在完整報告供人工複核。通過後推送到 ECR，再更新 ECS Service。GitHub Actions 透過 GitHub OIDC 向 AWS STS 取得短期憑證，使用受限的部署 IAM Role。Task 自己的 Execution Role 用於拉映像、讀機密與送日誌。部署後由 ALB 和 ECS 健康檢查確認版本可用，失敗時由 ECS 回滾至前一個成功版本。")
para(doc, "專題會故意製造兩種不同失敗：一種是業務規則測試失敗，證明版本在部署前被阻擋；另一種是新 Task 健康檢查失敗，證明部署後能回到先前成功版本。")

heading(doc, "五　基礎架構、監控與資料安全")
para(doc, "Terraform 是必做項目，用程式碼管理主要 AWS 資源，留下格式檢查、驗證、計畫、套用與清理紀錄。設定分三層：Bootstrap 建立 S3 狀態儲存空間，Foundation 管理長期保留的網路與部署資源，Runtime 管理按需建立的網站運行資源。GitHub Actions 負責部署新的 ECS Task Definition。M4 要驗證再次執行 Terraform apply 後，ECS Service 仍運行 Actions 部署的版本。")
para(doc, "Terraform 透過 AWS Provider 管理資源，另向 S3 Backend 讀寫 state；S3 state 不負責建立資源。CloudWatch 收集應用日誌及 ALB／ECS 指標；指標可直接用於告警，若要對日誌中的錯誤告警，需先用 Logs Metric Filter 轉成指標。專題會選一個能重現的異常，讓 Alarm 進入 ALARM 並經 SNS 寄出通知。資料庫密碼不放進 Git；RDS 保持私有，Task 應用埠只接受 ALB Security Group。")

heading(doc, "六　個人展示方式與成本")
para(doc, "網站不必全天候在線。個人展示環境採東京 ap-northeast-1，規劃至少三個月內需要時可重新部署，每月約上線 20 小時。展示後保留 GitHub 原始碼、指定 ECR 映像、必要設定、Terraform state，以及最新可用的 RDS 手動快照；刪除 ALB、Task 與 RDS 執行個體。快照還原會建立新的資料庫執行個體，重開站時要更新 Endpoint、核對 state，再驗證舊會員和任務。第一次刪除原資料庫前，必須先完成隔離還原演練；未通過則保留原資料庫。關站與還原採人工程序，本期不開發完整自動化。")
para(doc, "三個月 AWS 費用粗估 US$15–40，個人預算預留 US$50–60，均未扣除贈送額度，也不是帳單上限。首次隔離還原演練可能短暫同時運行兩個 RDS，規格與時數確定後須重估費用。快照、映像與 state 在關站後仍可能計費；只把 RDS 按『停止』也會持續收儲存費，連續停止七天後可能自動啟動。這是個人經濟條件下的展示操作，不是模擬公司正式服務的功能需求。")

heading(doc, "七　完成時要交出什麼").paragraph_format.page_break_before = True
para(doc, "作品集將提供本機啟動方式、Terraform 設定、GitHub Actions 工作流程、五張架構與流程圖、部署及清理操作、成本紀錄，以及每項驗收的證據。以下 A–J 都要以實際操作或紀錄證明，不能只靠圖面或文字宣稱完成。")
table(doc, ["驗收", "要證明的結果"], [
    ("A　本機運行", "本機可啟動網站，完成註冊、登入與任務建立、查詢。"),
    ("B　AWS 運行", "可透過 ALB 使用網站；Task 應用埠不能由公開 IP 直接存取；RDS 不公開。"),
    ("C　資料持久化", "更新或替換容器後，舊會員仍可登入，原有任務仍在。"),
    ("D　正常 CI/CD", "程式修改經檢查、建置、推送與部署後成功上線。"),
    ("E　測試阻擋", "故意讓業務規則測試失敗，確認有問題的版本未部署。"),
    ("F　修復後部署", "修復同一錯誤後，測試通過且新版本成功部署。"),
    ("G　安全檢查", "掃描結果可讀，超過設定門檻的問題會阻止部署。"),
    ("H　異常告警", "可重現異常，使 CloudWatch Alarm 進入 ALARM 並透過 SNS 通知。"),
    ("I　部署後復原", "故意部署健康檢查失敗版本，確認 ECS 回到先前可用版本。"),
    ("J　Terraform", "主要資源的規劃、建立、修改與清理可重現，保留資料的步驟有紀錄。"),
], [1.55, 5.20], 9)

heading(doc, "八　架構與流程圖")
para(doc, "下列五張圖依序說明網站如何運作、網路和安全規則、程式發布、維運，以及個人展示環境的開關站方式。圖為目標設計，實作後仍須以實際設定核對。")

figure(doc, 1, "從瀏覽器到 AWS 服務協作", "01_end_to_end.png", "這張總覽圖沿著使用者請求，串起 ALB、Fargate、RDS 與 AWS 服務；下方補上部署權限及 Terraform 管理關係。")
figure(doc, 2, "網路位置與安全規則", "02_network.png", "單一 ALB 跨兩個 AZ。Task 與 Single-AZ RDS 各只有一份，圖中放在 AZ-A 作示意，實際位置以部署結果為準。")
figure(doc, 3, "CI/CD 與 IAM 權限", "03_delivery_identity.png", "PR 必過檢查限制合併；合併後掃描正式映像，通過才以 OIDC 權限部署到 ECS。")
figure(doc, 4, "Terraform 監控與故障復原", "04_operations_iac.png", "說明 Terraform 三層、S3 狀態和人工建立的 SSM 機密，並呈現規劃中的 CloudWatch 告警、SNS 通知與 ECS 回滾。")
figure(doc, 5, "按需開站與資料保留", "05_on_demand_lifecycle.png", "從快照重建資料庫後更新 Endpoint 並核對 state；首次刪除原資料庫前先完成還原演練。")

sec = doc.add_section(WD_SECTION_START.NEW_PAGE)
setup_section(sec, large=True)
heading(doc, "九　完成排程")
para(doc, "目標在 2027 年 1 月 23 日前完成，每週可投入 18 小時，期間約有 147 小時。M0–M6 是按工作順序命名的里程碑；預估必做工作 127 小時，另保留約 20 小時分散在各週處理排錯與重驗。這些是人工工作時間，與 AWS 每月上線約 20 小時的費用假設不同。")
schedule_rows = [
    ("11/27–12/01", "M0 定案", "固定 Vikunja；評估免費 HTTPS；定 Public Repo Ruleset、Terraform／Actions 分工及手動還原門檻。", "版本與決策紀錄；可審查的規劃。", "8"),
    ("11/27–12/10", "M1 本機", "Compose + PostgreSQL；驗證註冊、登入、任務操作及容器重建。", "本機說明；A 與 C 的本機證據。", "18"),
    ("12/11–12/18", "M2 測試", "跑既有測試；建立同一業務規則的失敗與修復案例。", "可重現的兩種測試結果。", "14"),
    ("12/19–01/03", "M3 AWS", "Terraform 建最小環境；實測免費 DNS、ACM 與 HTTPS；刪 RDS 前人工還原及核對 state。", "HTTPS 與最小部署；B、C、J 初步證據。", "30"),
    ("01/04–01/12", "M4 CI/CD", "啟用 Public Repo Ruleset；掃描正式映像；OIDC 部署；實測 Terraform apply 不回退。", "D、E、F、G 與版本不回退紀錄。", "24"),
    ("01/13–01/18", "M5 維運", "確認告警來源、SNS 通知；失敗部署回滾；重複人工關站還原程序。", "H、I、通知與手動還原證據。", "20"),
    ("01/19–01/23", "M6 交付", "整理 README、五張圖、操作與成本紀錄；依文件重做並檢查帳單。", "A–J 證據齊全，可供他人重現。", "13"),
    ("全程分散", "緩衝", "學習、權限與網路排錯、重跑測試、補足證據。", "使用時記錄原因及工時。", "20"),
    ("", "合計", "127 小時工作＋20 小時緩衝。", "", "147"),
]
table(doc, ["日期", "階段", "預定工作", "預計成果", "小時"], schedule_rows,
      [1.7, 1.4, 5.7, 5.1, 0.7], 11)
para(doc, "實際進度（2026 年 12 月 11 日）：M1、M2 已完成本機驗證，M3 已提前完成部分本機準備，正式 AWS 部署與驗收仍待執行。表內保留原預估日期和工時供後續對照。")
para(doc, "優先順序：先完成 A–J 必做驗收。本期不開發完整自動化關站／還原；第一次刪除原 RDS 前，手動還原、Endpoint 更新和 Terraform state 核對必須成功。")

doc.save(OUT)
print(OUT)
