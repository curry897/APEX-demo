"""Build the static public findings dashboard and README charts from public data."""
import argparse
import csv
import html
import json
from pathlib import Path
from string import Template

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data'
ASSETS = ROOT / 'docs/assets'
INK = '#edf6fa'
MUTED = '#9bb0c4'
TEAL = '#41dbbc'
BLUE = '#7c9eff'
GOLD = '#ffbd6e'
PALE = '#23394d'
PANEL = '#0e1b2b'


def load(path):
    return json.loads((DATA / path).read_text(encoding='utf-8'))


def text(x, y, label, size=15, color=INK, weight=400, anchor='start'):
    return (f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" '
            f'font-weight="{weight}" text-anchor="{anchor}">{html.escape(str(label))}</text>')


def rect(x, y, width, height, color, radius=4):
    return f'<rect x="{x}" y="{y}" width="{width:.2f}" height="{height}" rx="{radius}" fill="{color}"/>'


def svg(width, height, title, description, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
            f'role="img" aria-labelledby="title desc" font-family="-apple-system,BlinkMacSystemFont,Segoe UI,PingFang SC,Microsoft YaHei,Noto Sans CJK SC,sans-serif">'
            f'<title id="title">{html.escape(title)}</title><desc id="desc">{html.escape(description)}</desc>'
            f'<rect width="{width}" height="{height}" rx="16" fill="{PANEL}" stroke="#2a4357"/>'
            + ''.join(body) + '</svg>\n')


def bar_rows(rows, x, y, label_width, bar_width, max_value, height=37, size=14, percentage=False):
    body = []
    for i, (label, value, color) in enumerate(rows):
        row_y = y + i * height
        body += [text(x, row_y + 15, label, size), rect(x + label_width, row_y, bar_width, 19, PALE),
                 rect(x + label_width, row_y, bar_width * value / max_value, 19, color)]
        display = f'{value:.1f}%' if percentage else f'{value:,}'
        body.append(text(x + label_width + bar_width + 10, row_y + 15, display, size, INK, 600))
    return body


def coverage(cap, d3):
    o = d3['observed']
    c = d3['claimed']['channels']
    body = [text(28, 38, '工程规模与历史运行覆盖', 24, weight=700),
            text(28, 68, '注册能力与主运行快照分别对应不同版本', color=MUTED),
            text(28, 110, '2026-12-21 · 当前能力', 16, BLUE, 700)]
    body += bar_rows([('注册渠道', cap['channels'], BLUE)], 28, 123, 155, 510, cap['channels'])
    body += [text(28, 194, '2026-10-21 · 历史运行快照', 16, TEAL, 700)]
    rows = [('当时登记渠道', c, '#9eb4c0'), ('实际运行', o['channels_ran'], TEAL),
            ('取得内容', o['channels_with_docs'], TEAL), ('产生发现', o['channels_with_findings'], GOLD)]
    body += bar_rows(rows, 28, 208, 155, 510, cap['channels'], height=41)
    body += [text(28, 397, f'当前 {cap["channel_types"]} 种渠道类型 · {cap["reportable_rules"]} 条可报告规则；历史快照实际运行 {o["kinds_ran"]} 种类型。', 14, MUTED)]
    return svg(820, 425, '工程规模与实测覆盖', f'当前 {cap["channels"]}；D3 登记 {c}，运行 {o["channels_ran"]}，取得内容 {o["channels_with_docs"]}，产生发现 {o["channels_with_findings"]}。', body)


CATEGORY = {'db_password':'数据库口令', 'os_password':'系统口令', 'private_key':'私钥', 'token':'访问令牌',
            'api_key':'API 密钥', 'oauth_secret':'OAuth 密钥', 'cloud_aksk':'云访问密钥', 'webhook':'Webhook',
            'password':'通用口令'}


def findings(cap, d3):
    f = d3['findings']
    group_names = {r['kind']:r['label'] for r in cap['channel_categories']}
    group_names['?'] = '未归类'
    group_names.update({'package':'软件包仓库', 'code_hosting':'代码托管', 'extension':'插件市场', 'dataset':'数据集/模型', 'iac':'部署制品', 'mailing':'邮件列表', 'ci_logs':'CI/CD 日志', 'paste':'代码片段/粘贴'})
    categories = sorted(f['by_category'].items(), key=lambda row: -row[1])
    kinds = sorted(f['by_kind'].items(), key=lambda row: -row[1])
    body = [text(28, 38, '疑似凭据发现分布', 24, weight=700),
            text(28, 66, f'历史快照 · 去重发现 {f["total"]:,} 条 · 依据检测规则及来源类型聚合', color=MUTED),
            text(28, 101, '凭据类别', 17, TEAL, 700), text(500, 101, '公开渠道类型', 17, BLUE, 700)]
    body += bar_rows([(CATEGORY.get(k,k),v,TEAL) for k,v in categories], 28, 118, 115, 235, max(v for _,v in categories), height=34, size=13)
    body += bar_rows([(group_names.get(k,k),v,BLUE) for k,v in kinds], 500, 118, 122, 235, max(v for _,v in kinds), height=34, size=13)
    body += [text(28, 590, '本次采集样本的分布受数据量、检测范围及测试内容影响。', 14, MUTED)]
    return svg(950, 620, 'D3 凭据类别与渠道类型分布', f'按类别与来源类型展示 {f["total"]} 条疑似发现的聚合计数。', body)


def latency(d3):
    live = d3['delay']['live']
    labels = ['≤ 1 分钟','≤ 5 分钟','≤ 15 分钟','≤ 1 小时','≤ 24 小时']
    body = [text(28, 38, '新发布内容的累计发现时延', 24, weight=700),
            text(28, 67, f'历史快照 · 新发布样本 n = {live["n"]:,}', color=MUTED)]
    for i, label in enumerate(labels):
        value = live['within'][label]
        y = 100 + i * 42
        body += [text(28, y+15,label,15), rect(165,y,480,22,PALE), rect(165,y,480*value/live['n'],22,TEAL),
                 text(657,y+16,f'{value/live["n"]:.1%} · {value:,}',14,INK,600)]
    body += [text(28, 345, 'P50', 14, MUTED), text(28, 375, f'{live["p50"]/60:.1f} 分钟', 23, TEAL, 700),
             text(285, 345, 'P90', 14, MUTED), text(285, 375, f'{live["p90"]/60:.1f} 分钟', 23, TEAL, 700),
             text(540, 345, 'P95', 14, MUTED), text(540, 375, f'{live["p95"]/60:.1f} 分钟', 23, TEAL, 700),
             text(28, 410, '历史内容和发布时间缺失记录未纳入时延分位数。', 14, MUTED)]
    return svg(820, 440, 'D3 新发布内容时延', '累计发现比例、P50、P90 和 P95。', body)


def review(d3):
    tiers = d3['precision']['tiers']
    groups = [('高置信(≥0.7)', '高置信'), ('中低置信(<0.7)', '中低置信')]
    series = [('tp','疑似真实泄露',TEAL),('test','测试 / 示例',GOLD),('unsure','无法判断','#94a8b5'),('fp','误匹配','#bb4a45')]
    body = [text(28,38,'人工复核的分层结果',24,weight=700),text(28,67,f'历史快照 · 团队内部上下文复核 · 共 {d3["precision"]["n"]} 条',color=MUTED)]
    for index, (key, label) in enumerate(groups):
        tier = tiers[key]
        y = 122 + index*92
        body += [text(28,y+20,label,16,INK,600), text(146,y-9,f'明确结论中的疑似泄露率 {tier["precision"]:.1%}（{tier["tp"]}/{tier["n"]-tier["unsure"]}）',14,MUTED)]
        offset = 146
        for field, _, color in series:
            count = tier[field]
            if count:
                width = 590 * count / tier['n']
                body += [rect(offset,y,width,28,color,0),text(offset+width/2,y+19,count,15,'#081522',700,'middle')]
                offset += width
    for i, (_, label, color) in enumerate(series):
        x = 28 + i*197
        body += [rect(x,314,14,14,color,2),text(x+21,326,label,13,MUTED)]
    body += [text(28,368,'无法判断不计入明确结论的比率；复核只依据公开上下文。',13,MUTED)]
    return svg(820,395,'D3 分层人工复核','按置信度分层展示疑似真实、测试、无法判断与误匹配数量。',body)


def brand_banner(cap, d3):
    found, live = d3['findings'], d3['delay']['live']
    body = ['<defs><linearGradient id="banner" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#101e34"/><stop offset="1" stop-color="#081522"/></linearGradient><pattern id="grid" width="36" height="36" patternUnits="userSpaceOnUse"><path d="M36 0H0V36" stroke="#3b5b77" stroke-opacity=".17" fill="none"/></pattern></defs>',
            '<rect width="1120" height="336" rx="16" fill="url(#banner)"/><rect width="1120" height="336" rx="16" fill="url(#grid)"/>',
            '<path d="M835 0L1120 0L1120 210L950 140Z" fill="#244669" opacity=".25"/><path d="M865 0L1120 160M925 0L1120 120M985 0L1120 81" stroke="#41dbbc" stroke-opacity=".18" stroke-width="2"/>',
            text(38, 45, 'APEX', 26, TEAL, 750), text(38, 112, '云上凭据泄露检测与响应', 43, INK, 750),
            text(38, 151, '跨生态公开渠道监测 · 风险识别 · 可追溯运行证据', 20, MUTED),
            '<path d="M38 180H1082" stroke="#36536b" stroke-width="1"/>']
    metrics = [(str(cap['channels']), '公开渠道', f'{cap["channel_types"]} 种来源类型'),
               (str(cap['reportable_rules']), '可报告规则', f'{cap["rules_with_tests"]} 条有测试覆盖记录'),
               (f'{found["total"]:,}', '疑似凭据发现', '历史运行快照'),
               (f'{live["p50"]/60:.1f} min', '发现时延 P50', f'新发布样本 n={live["n"]:,}')]
    for index, (value, label, note) in enumerate(metrics):
        x = 38 + index * 270
        body += [text(x, 232, value, 38, TEAL if index < 2 else BLUE, 730), text(x, 266, label, 17, INK, 650), text(x, 291, note, 13, MUTED)]
        if index:
            body.append(f'<path d="M{x-18} 205V298" stroke="#36536b"/>')
    body.append(text(38, 321, '能力清单 2026-12-21  /  主运行快照 2026-10-21', 12, MUTED))
    return svg(1120, 336, 'APEX Demo 项目成果', f'{cap["channels"]} 个公开渠道、{cap["reportable_rules"]} 条规则、{found["total"]:,} 条疑似发现。', body)


def dashboard(cap, d3):
    observed, found, live = d3['observed'], d3['findings'], d3['delay']['live']
    dev = load('development_history.json')
    canary = load('canary.json')['summary']
    source = load('provenance.json')['source_commit']
    review_high = d3['precision']['tiers']['高置信(≥0.7)']
    password_count = found['by_category']['db_password'] + found['by_category']['os_password']
    package_count = found['by_kind']['package']
    with (DATA / 'channel_inventory.csv').open(encoding='utf-8', newline='') as stream:
        inventory = list(csv.DictReader(stream))
    options = ''.join(f'<option value="{html.escape(group["kind"])}">{html.escape(group["label"])} · {group["count"]}</option>' for group in cap['channel_categories'])
    inventory_rows = ''.join(f'<tr data-category="{html.escape(row["category"])}"><td><code>{html.escape(row["channel"])}</code></td><td>{html.escape(row["category_label"])}</td></tr>' for row in inventory)
    def bars(items, label):
        longest = max(row['count'] for row in items)
        return ''.join(f'<div class="category-row"><span>{html.escape(row[label])}</span><div class="bar-track"><span style="width:{row["count"]/longest*100:.2f}%"></span></div><b>{row["count"]}</b></div>' for row in items)
    rows = []
    snapshots = [('longrun-D3','主运行快照','历史长跑'),('longrun-D2','早期运行快照','历史长跑'),('cm-once','CM 联网验证','单次联网'),('mxy-once','MXY 联网验证','单次联网'),('cm-demo-synthetic','受控样本','合成验证')]
    for name, label, kind in snapshots:
        snap = load(f'snapshots/{name}.json')
        o = snap['observed']
        rows.append(f'<tr data-evidence="{snap["evidence_type"]}"><td><a href="data/snapshots/{name}.json">{label}<span class="file-id">{name}</span></a></td><td><span class="tag">{kind}</span></td><td>{o["docs_scanned"]:,}</td><td>{o["channels_ran"]}</td><td>{o["channels_with_docs"]}</td><td>{snap["findings"]["total"]:,}</td></tr>')
    stats = [(f'{cap["channels"]}', '注册渠道', f'{cap["channel_types"]} 种来源类型', '能力清单'),
             (f'{cap["reportable_rules"]}', '可报告规则', f'{cap["rules_with_tests"]}/{cap["reportable_rules"]} 有测试覆盖记录', '能力清单'),
             (f'{observed["docs_scanned"]:,}', '累计扫描文档', f'{observed["channels_ran"]} 个实际运行渠道', '历史数据'),
             (f'{live["p50"]/60:.1f}<small>min</small>', '发现时延 P50', f'新发布样本 n={live["n"]:,}', '历史数据')]
    metrics = ''.join(f'<article class="metric"><span class="metric-source">{source_label}</span><strong>{value}</strong><h3>{label}</h3><p>{note}</p></article>' for value,label,note,source_label in stats)
    contributors = [('curry897','核心系统与运行证据','核心引擎、云规则、代码托管、整合与长跑证据'),('cmchiman','软件制品与凭据类型','软件包、插件、应用、解包及私钥和口令规则'),('Irving235','社区生态与展示','论坛、社交、知识共享、API/OAuth 规则及展示')]
    by_contributor = {r['github']:r['channels'] for r in cap['channel_contributions']}
    people = ''.join(f'<article class="person"><div class="avatar" aria-hidden="true">{name[0].upper()}</div><h3><a href="https://github.com/{name}">{name}</a></h3><p class="person-role">{role}</p><p>{detail}</p><div class="person-numbers"><div><b>{by_contributor[name]}</b><span>渠道贡献</span></div><div><b>{dev["pull_requests"]["merged_by_contributor"][name]}</b><span>已合并 PR</span></div></div></article>' for name,role,detail in contributors)
    values = {
        'findings': f'{found["total"]:,}', 'high': f'{found["high"]:,}', 'mid': f'{found["mid"]:,}', 'low': f'{found["low"]:,}',
        'high_width': f'{found["high"]/found["total"]:.6%}', 'mid_width': f'{found["mid"]/found["total"]:.6%}', 'low_width': f'{found["low"]/found["total"]:.6%}',
        'uptime': f'{d3["window"]["uptime_hours"]:.2f}', 'within_five': f'{live["within"]["≤ 5 分钟"]/live["n"]:.1%}',
        'metrics': metrics, 'channel_types': str(cap['channel_types']), 'rules': str(cap['reportable_rules']), 'tested': str(cap['rules_with_tests']),
        'rule_bars': bars(cap['rule_categories'], 'name'), 'category_bars': bars(cap['channel_categories'], 'label'),
        'options': options, 'inventory_rows': inventory_rows, 'channels': str(len(inventory)), 'scanned': f'{observed["docs_scanned"]:,}',
        'package_share': f'{package_count/found["total"]:.1%}', 'package_count': f'{package_count:,}', 'password_share': f'{password_count/found["total"]:.1%}', 'password_count': f'{password_count:,}',
        'review_rate': f'{review_high["precision"]:.1%}', 'review_tp': str(review_high['tp']), 'review_known': str(review_high['n']-review_high['unsure']),
        'live_n': f'{live["n"]:,}', 'backfill': f'{d3["delay"]["backfill_n"]:,}', 'no_time': f'{d3["delay"]["noleak_n"]:,}',
        'canary_n': str(canary['n']), 'canary_found': str(canary['found']), 'canary_delay': f'{canary["median"]:.2f}',
        'evidence_rows': ''.join(rows), 'source_revision': source[:12], 'contributors': people, 'prs': str(dev['pull_requests']['merged']), 'runs': str(dev['workflow_runs']['total']),
    }
    template = (ROOT/'scripts/dashboard.html.template').read_text(encoding='utf-8')
    return Template(template).substitute(values)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true', help='verify that rendered charts and dashboard match public data')
    args = parser.parse_args()
    cap, d3 = load('capability.json'), load('snapshots/longrun-D3.json')
    outputs = {ASSETS / 'hero.svg': brand_banner(cap,d3), ASSETS / 'coverage.svg': coverage(cap,d3), ASSETS / 'findings.svg': findings(cap,d3),
               ASSETS / 'latency.svg': latency(d3), ASSETS / 'review.svg': review(d3), ROOT / 'index.html': dashboard(cap,d3)}
    for path, content in outputs.items():
        if args.check:
            if path.read_text(encoding='utf-8') != content:
                raise SystemExit(f'Generated artifact is outdated: {path.relative_to(ROOT)}')
        else:
            path.write_text(content, encoding='utf-8')
    print(f'{"Verified" if args.check else "Built"} {len(outputs)} public visualization artifacts.')


if __name__ == '__main__':
    main()
