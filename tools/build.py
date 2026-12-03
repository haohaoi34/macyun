# Builds the design canvas: every page in Simplified Chinese, plus the home page in the other nine languages.
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sitepkg import marketing, i18n, l10n
from sitepkg.pages import PAGES, LEGAL, templates
OUT = '/home/claude/minirent/project'
TPL = templates()
l10n.update_master(TPL, LEGAL)
ROW_LABELS = ['展示页', '下单与账户', '条款', '多语言']
ROWS = [[], [], [], []]
for name, title, fn, path, index, key, row in PAGES:
    ROWS[row].append((name, title, l10n.localize(TPL[name], 'zh-CN')))
ROWS[3].append(('Language', '选择语言', l10n.localize(marketing.language(), 'zh-CN')))
for code in i18n.CODES[1:]:
    if os.path.exists(os.path.join(l10n.DIR, code + '.tsv')):
        html = l10n.localize(TPL['Main'], code).replace('href="Main.dc.html"', 'href="%s.dc.html"' % i18n.HOME[code])
        html = html.replace('<title>首页</title>', '<title>首页 · %s</title>' % i18n.NATIVE[code], 1)
        ROWS[3].append((i18n.HOME[code], '首页 · ' + i18n.NATIVE[code], html))
heights = json.load(open('heights.json')) if os.path.exists('heights.json') else {}
pages = {}
for row in ROWS:
    for name, title, html in row:
        if name in heights:
            html = re.sub(r'"\$preview":\{"width":1440,"height":\d+\}', '"$preview":{"width":1440,"height":%d}' % heights[name], html)
        pages[name] = html
        open('%s/%s.dc.html' % (OUT, name), 'w', encoding='utf-8').write(html)
for f in os.listdir(OUT):
    if f.endswith('.dc.html') and f[:-8] not in pages:
        os.remove(OUT + '/' + f); print('removed', f)
# canvas index: keep every key it has, replace boards/order/notes we own
idx = json.load(open(OUT + '/canvas.json', encoding='utf-8'))
boards, order, notes, y, n = {}, [], dict(idx.get('notes', {})), 0, 0
for key in ('heading', 'rowFlow', 'rowLegal', 'rowLang'):
    notes.pop(key, None)
for r, row in enumerate(ROWS):
    tall = 0
    for i, (name, title, _) in enumerate(row):
        n += 1
        h = int(re.search(r'"\$preview":\{"width":1440,"height":(\d+)\}', pages[name]).group(1))
        boards[name + '.dc.html'] = {"x": i * 1520, "y": y, "w": 1440, "h": h, "title": "%02d %s" % (n, title), "expand": "fill", "is_interactive": True}
        order.append(name + '.dc.html'); tall = max(tall, h)
    notes[('heading', 'rowFlow', 'rowLegal', 'rowLang')[r]] = {"x": 0, "y": y - 340, "text": ("macyun 网站设计稿 v6 · " if r == 0 else "") + ROW_LABELS[r], "kind": "title1", "maxW": len(row) * 1520 - 80}
    y += tall + 560
notes['todo'] = {"x": -440, "y": 0, "w": 360, "fill": "orange", "text": "待确认 / 待替换\n\n· 品牌 macyun，域名 macyun.top，机房在柬埔寨金边，千兆宽带\n· 所有虚线框是实拍照片位置，等你提供照片（tools/photos/README.md）\n· 全站价格为美元。起步月租按芯片定价（M4 $99.9、M6 $119、M5 Pro $199、M5 Max $299、M5 Ultra $599），芯片升级加价 = 官网加价 ÷ 10，内存和硬盘加价再 ×2（M4 已停售，按它停售前的最后官网价）；AI 订阅：ChatGPT、Gemini 按官方原价，Claude 按官方价 1.5 倍，封号包赔另加官方价的 0.5 倍；托管价是示例。价格统一在 tools/prices.json，上线后由后台设置\n· 方括号里的内容（公司名称、客服邮箱与微信 / Telegram、条款生效日期、适用法律、数据存储地区）统一填在 tools/site.config.json 的 business 里，10 种语言自动生成\n· 服务条款、隐私政策、退款规则是草稿，上线前请法务审阅\n· 多语言：全部页面的 10 种语言在可部署的网站文件里，这里只放各语言首页；上线前建议请母语者通读一遍"}
idx.update({"boards": boards, "order": order, "notes": notes, "title": idx.get("title", "macyun 网站设计稿")})
json.dump(idx, open(OUT + '/canvas.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
print(len(pages), 'artboards;', {k: sorted(v)[:8] for k, v in l10n.MISSING.items()})
