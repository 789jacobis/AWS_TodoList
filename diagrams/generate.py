"""Generate the editable AWS project flowcharts as SVG files."""

from html import escape
from pathlib import Path

OUT = Path(__file__).parent

CSS = """
  text { font-family: 'Noto Sans TC', 'Microsoft JhengHei', sans-serif; fill: #17324d; }
  .title { font-size: 38px; font-weight: 700; }
  .subtitle { font-size: 23px; fill: #4c6475; }
  .section { font-size: 27px; font-weight: 700; }
  .node-title { font-size: 25px; font-weight: 700; }
  .node-body { font-size: 20px; }
  .note { font-size: 20px; }
  .small { font-size: 18px; }
  .tiny { font-size: 16px; }
  .node { stroke: #789bb3; stroke-width: 2.5; }
  .blue { fill: #eaf3fa; }.green { fill: #eaf5ed; }
  .amber { fill: #fff1df; }.gray { fill: #f2f5f7; }
  .outline { fill: #fbfdff; stroke: #416784; stroke-width: 3; }
  .subnet { fill: #f6fafd; stroke: #a9c2d1; stroke-width: 2; }
  .private { fill: #f2f8f3; stroke: #a7c5ac; stroke-width: 2; }
  .data { fill: none; stroke: #315d7a; stroke-width: 4; marker-end: url(#arrow); }
  .control { fill: none; stroke: #65569b; stroke-width: 4; marker-end: url(#purple-arrow); }
  .manage { fill: none; stroke: #23754e; stroke-width: 4; stroke-dasharray: 13 9; marker-end: url(#green-arrow); }
  .optional { fill: none; stroke: #8b9cab; stroke-width: 3; stroke-dasharray: 10 8; marker-end: url(#gray-arrow); }
"""


class Diagram:
    def __init__(self, title, subtitle, width=2000, height=1350):
        self.title, self.subtitle, self.width, self.height = title, subtitle, width, height
        self.items = []

    def raw(self, s):
        self.items.append(s)

    def rect(self, x, y, w, h, css='node blue', r=15, dashed=False):
        dash = ' stroke-dasharray="10 8"' if dashed else ''
        self.raw(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" class="{css}"{dash}/>')

    def text(self, x, y, s, css='note', anchor='start'):
        self.raw(f'<text x="{x}" y="{y}" class="{css}" text-anchor="{anchor}">{escape(s)}</text>')

    def node(self, x, y, w, h, title, lines=(), color='blue', dashed=False, title_size='node-title'):
        self.rect(x, y, w, h, f'node {color}', dashed=dashed)
        cx = x + w/2
        n = len(lines)
        base = y + h/2 - (n*28)/2 + 4
        self.text(cx, base, title, title_size, 'middle')
        for i, line in enumerate(lines):
            self.text(cx, base+32+i*26, line, 'node-body', 'middle')

    def line(self, path, kind='data'):
        self.raw(f'<path d="{path}" class="{kind}"/>')

    def rule(self, x1, y1, x2, y2, color='#cbd9e2', width=2):
        self.raw(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="{width}"/>')

    def save(self, name):
        pre = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{self.width}" height="{self.height}" viewBox="0 0 {self.width} {self.height}" role="img">
<title>{escape(self.title)}</title><desc>{escape(self.subtitle)}</desc>
<defs>
<marker id="arrow" markerWidth="12" markerHeight="12" refX="10" refY="6" orient="auto"><path d="M1 1 L11 6 L1 11 Z" fill="#315d7a"/></marker>
<marker id="purple-arrow" markerWidth="12" markerHeight="12" refX="10" refY="6" orient="auto"><path d="M1 1 L11 6 L1 11 Z" fill="#65569b"/></marker>
<marker id="green-arrow" markerWidth="12" markerHeight="12" refX="10" refY="6" orient="auto"><path d="M1 1 L11 6 L1 11 Z" fill="#23754e"/></marker>
<marker id="gray-arrow" markerWidth="12" markerHeight="12" refX="10" refY="6" orient="auto"><path d="M1 1 L11 6 L1 11 Z" fill="#8b9cab"/></marker>
<style>{CSS}</style></defs><rect width="{self.width}" height="{self.height}" fill="white"/>
<text x="70" y="65" class="title">{escape(self.title)}</text>
<text x="70" y="103" class="subtitle">{escape(self.subtitle)}</text>
'''
        (OUT / name).write_text(pre + '\n'.join(self.items) + '\n</svg>\n', encoding='utf-8')


def delivery():
    d = Diagram('03 CI CD 與 IAM 權限', 'PR 必過檢查、正式映像掃描、GitHub OIDC 短期憑證與部署。圖為待實作流程。', 2100, 1370)
    d.text(70, 175, 'Pull Request 品質閘門', 'section')
    d.rect(65, 200, 1970, 365, 'outline', 20)
    d.node(95, 270, 250, 125, '程式變更', ['分支與 Pull Request'], 'blue')
    d.node(420, 270, 340, 125, 'PR 檢查', ['格式／測試／依賴掃描', '展示業務規則失敗'], 'blue')
    d.node(835, 270, 275, 125, '品質閘門', ['必要檢查全部通過？'], 'amber')
    d.node(1190, 270, 300, 125, 'Branch Ruleset', ['限制合併至部署分支', '必過檢查不得略過'], 'blue')
    d.node(1570, 270, 300, 125, '合併', ['觸發部署工作流程'], 'green')
    d.node(1190, 430, 300, 95, '停止', ['檢查失敗；不能合併'], 'amber')
    d.line('M345 332 H420')
    d.line('M760 332 H835')
    d.line('M1110 332 H1190')
    d.line('M1490 332 H1570')
    d.line('M970 395 V477 H1190')
    d.text(1115, 304, '通過', 'small')
    d.text(990, 453, '失敗', 'small')

    d.text(70, 625, '建置與部署', 'section')
    d.rect(65, 650, 1970, 270, 'outline', 20)
    d.node(95, 715, 250, 130, 'Docker 建置', ['以 Commit SHA 標記'], 'blue')
    d.node(405, 715, 270, 130, '正式 Image 掃描', ['針對此次建置的映像'], 'blue')
    d.node(735, 715, 250, 130, '掃描閘門', ['不合格則停止部署'], 'amber')
    d.node(1045, 715, 250, 130, 'Amazon ECR', ['儲存已掃描映像'], 'blue')
    d.node(1355, 715, 280, 130, 'ECS 更新', ['固定映像版本／digest'], 'blue')
    d.node(1695, 715, 280, 130, '健康檢查', ['成功或回滾；見圖 04'], 'green')
    for a, b in [(345,405), (675,735), (985,1045), (1295,1355), (1635,1695)]:
        d.line(f'M{a} 780 H{b}')
    d.line('M1720 395 V610 H220 V715')

    d.text(70, 985, 'AWS 身分與權限路徑', 'section')
    d.rect(65, 1010, 1970, 270, 'outline', 20)
    d.node(105, 1075, 275, 115, 'Actions CD Job', ['請求 OIDC token'], 'blue')
    d.node(470, 1075, 280, 115, 'GitHub OIDC', ['含 repo／branch 身分'], 'blue')
    d.node(840, 1075, 265, 115, 'AWS STS', ['交換短期憑證'], 'blue')
    d.node(1195, 1075, 290, 115, '部署用 IAM Role', ['ECR push、ECS update'], 'green')
    d.node(1575, 1075, 375, 115, 'Task Execution Role', ['Task 拉 ECR、讀機密、送日誌', '與部署 Role 分開'], 'gray')
    d.line('M380 1132 H470', 'control')
    d.line('M750 1132 H840', 'control')
    d.line('M1105 1132 H1195', 'control')
    d.line('M1340 1075 V935 H1170 V845', 'control')
    d.line('M1725 1075 V945 H1495 V845', 'optional')
    d.rule(70, 1310, 2030, 1310)
    d.text(75, 1344, '權限與網路分開驗證：STS 的 AssumeRoleWithWebIdentity 提供短期憑證；Task 的路由讓它到達 ECR、機密與日誌服務。', 'small')
    d.save('03_delivery_identity.svg')


def operations():
    d = Diagram('04 Terraform 監控與故障復原', 'Terraform 分別管理 AWS 資源與讀寫 state；告警來源、通知及部署後回滾。圖為待實作流程。', 2100, 1600)
    d.text(70, 170, 'Terraform 管理的資源', 'section')
    d.rect(65, 195, 1970, 600, 'outline', 20)
    d.node(95, 265, 310, 115, 'Terraform 指令', ['fmt → validate → plan', '審查後 apply'], 'green')
    d.node(500, 265, 340, 115, 'S3 State Backend', ['Foundation／Runtime 分開存放', '加密、版本保留、鎖定'], 'gray')
    d.line('M405 300 H500', 'manage')
    d.line('M500 350 H405', 'manage')
    d.text(422, 278, '寫入', 'tiny')
    d.text(422, 387, '讀取', 'tiny')
    d.rect(895, 287, 1085, 450, 'outline', 18, dashed=True)
    d.text(925, 283, '管理範圍', 'section')
    d.node(920, 315, 320, 105, 'VPC／Subnets', ['Routes、IGW、Security Groups'], 'blue')
    d.node(1295, 315, 305, 105, 'ALB', ['Listener、Target Group'], 'blue')
    d.node(1660, 315, 305, 105, 'ECS Fargate', ['Service、Task Definition'], 'blue')
    d.node(920, 465, 320, 105, 'RDS PostgreSQL', ['DB Subnet Group'], 'blue')
    d.node(1295, 465, 305, 105, 'ECR', ['映像儲存庫'], 'blue')
    d.node(1660, 465, 305, 105, 'IAM Roles', ['引用既有 GitHub OIDC Provider'], 'blue')
    d.node(920, 615, 320, 105, 'ECS Cluster', ['Foundation 保留'], 'blue')
    d.node(1295, 615, 305, 105, 'CloudWatch', ['Logs、Metrics、Alarm'], 'blue')
    d.node(1660, 615, 305, 105, 'SNS', ['Email 訂閱'], 'blue')
    d.line('M405 365 V410 H875 V365 H895', 'manage')
    d.text(455, 789, 'Terraform 透過 AWS Provider 建立／修改右側資源；S3 State 只保存狀態。', 'small')
    d.node(95, 430, 745, 105, 'SSM Parameter Store', ['人員建立兩筆 SecureString；Terraform 與 ECS 引用'], 'gray')
    d.text(115, 590, 'Bootstrap 建立 S3 bucket，自用 state 存本機。', 'note')
    d.text(115, 626, 'Foundation 保留網路、ECR、IAM、ECS Cluster。', 'note')
    d.text(115, 662, 'Runtime 建立 ALB、ECS Service、RDS 與日誌群組。', 'note')
    d.text(115, 698, 'CloudWatch 告警與 SNS 於 M5 實作。', 'note')

    d.text(70, 865, '監控與通知', 'section')
    d.rect(65, 890, 1970, 310, 'outline', 20)
    d.node(95, 940, 310, 105, 'Vikunja 錯誤日誌', ['CloudWatch Logs'], 'gray')
    d.node(475, 940, 320, 105, 'Logs Metric Filter', ['需要日誌告警時才建立'], 'gray')
    d.node(475, 1070, 320, 100, 'ALB／ECS 指標', ['可直接設定指標告警'], 'gray')
    d.node(950, 990, 320, 110, 'CloudWatch Alarm', ['選一個可重現異常'], 'amber')
    d.node(1350, 990, 260, 110, 'Amazon SNS', ['傳送通知'], 'blue')
    d.node(1690, 990, 260, 110, 'Email／維運者', ['確認收到並排查'], 'green')
    d.line('M405 992 H475')
    d.line('M795 992 H900 V1025 H950')
    d.line('M795 1120 H900 V1070 H950')
    d.line('M1270 1045 H1350')
    d.line('M1610 1045 H1690')

    d.text(70, 1250, '部署後失敗與回滾', 'section')
    d.rect(65, 1275, 1970, 240, 'outline', 20)
    d.node(95, 1340, 330, 115, 'ECS 新版本', ['Task 啟動／健康檢查'], 'blue')
    d.node(510, 1340, 350, 115, '部署失敗偵測', ['Circuit Breaker', '需先有成功完成的版本'], 'amber')
    d.node(945, 1340, 335, 115, '自動回滾', ['回到前一成功版本'], 'green')
    d.node(1365, 1340, 340, 115, 'ALB 再次驗證', ['網站可用、資料仍在 RDS'], 'green')
    d.line('M425 1398 H510')
    d.line('M860 1398 H945')
    d.line('M1280 1398 H1365')
    d.text(1765, 1365, '與 PR 測試', 'small')
    d.text(1765, 1394, '失敗阻擋是', 'small')
    d.text(1765, 1423, '不同情境。', 'small')
    d.save('04_operations_iac.svg')


def on_demand_lifecycle():
    d = Diagram('05 按需開站與資料保留',
                '個人展示環境的成本操作；不屬於專題的正式服務功能驗收。三個月內需要時可重新部署。',
                2100, 1560)
    d.text(70, 170, '① 保留的基礎與資料', 'section')
    d.rect(65, 195, 1970, 230, 'outline', 20)
    d.node(105, 255, 405, 110, '基礎層', ['VPC／Subnet／IGW／SG', 'IAM／OIDC、ECS Cluster'], 'blue')
    d.node(615, 255, 405, 110, '程式與設定', ['GitHub、ECR 指定映像', 'SSM 機密、S3 Terraform state'], 'blue')
    d.node(1125, 255, 405, 110, '資料保留', ['最新可用的 RDS 手動快照', '舊會員與任務資料'], 'green')
    d.node(1640, 255, 340, 110, '持續費用', ['快照、映像與少量儲存', '仍須追蹤帳單'], 'amber')
    d.text(105, 400, '上方是關站後的保留清單；不是服務呼叫順序。', 'small')

    d.text(70, 500, '② 需要展示時：開站', 'section')
    d.rect(65, 525, 1970, 310, 'outline', 20)
    d.node(95, 600, 335, 130, '選定版本與快照', ['確認映像與快照 Available'], 'gray')
    d.node(475, 600, 335, 130, '還原 RDS', ['建立新的 DB Instance'], 'green')
    d.node(855, 600, 335, 130, '更新端點與 state', ['新 Endpoint 交給 Vikunja', '核對 Terraform state'], 'amber')
    d.node(1235, 600, 335, 130, '部署運行層', ['Terraform 建 ALB／ECS', '啟用 Task 與告警'], 'blue')
    d.node(1615, 600, 335, 130, '驗證服務', ['舊會員登入、任務仍在', '註冊平時關閉'], 'green')
    for a, b in [(430,475), (810,855), (1190,1235), (1570,1615)]:
        d.line(f'M{a} 665 H{b}')

    d.text(70, 900, '③ 展示結束：關站', 'section')
    d.rect(65, 925, 1970, 315, 'outline', 20)
    d.node(95, 1000, 335, 130, '停止新寫入', ['保存驗收證據'], 'gray')
    d.node(475, 1000, 335, 130, '建立手動快照', ['等待 Available；記錄 ID'], 'green')
    d.node(855, 1000, 335, 130, '首次刪除前還原', ['隔離演練資料與端點', '核對 Terraform state'], 'amber')
    d.node(1235, 1000, 335, 130, '清理運行層', ['演練通過後才刪 RDS', '刪 ECS／Task／ALB'], 'amber')
    d.node(1615, 1000, 335, 130, '檢查保留與費用', ['保留快照及指定映像', '檢查無運行資源遺留'], 'green')
    for a, b in [(430,475), (810,855), (1190,1235), (1570,1615)]:
        d.line(f'M{a} 1065 H{b}')
    d.text(70, 1285, '若還原、資料、端點或 state 核對失敗，保留原 RDS 並排查；不得直接刪除。', 'note')
    d.text(70, 1340, '下次需要展示時，從保留的基礎、映像與最新快照重新開站。', 'note')
    d.text(70, 1390, 'RDS 只按「停止」仍會收儲存費，連續停止七天後可能自動啟動；跨週關站規劃快照加刪除。', 'note')
    d.text(70, 1440, '預算假設：東京區域，單一 Task／Single-AZ RDS，每月約上線 20 小時；三個月粗估 US$15–40，非帳單上限。', 'note')
    d.save('05_on_demand_lifecycle.svg')


def collaboration():
    d = Diagram('01 從瀏覽器到 AWS 服務協作',
                '主線是使用者請求；下方分別顯示 Task 出站、部署權限與 Terraform 管理。圖為待實作設計。',
                2300, 1770)

    # The top band is the request path. The VPC and subnet rectangles are
    # placement boundaries; arrows between nodes are actual traffic.
    d.text(70, 165, '① 使用者請求與資料', 'section')
    d.rect(330, 195, 1580, 440, 'outline', 22)
    d.text(355, 235, 'AWS VPC', 'section')
    d.rect(390, 265, 960, 305, 'subnet', 17)
    d.rect(1390, 265, 470, 305, 'private', 17)
    d.text(420, 300, 'Public Subnet：ALB 與 ECS Task', 'note')
    d.text(1420, 300, 'Private Subnet：RDS', 'note')
    d.node(50, 340, 245, 115, '使用者瀏覽器', ['註冊／登入／任務操作'], 'gray')
    d.node(445, 340, 320, 115, 'Application Load Balancer', ['接收請求；轉送健康 Task'], 'blue', title_size='node-body')
    d.node(920, 340, 355, 115, 'ECS Fargate：Vikunja', ['Task 有 Public IP', '應用埠只接受 ALB SG'], 'amber')
    d.node(1460, 340, 330, 115, 'RDS PostgreSQL', ['儲存會員與任務資料', '不公開；只接受 Task SG'], 'green')
    d.line('M295 398 H445')
    d.text(370, 365, 'Internet／IGW', 'tiny', 'middle')
    d.line('M765 398 H920')
    d.line('M1275 398 H1460')
    d.text(1080, 510, '資料庫回傳結果後，應用程式經 ALB 回應瀏覽器', 'small', 'middle')
    d.text(440, 550, 'ALB 使用兩個 AZ 的 Public Subnet；圖中只展開請求路徑', 'small')
    d.text(1430, 550, 'DB Subnet Group 使用兩個 AZ 的 Private Subnet', 'small')

    # Task outbound traffic shares the IGW, but the three AWS service calls
    # branch independently. Logs can feed a metric filter / alarm.
    d.text(70, 710, '② Task 出站與 AWS 服務呼叫', 'section')
    d.rect(65, 735, 2170, 300, 'outline', 20)
    d.node(105, 815, 260, 100, 'Internet Gateway', ['Task 經 Public IP 出站'], 'amber')
    d.node(475, 815, 300, 100, 'Amazon ECR', ['啟動時拉取映像'], 'blue')
    d.node(865, 815, 330, 100, 'SSM Parameter Store', ['啟動時讀取機密'], 'blue', title_size='node-body')
    d.node(1280, 815, 310, 100, 'CloudWatch Logs', ['運行時送出日誌'], 'blue')
    d.node(1685, 815, 245, 100, 'CloudWatch Alarm', ['異常進入 ALARM'], 'amber', title_size='node-body')
    d.node(2030, 815, 180, 100, 'Amazon SNS', ['Email 通知'], 'green')
    d.line('M1275 425 H1320 V770 H235 V815')
    d.text(1420, 680, 'Task 出站：Public Subnet → IGW；無 NAT／Interface Endpoint', 'small')
    d.raw('<path d="M235 915 V970 H1435" fill="none" stroke="#315d7a" stroke-width="4"/>')
    d.line('M625 970 V915')
    d.line('M1030 970 V915')
    d.line('M1435 970 V915')
    d.line('M1590 865 H1685')
    d.text(1638, 835, '日誌指標化', 'tiny', 'middle')
    d.line('M1930 865 H2030')
    d.text(1690, 970, '亦可用 ALB／ECS 指標設定告警', 'small')

    # Deployment is deliberately separate from the request path. The last
    # two nodes refer to the ECR and ECS resources already drawn above.
    d.text(70, 1090, '③ 程式變更與部署：不在使用者請求路徑上', 'section')
    d.rect(65, 1115, 2170, 245, 'outline', 20)
    d.node(95, 1175, 285, 115, 'GitHub Actions', ['測試／掃描／建置'], 'blue')
    d.node(450, 1175, 285, 115, 'GitHub OIDC', ['提供工作流程身分'], 'blue')
    d.node(805, 1175, 250, 115, 'AWS STS', ['交換短期憑證'], 'blue')
    d.node(1125, 1175, 300, 115, '部署 IAM Role', ['允許 ECR push／ECS update'], 'green')
    d.node(1495, 1175, 300, 115, '推送到上方 ECR', ['映像以 Commit SHA 標記'], 'blue')
    d.node(1865, 1175, 320, 115, '更新上方 ECS Service', ['部署新 Task Definition'], 'blue', title_size='node-body')
    for a, b in [(380,450), (735,805), (1055,1125), (1425,1495), (1795,1865)]:
        d.line(f'M{a} 1233 H{b}', 'control')
    d.text(95, 1325, 'Task Execution Role 與部署 Role 分開：Task 拉 ECR、讀機密、送日誌；部署 Role 更新 ECR／ECS。', 'small')

    d.text(70, 1420, '④ Terraform 定義與管理資源：不在使用者請求路徑上', 'section')
    d.rect(65, 1445, 2170, 245, 'outline', 20)
    d.node(95, 1510, 295, 110, 'Terraform', ['plan 審查 → apply'], 'green')
    d.node(490, 1510, 335, 110, 'S3 State Backend', ['加密、版本保留、鎖定'], 'gray')
    d.rect(930, 1485, 1260, 170, 'subnet', 17, dashed=True)
    d.text(965, 1525, '預計管理的 AWS 資源範圍', 'node-title')
    d.text(965, 1565, 'Bootstrap 建立 S3；Foundation 管理網路、ECR、IAM Roles、ECS Cluster', 'note')
    d.text(965, 1605, 'Runtime 管理 ALB、ECS Service、RDS、日誌群組；告警／SNS 排在 M5', 'note')
    d.text(965, 1680, '既有 OIDC Provider 供 Terraform 引用；SSM 機密由人員建立，供 Terraform 與 ECS 引用。', 'small')
    d.line('M390 1565 H490', 'manage')
    d.line('M490 1600 H390', 'manage')
    d.line('M245 1620 V1640 H900 V1565 H930', 'manage')
    d.text(395, 1535, '讀寫 state', 'tiny')
    d.text(95, 1730, '線條：深藍＝請求或服務呼叫；紫色＝部署與身分；綠色虛線＝Terraform 管理。服務位於同列不代表彼此沒有關係。', 'small')
    d.save('01_end_to_end.svg')


def network():
    d = Diagram('02 網路位置與安全規則',
                'AZ-A 與 AZ-B 各自畫出 Public／Private Subnet；一個 ALB 跨 AZ，Task 與資料庫仍各只有一份。圖為待實作設計。',
                2100, 1600)
    d.text(70, 165, '使用者請求與兩個 AZ 的子網配置', 'section')
    d.rect(500, 205, 1540, 795, 'outline', 22)
    d.text(530, 245, 'AWS VPC', 'section')
    d.node(50, 280, 250, 100, '使用者瀏覽器', ['VPC 外；註冊／登入／任務'], 'gray')
    d.node(390, 280, 155, 100, 'IGW', ['網際入口'], 'amber')
    d.node(810, 275, 700, 110, '單一 Application Load Balancer', ['跨 Public Subnet A／B；共用 ALB SG'], 'blue')
    d.line('M300 330 H390')
    d.line('M545 330 H810')

    d.rect(530, 420, 700, 510, 'outline', 18)
    d.rect(1280, 420, 700, 510, 'outline', 18)
    d.text(560, 460, 'AZ-A', 'section')
    d.text(1310, 460, 'AZ-B', 'section')
    d.rect(560, 485, 640, 195, 'subnet', 15)
    d.rect(1310, 485, 640, 195, 'subnet', 15)
    d.text(905, 520, 'Public Subnet A', 'node-title')
    d.text(1640, 520, 'Public Subnet B', 'node-title')
    d.node(590, 550, 250, 100, 'ALB 節點 A', ['同一個 ALB'], 'blue')
    d.node(900, 550, 270, 100, '一個 ECS Task', ['Public IP；Task SG'], 'amber')
    d.node(1340, 550, 270, 100, 'ALB 節點 B', ['同一個 ALB'], 'blue')
    d.line('M980 385 V405 H715 V550')
    d.line('M1340 385 V405 H1475 V550')
    d.line('M840 600 H900')
    d.line('M1340 600 H1170')
    d.rect(560, 715, 640, 175, 'private', 15)
    d.rect(1310, 715, 640, 175, 'private', 15)
    d.text(585, 748, 'Private Subnet A', 'node-title')
    d.text(1335, 748, 'Private Subnet B', 'node-title')
    d.node(680, 765, 370, 100, 'Single-AZ RDS', ['不公開；RDS SG'], 'green')
    d.node(1390, 765, 465, 100, '第二個 DB 子網', ['同屬 DB Subnet Group', '供 RDS 選擇部署位置'], 'gray')
    d.line('M1035 650 V700 H865 V765')
    d.text(1070, 695, 'Task 以私有位址連資料庫', 'small')
    d.text(550, 970, 'Task 與 RDS 畫在 AZ-A 作示意；兩者各自的 AZ 以部署結果為準。', 'note')

    d.text(70, 1080, 'Security Group（SG）附加在哪裡？', 'section')
    d.text(70, 1115, 'SG 是附加在 ALB、Task 網路介面及 RDS 的規則，不是子網或路上的獨立服務。', 'small')
    d.node(80, 1160, 570, 145, 'ALB SG',
           ['附加：同一個 ALB 的 A／B 節點', '入站：只開預定網站入口埠'], 'blue')
    d.node(770, 1160, 570, 145, 'Task SG',
           ['附加：Fargate Task 網路介面', '入站：只接受 ALB SG 的應用埠'], 'amber')
    d.node(1460, 1160, 570, 145, 'RDS SG',
           ['附加：RDS 資料庫', '入站：只接受 Task SG 的 TCP 5432'], 'green')
    d.line('M650 1232 H770')
    d.line('M1340 1232 H1460')
    d.text(70, 1370, '任一資源所在的 AZ 故障時，網站仍可能中斷。此設計各配置一個 Task 與一個 Single-AZ RDS。', 'note')
    d.text(70, 1420, 'Task 出站路徑為所在 Public Subnet → IGW → ECR／SSM／CloudWatch 公開端點。', 'note')
    d.text(70, 1470, '驗收：瀏覽器透過 ALB 存取；Task 的 Public IP 不能直接進應用埠；RDS 不能從網際網路存取。', 'note')
    d.save('02_network.svg')


def classic_ec2():
    d = Diagram(
        '第一階段經典架構：單台 EC2',
        'M3.5 已驗證首次上線  ·  環境按需啟用  ·  2027 年 1 月 23 日前完成九項維運驗收',
        1920, 1160,
    )
    d.text(70, 170, '網站、資料庫與憑證', 'section')
    d.node(70, 258, 290, 120, '使用者瀏覽器',
           ['Dynu A 記錄指向 EC2', 'HTTPS 443'], 'gray')
    d.rect(470, 195, 1380, 255, 'outline', 20)
    d.text(505, 238, 'AWS 東京 · 公有子網 · EC2 內的 Docker Compose', 'section')
    d.node(520, 268, 305, 105, 'Caddy', ['HTTPS 與 HTTP 轉址'], 'blue')
    d.node(960, 268, 305, 105, 'Vikunja', ['應用埠 3456'], 'blue')
    d.node(1400, 268, 395, 105, 'PostgreSQL 17', ['資料庫埠 5432'], 'green')
    d.line('M360 318 H520')
    d.line('M825 318 H960')
    d.line('M1265 318 H1400')
    d.text(750, 414, 'SG 公開入站 80／443。應用及資料庫使用容器網路，主機管理使用 SSM。', 'small')
    d.node(1460, 490, 335, 110, '私有 S3 備份（待建）',
           ['pg_dump 匯出 PostgreSQL', '核對版本與校驗和'], 'green')
    d.node(545, 490, 800, 110, '獨立加密 EBS',
           ['PostgreSQL volume 與 Caddy 憑證分開保存', '換機沿用資料卷；掛載驗證通過後才啟動容器'], 'green')
    d.line('M672 373 V490', 'manage')
    d.line('M1490 373 V465 H1260 V490', 'manage')
    d.line('M1630 373 V490', 'manage')
    d.text(545, 632, 'EBS 快照前停寫並乾淨關閉服務。從備份還原至隔離資料庫並登入查任務。', 'small')

    d.text(70, 702, 'M4 自動發布與 M5 維運規劃', 'section')
    d.node(70, 735, 368, 110, 'GitHub Actions',
           ['M2 測試、建置、Trivy', '透過 OIDC 取得 AWS 權限'], 'blue')
    d.node(515, 735, 248, 110, 'Amazon ECR', ['發布映像 digest'], 'blue')
    d.node(840, 735, 396, 110, 'SSM Run Command',
           ['Actions 發出指定版本部署命令'], 'gray')
    d.node(1310, 735, 485, 110, 'EC2 更新與驗證',
           ['從 ECR 拉取指定 digest', '檢查原任務，失敗時回滾'], 'amber')
    d.line('M438 790 H515', 'control')
    d.line('M763 790 H840', 'control')
    d.line('M1236 790 H1310', 'control')
    d.text(70, 890, 'CloudWatch 收集日誌與磁碟指標，透過 SNS 告警。AWS Budgets 另監測費用。', 'note')

    d.text(70, 963, 'Terraform 管理歸屬', 'section')
    d.rect(70, 990, 1725, 115, 'subnet', 14)
    d.text(95, 1030, 'Bootstrap 建 state bucket；Shared 管 VPC／ECR／預算。', 'note')
    d.text(95, 1070, 'Classic Data 管 EBS／備份；Classic Runtime 管 EC2／掛載／IAM／監控。各 root 分開保存 state。', 'note')
    d.save('classic_ec2.svg')


if __name__ == '__main__':
    network()
    delivery()
    operations()
    collaboration()
    on_demand_lifecycle()
    classic_ec2()
    print('Generated AWS project SVG diagrams in', OUT)
