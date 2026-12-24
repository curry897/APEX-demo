"""Build the static public findings dashboard and README charts from public data."""
import argparse
import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data'
ASSETS = ROOT / 'docs/assets'
INK = '#102b3c'
MUTED = '#526b79'
TEAL = '#087c78'
BLUE = '#426b9a'
GOLD = '#bd7c22'
PALE = '#e9f0f3'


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
            f'<rect width="{width}" height="{height}" rx="16" fill="#fff" stroke="#d9e4e9"/>'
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
            text(28, 68, '当前能力与 D3 历史观测对应不同版本', color=MUTED),
            text(28, 110, '2026-12-21 · 当前能力', 16, BLUE, 700)]
    body += bar_rows([('注册渠道', cap['channels'], BLUE)], 28, 123, 155, 510, cap['channels'])
    body += [text(28, 194, '2026-10-21 · D3 历史快照', 16, TEAL, 700)]
    rows = [('当时登记渠道', c, '#9eb4c0'), ('实际运行', o['channels_ran'], TEAL),
            ('取得内容', o['channels_with_docs'], TEAL), ('产生发现', o['channels_with_findings'], GOLD)]
    body += bar_rows(rows, 28, 208, 155, 510, cap['channels'], height=41)
    body += [text(28, 397, f'当前 {cap["channel_types"]} 种渠道类型 · {cap["reportable_rules"]} 条可报告规则；D3 实际运行 {o["kinds_ran"]} 种类型。', 14, MUTED)]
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
            text(28, 66, f'D3 · 去重发现 {f["total"]:,} 条 · 依据检测规则及来源类型聚合', color=MUTED),
            text(28, 101, '凭据类别', 17, TEAL, 700), text(500, 101, '公开渠道类型', 17, BLUE, 700)]
    body += bar_rows([(CATEGORY.get(k,k),v,TEAL) for k,v in categories], 28, 118, 115, 235, max(v for _,v in categories), height=34, size=13)
    body += bar_rows([(group_names.get(k,k),v,BLUE) for k,v in kinds], 500, 118, 122, 235, max(v for _,v in kinds), height=34, size=13)
    body += [text(28, 590, '本次采集样本的分布受数据量、检测范围及测试内容影响。', 14, MUTED)]
    return svg(950, 620, 'D3 凭据类别与渠道类型分布', f'按类别与来源类型展示 {f["total"]} 条疑似发现的聚合计数。', body)


def latency(d3):
    live = d3['delay']['live']
    labels = ['≤ 1 分钟','≤ 5 分钟','≤ 15 分钟','≤ 1 小时','≤ 24 小时']
    body = [text(28, 38, '新发布内容的累计发现时延', 24, weight=700),
            text(28, 67, f'D3 · 新发布样本 n = {live["n"]:,}', color=MUTED)]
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
    body = [text(28,38,'人工复核的分层结果',24,weight=700),text(28,67,f'D3 · 团队内部上下文复核 · 共 {d3["precision"]["n"]} 条',color=MUTED)]
    for index, (key, label) in enumerate(groups):
        tier = tiers[key]
        y = 122 + index*92
        body += [text(28,y+20,label,16,INK,600), text(146,y-9,f'明确结论中的疑似泄露率 {tier["precision"]:.1%}（{tier["tp"]}/{tier["n"]-tier["unsure"]}）',14,MUTED)]
        offset = 146
        for field, _, color in series:
            count = tier[field]
            if count:
                width = 590 * count / tier['n']
                body += [rect(offset,y,width,28,color,0),text(offset+width/2,y+19,count,15,'#fff',700,'middle')]
                offset += width
    for i, (_, label, color) in enumerate(series):
        x = 28 + i*197
        body += [rect(x,314,14,14,color,2),text(x+21,326,label,13,MUTED)]
    body += [text(28,368,'无法判断不计入明确结论的比率；复核只依据公开上下文。',13,MUTED)]
    return svg(820,395,'D3 分层人工复核','按置信度分层展示疑似真实、测试、无法判断与误匹配数量。',body)


def dashboard(cap, d3):
    observed, found, live = d3['observed'], d3['findings'], d3['delay']['live']
    canary = load('canary.json')['summary']
    dev = load('development_history.json')
    rows = []
    for name, label in [('longrun-D2','历史长跑'),('longrun-D3','历史长跑'),('cm-once','单次联网'),('mxy-once','单次联网'),('cm-demo-synthetic','合成样本')]:
        data = load(f'snapshots/{name}.json')
        o = data['observed']
        rows.append(f'<tr><td><a href="data/snapshots/{name}.json">{name}</a></td><td>{label}</td><td>{o["docs_scanned"]:,}</td><td>{o["channels_ran"]}</td><td>{o["channels_with_docs"]}</td><td>{data["findings"]["total"]:,}</td></tr>')
    stats = [(f'{cap["channels"]}','当前注册渠道',f'{cap["channel_types"]} 种公开渠道类型'),(f'{cap["reportable_rules"]}','可报告规则',f'{cap["rules_with_tests"]}/{cap["reportable_rules"]} 有测试覆盖记录'),(f'{observed["docs_scanned"]:,}','D3 扫描文档',f'{observed["channels_ran"]} 个渠道实际运行'),(f'{found["total"]:,}','D3 疑似凭据发现',f'{found["high"]:,} 条高置信发现'),(f'{live["p50"]/60:.1f} min','D3 发现时延 P50',f'新发布样本 n = {live["n"]:,}')]
    metrics = ''.join(f'<article class="metric"><strong>{value}</strong><h3>{label}</h3><p>{note}</p></article>' for value,label,note in stats)
    def chart(name, caption):
        return f'<figure><img src="docs/assets/{name}.svg" alt="{caption}" loading="lazy"><figcaption>{caption}</figcaption></figure>'
    return f'''<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>APEX Demo · 云上凭据泄露检测与响应 | 成果看板</title>
<style>
*{{box-sizing:border-box}}body{{margin:0;background:#f4f7f8;color:#102b3c;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif;line-height:1.65}}a{{color:#086d70;text-decoration:underline;text-underline-offset:3px}}header{{background:#102b3c;color:white;padding:54px 0 48px}}.wrap{{max-width:1200px;margin:auto;padding:0 26px}}.eyebrow{{color:#77d5cc;font-size:14px;font-weight:650;letter-spacing:.05em}}h1{{font-size:clamp(30px,4.2vw,52px);line-height:1.2;letter-spacing:-.035em;margin:14px 0 12px}}header p{{max-width:820px;font-size:17px;color:#dbe8ec}}nav{{display:flex;gap:20px;flex-wrap:wrap;margin-top:24px}}nav a{{color:#c4ece7}}main{{padding:26px 0 44px}}.metrics{{display:grid;grid-template-columns:repeat(5,1fr);gap:14px;margin:25px 0 42px}}.metric{{background:white;border:1px solid #d9e4e9;border-radius:13px;padding:20px 17px}}.metric strong{{display:block;font-size:clamp(26px,3vw,35px);line-height:1.25;color:#087c78;font-variant-numeric:tabular-nums}}.metric h3{{margin:10px 0 3px;font-size:15px}}.metric p{{margin:0;font-size:13px;color:#526b79}}section{{margin:36px 0}}h2{{font-size:26px;margin:0 0 10px}}.lead{{color:#526b79;max-width:900px;margin:0 0 24px}}figure{{margin:0;background:white;border-radius:16px}}figure{{overflow-x:auto}}figure img{{display:block;width:100%;height:auto}}figcaption{{padding:10px 20px 16px;color:#526b79;font-size:13px}}.grid{{display:grid;grid-template-columns:1fr 1fr;gap:18px}}.note{{background:#e7f3f1;border-left:4px solid #087c78;padding:14px 18px;margin:18px 0;border-radius:5px}}.tablebox{{overflow-x:auto;border:1px solid #d9e4e9;border-radius:12px;background:#fff}}table{{border-collapse:collapse;width:100%;min-width:620px;text-align:left;font-variant-numeric:tabular-nums}}th,td{{padding:12px 15px;border-bottom:1px solid #e4ecef}}th{{background:#e8eff2;font-weight:650}}td:nth-child(n+3),th:nth-child(n+3){{text-align:right}}footer{{padding:25px 0 38px;background:#e5edef;color:#526b79}}.links{{display:flex;gap:16px;flex-wrap:wrap}}@media(max-width:920px){{.metrics{{grid-template-columns:repeat(2,1fr)}}.grid{{grid-template-columns:1fr}}}}@media(max-width:460px){{.wrap{{padding:0 14px}}.metrics{{gap:8px}}.metric{{padding:13px}}figure img{{min-width:610px}}}}
</style></head><body><header><div class="wrap"><div class="eyebrow">APEX Demo · 公开成果与运行证据</div><h1>云上凭据泄露自动化检测与响应</h1><p>覆盖公开资源的持续监测、疑似凭据识别和分级响应。通过固定版本的能力清单与真实历史运行证据，展示项目规模、发现分布和检测时延。</p><nav><a href="#coverage">工程覆盖</a><a href="#findings">实测发现</a><a href="#evidence">证据记录</a><a href="https://github.com/curry897/APEX-demo#readme">GitHub 项目</a></nav></div></header>
<main class="wrap"><div class="metrics">{metrics}</div><section id="coverage"><h2>工程覆盖与真实运行</h2><p class="lead">能力清单截至 2026-12-21；主运行证据为 2026-10-21 D3。两次记录对应不同的工程阶段。</p>{chart('coverage','当前注册规模及 D3 实际运行覆盖')}</section>
<section id="findings"><h2>实测发现及响应时效</h2><p class="lead">D3 历史运行中，系统扫描 {observed["docs_scanned"]:,} 篇文档并形成 {found["total"]:,} 条去重疑似发现。软件包仓库与代码托管来源的记录最多。</p>{chart('findings','D3 疑似凭据类别和来源分布')}</section>
<section><h2>时延与人工复核</h2><p class="lead">时延采用监控启动后发布且含时间戳的发现。人工复核依据公开上下文进行，高置信层的疑似真实泄露比例高于中低置信层。</p><div class="grid">{chart('latency','新发布内容的发现时间分布')}{chart('review','两层各 50 条发现的人工复核结果')}</div><div class="note"><strong>受控 canary：</strong>{canary["n"]} 次试验中 {canary["found"]} 次成功发现，成功样本时延中位数 {canary["median"]:.2f} 秒。实验成功样本的时延仅适用于本次受控试验。</div></section>
<section id="evidence"><h2>证据记录</h2><p class="lead">历史长跑、独立单次联网和合成样本分别保留原统计。快照可能重叠，数据不能直接求和。</p><div class="tablebox"><table><thead><tr><th>快照</th><th>性质</th><th>扫描文档</th><th>运行渠道</th><th>取得内容</th><th>疑似发现</th></tr></thead><tbody>{''.join(rows)}</tbody></table></div><p class="links"><a href="data/capability.json">能力清单 JSON</a><a href="data/channel_inventory.csv">203 渠道 CSV</a><a href="data/provenance.json">来源记录</a><a href="data/SHA256SUMS">完整性校验</a><a href="https://github.com/curry897/APEX-demo/blob/main/docs/EVIDENCE.md">统计口径与局限</a></p></section>
<section><h2>团队贡献</h2><p>curry897 · 40 渠道，核心系统与证据；cmchiman · 38 渠道，制品、应用及口令规则；Irving235 · 125 渠道，社区生态、凭据规则与展示。<a href="https://github.com/curry897/APEX-demo/blob/main/docs/CONTRIBUTIONS.md">查看工程流程与分工</a></p><p>原仓库历史活动：{dev["pull_requests"]["merged"]} 个已合并 PR · {dev["workflow_runs"]["total"]} 次 CI 与文档同步工作流运行 · <a href="data/development_history.json">工程留痕</a>。</p></section></main><footer><div class="wrap">历史数据源固定于原始提交 1b53efc（2026-12-21）。公开数据保留聚合统计与来源校验值。疑似凭据不进行有效性验证。</div></footer></body></html>\n'''


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true', help='verify that rendered charts and dashboard match public data')
    args = parser.parse_args()
    cap, d3 = load('capability.json'), load('snapshots/longrun-D3.json')
    outputs = {ASSETS / 'coverage.svg': coverage(cap,d3), ASSETS / 'findings.svg': findings(cap,d3),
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
