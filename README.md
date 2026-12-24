<p align="center">
  <img src="docs/assets/hero.svg" alt="APEX Demo：203 个公开渠道、217 条检测规则、2,997 条疑似凭据发现与 3.2 分钟发现时延 P50" width="100%">
</p>

# APEX Demo

**云上凭据泄露自动化检测与响应系统** · Automated cloud credential exposure detection and response

APEX 面向公开互联网资源持续识别疑似泄露的云访问密钥、API 密钥、访问令牌、口令和私钥。通过多生态渠道接入、凭据检测、去重脱敏与分级响应，形成可追溯的运行证据和风险研判结果。

<p align="center"><a href="https://curry897.github.io/APEX-demo/"><strong>进入 APEX 在线成果看板 ↗</strong></a> · <a href="data/channel_inventory.csv">公开渠道清单</a> · <a href="docs/EVIDENCE.md">证据与统计口径</a> · <a href="docs/CONTRIBUTIONS.md">团队贡献</a></p>

[![Public evidence integrity](https://github.com/curry897/APEX-demo/actions/workflows/evidence.yml/badge.svg)](https://github.com/curry897/APEX-demo/actions/workflows/evidence.yml)

## 我们构建了什么

| 工作贡献 | 具体能力 |
| --- | --- |
| 🌐 **多生态公开内容采集** | 203 个公开渠道、18 种来源类型，覆盖代码托管、软件包、容器镜像、数据集、社区和知识共享平台 |
| 🔍 **多类型凭据检测** | 217 条可报告规则，覆盖云访问密钥、API 密钥、口令、私钥、OAuth 等类别，217/217 有测试覆盖记录 |
| ⚙️ **检测与响应闭环** | 公开内容采集、规范化处理、凭据检测、去重脱敏、分级告警和处置指引 |
| 📊 **运行实证与透明统计** | 历史持续运行、单次联网验证、受控合成样本、人工分层复核及 SHA-256 数据留痕 |

能力清单截至 **2026-12-21**。主要实测证据为 **2026-10-21** 的历史运行快照，当时 144 个登记渠道中实际运行 134 个、取得内容 119 个。

![工程规模与实测覆盖](docs/assets/coverage.svg)

## 我们发现了什么

在主运行快照中，APEX 累计扫描 **152,639 篇文档**，形成 **2,997 条去重后的疑似凭据发现**，其中 **621 条高置信发现**。有效运行时长由原始证据记录为 8.33 小时。

### 公开软件制品与口令风险值得关注

| 发现 | 观测结果 |
| --- | --- |
| 软件包仓库 | 1,781 条疑似发现，占 59.4% |
| 代码托管 | 545 条疑似发现，占 18.2% |
| 数据库口令 + 系统口令 | 1,796 条疑似发现，占 59.9% |

本次采集结果说明，软件制品和口令类凭据是值得持续监测的对象。观测分布受采集范围、数据量、规则覆盖和测试内容影响。

![主运行快照的疑似凭据类别与来源分布](docs/assets/findings.svg)

### 针对新发布内容的分钟级发现

| P50 | P90 | P95 | 5 分钟内 | 15 分钟内 |
| ---: | ---: | ---: | ---: | ---: |
| **3.2 min** | 11.1 min | 18.7 min | 70.9% | 91.6% |

上述结果来自监控启动后发布的 **1,047** 条发现样本。1,756 条历史回填及 194 条发布时间缺失记录按原证据单列。

![新发布内容累计发现时间](docs/assets/latency.svg)

### 人工复核与高置信风险研判

团队对 100 条发现进行分层抽样复核。高置信层在 42 条明确结论中有 31 条被标记为疑似真实泄露（73.8%）；中低置信层为 13/34（38.2%）。样本结果包括 44 条疑似真实泄露、32 条测试或示例数据、24 条无法判断。

![分层人工复核结果](docs/assets/review.svg)

受控 GitHub canary 共 10 次试验，成功发现 1 次，成功时延 13.44 秒。人工复核基于公开上下文，未开展凭据有效性验证；受控试验结果和分层抽样结果适用于各自的实验范围。

## 公开证据与可复核数据

| 数据 | 公开记录 |
| --- | --- |
| 工程能力 | [注册与规则分类 JSON](data/capability.json) · [203 渠道 CSV](data/channel_inventory.csv) |
| 主运行与早期快照 | [2026-10-21 主运行](data/snapshots/longrun-D3.json) · [早期快照](data/snapshots/longrun-D2.json) |
| 单次真实联网验证 | [CM](data/snapshots/cm-once.json) · [MXY](data/snapshots/mxy-once.json) |
| 受控合成验证 | [合成样本](data/snapshots/cm-demo-synthetic.json) · [Canary](data/canary.json) |
| 来源及完整性 | [源提交与源文件校验值](data/provenance.json) · [公开数据 SHA-256](data/SHA256SUMS) |
| 工程活动留痕 | [已合并 PR 与历史工作流聚合记录](data/development_history.json) |

公开数据为原始证据的脱敏聚合结果，时间戳采用 UTC Unix 秒。详细指标定义、复核范围、来源与局限见 [运行证据说明](docs/EVIDENCE.md)。任何读者均可通过 `python3 scripts/verify.py` 核对公开数据完整性与统计一致性。

## 团队贡献

| 贡献者 | 主要工作 | 渠道 | 已合并 PR |
| --- | --- | ---: | ---: |
| [curry897](https://github.com/curry897) | 核心引擎、代码托管及云规则、整合与运行证据 | 40 | 31 |
| [cmchiman](https://github.com/cmchiman) | 软件包、制品与应用渠道，私钥及口令规则 | 38 | 14 |
| [Irving235](https://github.com/Irving235) | 社区、知识共享及社交渠道，API/OAuth 规则与展示 | 125 | 20 |
| **合计** | | **203** | **65** |

截至 2026-12-24 的历史工程活动共归档 314 次 GitHub Actions 工作流运行记录。更多分工及工程验证流程见 [团队贡献与工程流程](docs/CONTRIBUTIONS.md)。

APEX 遵循公开信息采集、限速、脱敏与负责任披露原则。疑似凭据仅用于检测和上下文研判，未经授权的凭据不用于登录、调用或有效性验证。
