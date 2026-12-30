"""Build the public-facing project proposal from the current plan and diagrams."""

from pathlib import Path
from PIL import Image
from docx import Document
from docx.enum.section import WD_ORIENT, WD_SECTION_START
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.shared import Inches, Pt, RGBColor


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "AWS_任務管理專題計劃書.docx"
DIAGRAMS = ROOT / "diagrams"
REPOSITORY = "https://github.com/789jacobis/AWS_TodoList"
EVIDENCE = REPOSITORY + "/blob/main/docs/M1_M2_TEST_EVIDENCE.md"
EC2_EVIDENCE = REPOSITORY + "/blob/main/docs/M3_EC2_TERRAFORM.md#m35-首次上線與停機驗證"
CHAPTERS = (
    "專題簡介與交付目標",
    "專題從頭到尾怎麼做",
    "目前進度與下一步",
    "A1～A9 驗收標準",
    "第一階段架構與運作方式",
    "排程、成本與交付物",
    "第二階段選做遷移",
)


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


def heading(doc, text, level=1):
    return doc.add_heading(text, level=level)


def chapter(doc, number):
    paragraph = heading(doc, f"{number}. {CHAPTERS[number - 1]}")
    start = OxmlElement("w:bookmarkStart")
    start.set(qn("w:id"), str(number))
    start.set(qn("w:name"), f"Chapter{number}")
    end = OxmlElement("w:bookmarkEnd")
    end.set(qn("w:id"), str(number))
    paragraph._p.insert(1, start)
    paragraph._p.append(end)


def link(paragraph, label, target):
    element = OxmlElement("w:hyperlink")
    if target.startswith("#"):
        element.set(qn("w:anchor"), target[1:])
    else:
        element.set(qn("r:id"), paragraph.part.relate_to(target, RT.HYPERLINK, is_external=True))
    run = OxmlElement("w:r")
    properties = OxmlElement("w:rPr")
    color = OxmlElement("w:color")
    color.set(qn("w:val"), "235981")
    underline = OxmlElement("w:u")
    underline.set(qn("w:val"), "single")
    properties.extend((color, underline))
    run.append(properties)
    text = OxmlElement("w:t")
    text.text = label
    run.append(text)
    element.append(run)
    paragraph._p.append(element)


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
set_font(styles["Subtitle"], 10.5, True)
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
para(doc, "雲端工程師課程作業與轉職作品集")

para(doc, "目錄", "Subtitle")
for numbers in ((1, 2, 3), (4, 5, 6), (7,)):
    index = doc.add_paragraph()
    for position, number in enumerate(numbers):
        if position:
            index.add_run("　")
        link(index, f"{number}. {CHAPTERS[number - 1]}", f"#Chapter{number}")

chapter(doc, 1)
para(doc, "本專題以開源的 Vikunja 建立待辦任務網站。使用者可以註冊、登入、新增、編輯與完成任務。展示平時關閉自行註冊，驗收時確認 HTTPS 可用後再短暫開啟。")
para(doc, "第一階段在 AWS 上用一台 EC2（雲端主機）運行網站與資料庫。要展示的是如何從本機測試走到線上部署，並證明新版能安全發布、異常會通知、任務資料能還原。交付目標為 2027 年 1 月 23 日前完成九項維運驗收。")

chapter(doc, 2)
para(doc, "M 代表工作里程碑。先在 M0 確認架構、交付範圍、費用與期限，再依序完成 M1～M6。")
headers, rows = read_table("docs/PROJECT_SCHEDULE.md", "里程碑")
milestones = rows[1:]
milestones[3][1] = "程式合併前先通過測試，掃描合格的版本才自動上線。"
table(doc, headers, milestones, [1.93, 4.82], 10.5)

setup_section(doc.add_section(WD_SECTION_START.NEW_PAGE), landscape=True)
chapter(doc, 3)
para(doc, "截至 2026 年 12 月 28 日，M1、M2 已完成本機驗證，M3.5 已在 AWS 首次上線。已驗證加密資料碟自動掛載、掃描合格的映像部署，以及公網 HTTPS 和健康檢查。展示後已停止 EC2，並保留資料碟。")
p = para(doc, "M1 已驗證重建網站容器後任務仍在。")
link(p, "查看 M1 驗收圖說", EVIDENCE + "#m1-evidence")
p = para(doc, "M2 已修正系統接受純空白任務標題的問題，並用同一項測試記錄修正前失敗、修正後通過。")
link(p, "查看 M2 驗收圖說", EVIDENCE + "#m2-evidence")
heading(doc, "M3 首次部署的六個步驟", 2)
headers, rows = read_table("docs/PROJECT_SCHEDULE.md", "步驟")
table(doc, headers, rows, [2.22, 5.78, 1.90], 10.5)
p = para(doc, "下一步是 M3.6。重新開站後，以測試帳號登入並建立任務，重啟後核對原任務與憑證。")
link(p, "查看 M3.5 上線與停機紀錄", EC2_EVIDENCE)

setup_section(doc.add_section(WD_SECTION_START.NEW_PAGE), landscape=True)
chapter(doc, 4)
para(doc, "里程碑回答現在做到哪一步。驗收項目則說明怎樣算通過、需要哪些證據。雲端項目依實際部署和演練的結果認定。表中的 PR 指程式碼合併請求，digest 是用來核對容器映像版本的識別碼。")
headers, rows = read_table("docs/CLASSIC_ACCEPTANCE.md", "編號")
table(doc, headers, rows, [0.52, 1.83, 5.52, 2.03], 9.5)
para(doc, "A3 驗證換主機時能否沿用原資料碟和憑證。A7 假設原資料碟不可用，驗證備份能否還原。")

setup_section(doc.add_section(WD_SECTION_START.NEW_PAGE), large=True)
chapter(doc, 5)
heading(doc, "網站怎麼運行", 2)
para(doc, "下圖從使用者瀏覽器開始。Dynu 把網址指向東京區的 EC2，Caddy 處理 HTTPS 並把請求交給 Vikunja，Vikunja 再讀寫 PostgreSQL。三個服務以 Docker Compose 在同一台主機上分容器運行。圖中也標出部署、告警、備份與 Terraform 的管理範圍。")
picture(doc, "classic_ec2.png", 14.0, 8.25)
para(doc, "第一階段架構總覽", "Caption")

setup_section(doc.add_section(WD_SECTION_START.NEW_PAGE), landscape=True)
heading(doc, "網路、發布與故障復原", 2)
para(doc, "公開網路只接受網站用的 80／443，資料庫透過容器內部網路連線。主機管理走 AWS Systems Manager（SSM），資料庫密碼和應用簽章金鑰由 SSM SecureString 保存。")
para(doc, "首次上線已由操作者部署通過 Trivy 掃描的映像。M4 將由 GitHub Actions 執行自動測試與掃描，通過才推到 Amazon ECR，再透過 OIDC 取得短期 AWS 權限，用 SSM 發布同一份映像。")
para(doc, "PostgreSQL 資料與 Caddy 憑證分存在同一顆加密資料碟的不同目錄。啟動前先驗證掛載。同一可用區換機時可掛回原碟。M5 將用 pg_dump 備份至私有 S3，並在隔離資料庫演練還原。製作磁碟快照前先停寫、正常關閉服務。")
para(doc, "M5 將使用 CloudWatch 與 SNS 驗證異常通知，並核對 AWS Budgets 的費用門檻。發布後會檢查網站與原任務。若功能失敗，先確認舊版與資料庫相容，再回到前一個可用版本。")
heading(doc, "Terraform 如何分管 AWS 資源", 2)
para(doc, "Terraform 用 State 記錄自己管理的資源。各層保存獨立的 State，讓主機換機時能保留原資料碟。")
table(doc, ["管理層", "第一階段負責的資源"], [
    ("Bootstrap", "保存 Terraform State 的 S3 bucket。Bootstrap 的 State 另在本機妥善保存。"),
    ("Shared", "網路、路由及共用 ECR 已部署。專題預算待設定。"),
    ("Classic Data", "EBS 資料碟已部署。私有 S3 備份空間待建立。"),
    ("Classic Runtime", "已部署 EC2、資料碟掛接、網路規則、IAM 及 SSM 管理。自動部署與監控待實作。"),
], [2.10, 7.80], 10.5)

setup_section(doc.add_section(WD_SECTION_START.NEW_PAGE), landscape=True)
chapter(doc, 6)
para(doc, "第一階段預計投入 70 小時工作與 10 小時排錯。2027 年 1 月 6 日檢查最小網站是否可經 HTTPS 登入並在重啟後查到原任務，1 月 23 日前完成 A1～A9 和交付。")
headers, rows = read_table("docs/PROJECT_SCHEDULE.md", "日期")
table(doc, headers, rows, [1.12, 2.02, 4.54, 1.11, 1.11], 9.5)
heading(doc, "展示費用", 2)
para(doc, "以東京區 t3.small、開機期間的動態 IPv4 和整月保留 36 GiB EBS 估算。金額未扣贈送額度，另計 S3、快照、監控、映像儲存和流量。")
headers, rows = read_table("docs/AWS_DEMO_RESOURCE_PLAN.md", "每月上線時間")
table(doc, headers[:2], [row[:2] for row in rows], [2.51, 7.39], 9.5)
para(doc, "展示後已正常關閉服務與 EC2，保留資料碟、映像、機密與部署狀態。若整月停機，兩顆 EBS 合計約 US$3.46，其他儲存用量另計。")
heading(doc, "交付物與閱讀入口", 2)
p = para(doc, "交付網站展示、架構圖、Terraform 設定、GitHub Actions 流程、A1～A9 驗收證據，以及操作、停機和成本紀錄。可先看專案首頁，再依驗收項目查證。")
link(p, "開啟 GitHub README", REPOSITORY + "#readme")

setup_section(doc.add_section(WD_SECTION_START.NEW_PAGE), large=True)
chapter(doc, 7)
para(doc, "第一階段驗收後，再依剩餘時間與預算決定是否遷移。候選架構把 Vikunja 移至 ECS Fargate、資料庫移至私有 RDS，並由 ALB 搭配 ACM 憑證提供 HTTPS。遷移前先核對 Terraform 的共用資源歸屬。")
para(doc, "使用相容的 PostgreSQL 備份演練還原。切換前暫停寫入，核對原帳號和任務後再更新 DNS。保留原 EC2 與備份供回退，若新站已接受寫入，回退前需先處理新資料。比較項目包括實際費用、維護工時與擴展能力。")
para(doc, "下方沿用進階架構的總覽圖。從瀏覽器和 ALB 開始，畫出遷移後網站與資料庫的請求路徑，也列出發布、監控及 Terraform 的流程。")
picture(doc, "01_end_to_end.png", 14.0, 8.1)
para(doc, "進階架構圖 01　第二階段 ECS Fargate、RDS 與 ALB 的候選架構", "Caption")

doc.save(OUT)
print(OUT)
