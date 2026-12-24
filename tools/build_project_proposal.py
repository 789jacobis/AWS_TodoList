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
    for column, width in zip(t.columns, widths):
        column.width = Inches(width)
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
        row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        for c in row.cells:
            c.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            for p in c.paragraphs:
                p.paragraph_format.space_after = Pt(0)
                p.paragraph_format.space_before = Pt(0)
                p.paragraph_format.line_spacing = 1.10
                for run in p.runs:
                    run.font.name = "Microsoft JhengHei"
                    run.font.size = Pt(font_size)
    return t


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

def read_table(relative_path, header):
    """Read the project table with the given first column heading."""
    lines = (ROOT / relative_path).read_text(encoding="utf-8").splitlines()
    start = next(i for i, line in enumerate(lines) if line.startswith(f"| {header} |"))
    rows = []
    for line in lines[start:]:
        if not line.startswith("|"):
            break
        cells = [cell.strip().replace("**", "").replace("`", "") for cell in line.strip("|").split("|")]
        rows.append(cells)
    return rows[0], rows[2:]


def picture(doc, filename, max_width, max_height):
    path = DIAGRAMS / filename
    with Image.open(path) as image:
        width, height = image.size
    scale = min(max_width / width, max_height / height)
    paragraph = doc.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.add_run().add_picture(str(path), width=Inches(width * scale))


doc.add_paragraph("AWS 容器化任務管理系統專題計劃書", "Title")
para(doc, "雲端工程師課程作業與轉職作品集，2026 年 12 月 24 日更新")
para(doc, "第一階段以單台 EC2 交付網站與九項維運驗收，目標為 2027 年 1 月 23 日前完成。每週可投入 18 小時。")

heading(doc, "專題要展示什麼")
para(doc, "本專題使用開源的 Vikunja，讓使用者註冊、登入及管理待辦任務。實作重點是把網站部署到 AWS，建立測試與發布流程，再演練故障、回滾與資料還原。")
table(doc, ["架構階段", "計畫與交付條件"], [
    ("第一階段必做", "單台 EC2 用 Docker Compose 運行 Caddy、Vikunja、PostgreSQL。使用加密 EBS、HTTPS、Terraform、IAM、CI/CD、Trivy、CloudWatch／SNS 和 S3 備份，完成九項驗收。"),
    ("第二階段選做", "第一階段驗收後，再視時間和成本遷移至 ECS Fargate、私有 RDS 和 ALB，並比較成本、維護工作與可擴展性。"),
], [1.50, 5.25], 10.5)

heading(doc, "目前進度")
table(doc, ["里程碑", "已完成及待驗證"], [
    ("M1 本機環境", "已驗收。Docker Compose 啟動網站與 PostgreSQL，重建網站容器後原任務仍在。已保存三張驗收圖。"),
    ("M2 自動化測試", "已驗收。修正建立任務時接受純空白標題的問題，同一測試修正前失敗、修正後通過。已保存兩張驗收圖。"),
    ("M3 部署準備", "首版自訂映像已本機建置並人工掃描，既有進階 Terraform 宣告有本機檢查紀錄。EC2 方案的實作與雲端驗收待開始。"),
], [1.50, 5.25], 10.5)
para(doc, "研究案例包括 Vikunja #2220 容器健康檢查、#4229 資料庫啟動時序，以及 #3258 更新後網站看不到原任務。驗收對應網站健康、資料庫就緒、升級後登入查原任務與復原。")

heading(doc, "第一階段部署、資料與憑證").paragraph_format.page_break_before = True
para(doc, "在東京區部署單台 Linux x86 EC2。瀏覽器透過 Dynu 和 Caddy HTTPS 連到 Vikunja，資料庫在 Compose 內部網路。Security Group 公開入站僅 80／443，主機管理使用 SSM，機密由 SSM SecureString 保存。展出期間平時關閉自行註冊，驗收時先確認 HTTPS 再短暫開啟。")
para(doc, "先驗證掛載的 EBS 是預期的資料卷，再啟動 Compose。PostgreSQL 資料 volume 與 Caddy 的 /data、/config 分開保存於同一顆獨立加密 EBS。缺卷或錯卷時應停止啟動。EC2 在同一 AZ 換機時，先讓原主機停止寫入，再把原資料卷掛到新 EC2，驗證舊任務與原憑證資料。")
para(doc, "上線期間每日做 PostgreSQL 一致性備份。用 pg_dump 輸出邏輯備份，驗證檔案可讀及校驗和，保存到私有加密 S3。更新或切換前停寫並取得最後一份備份。EBS 快照前乾淨關閉 PostgreSQL 與 Caddy，再卸載或停機。以隔離資料庫還原 S3 備份，登入查既有任務並記錄時間。")
para(doc, "GitHub Actions 先測試，再建置及掃描映像，通過後推送到 ECR；以 OIDC 短期憑證及限定的 SSM 部署文件發布指定 digest。更新後驗證健康與原任務。若資料庫結構已改變，先確認舊映像相容再回滾，必要時以隔離備份還原驗證後處理。")
para(doc, "CloudWatch 收集日誌、健康與磁碟指標，至少一項異常要實測發送 SNS 通知。AWS Budgets 另設預算提醒，展示後核對 EC2 停機與保留資源。")

heading(doc, "各 Terraform state 的管理範圍")
table(doc, ["Root", "專屬資源"], [
    ("Bootstrap", "共用 S3 state bucket，本機保存並保護 Bootstrap 自己的 state。"),
    ("Shared", "VPC、子網、路由、ECR、專題預算；引用既有 OIDC Provider。"),
    ("Classic Data", "獨立資料 EBS 與私有備份 bucket。"),
    ("Classic Runtime", "EC2、EBS 掛載關係、Security Group、IAM、SSM 部署文件及監控。"),
], [1.62, 5.13], 9.5)
para(doc, "各 root 使用獨立 state 與鎖。既有 ECS Foundation 同時宣告 VPC 與 ECR，保留為第二階段待調整的基線；啟動進階架構前，先改成引用 Shared 的既有資源。")

section = doc.add_section(WD_SECTION_START.NEW_PAGE)
setup_section(section, large=True)
heading(doc, "第一階段九項必做驗收")
headers, rows = read_table("docs/CLASSIC_ACCEPTANCE.md", "編號")
table(doc, headers, rows, [0.72, 2.87, 8.33, 3.12], 12)
para(doc, "M1、M2 是本機證據。各項雲端驗收以本表所列的實測結果認定。")

section = doc.add_section(WD_SECTION_START.NEW_PAGE)
setup_section(section, large=True)
heading(doc, "第一階段架構圖")
para(doc, "單台 EC2 上的應用、資料卷與備份各有不同的生命週期。換機時沿用原卷；資料無法從原卷讀取時，依已驗證的備份程序復原。")
picture(doc, "classic_ec2.png", 14.9, 9.0)

section = doc.add_section(WD_SECTION_START.NEW_PAGE)
setup_section(section, landscape=True)
heading(doc, "交付排程與成本")
para(doc, "從 12 月 24 日起約有 80 小時，包括 70 小時工作和 10 小時排錯。1 月 6 日須確認最小 EC2 環境可透過 HTTPS 登入、重啟後可查到原任務。")
headers, rows = read_table("docs/PROJECT_SCHEDULE.md", "日期")
table(doc, headers, rows, [1.28, 1.60, 5.12, 0.95, 0.95], 10.5)
heading(doc, "展示費用與停機方式", 2)
para(doc, "以東京區 t3.small、動態 IPv4 及 36 GiB gp3 EBS 整月保留估計。下列為基礎小計、未扣贈送額度，S3、快照、監控、映像與流量另計。進階費用以展示後刪除運行層的既有方案比較。")
headers, rows = read_table("docs/AWS_DEMO_RESOURCE_PLAN.md", "每月上線時間")
table(doc, headers, rows, [2.35, 3.80, 3.75], 10.5)
para(doc, "展示後停止應用寫入，核對備份，乾淨停機並保留加密資料卷。再次啟用後核對 DNS、HTTPS 與原任務。")

section = doc.add_section(WD_SECTION_START.NEW_PAGE)
setup_section(section, large=True)
heading(doc, "第二階段選做遷移")
para(doc, "第一階段通過後才依成本與時間決定。以同一版 Vikunja 和 PostgreSQL 17 相容備份演練私有 RDS，驗證 TLS 與資料後再切換至 ECS Fargate、ALB 與 ACM。")
para(doc, "正式切換前停寫並取最終備份。驗證既有帳號及原任務，確認後才切換 DNS。保留舊 EC2 及備份供回退；RDS 開始接受正式寫入後，回退需先處理新增資料。")
para(doc, "既有進階架構圖作規劃參考。實作前先確認 shared 的資源由原擁有者管理，依遷移結果比較成本、維護負擔與擴展性。")
picture(doc, "01_end_to_end.png", 14.5, 8.65)

doc.save(OUT)
print(OUT)
