# mylib 技能库 Wiki

> 单一事实源：`D:/aicoding/mylib`。四端（Claude Code / Codex / Kimi / Grok Build）以 junction 引用，不做第二份副本。
> 本 wiki 记录每个技能的来源、用处、实测效果与路由关系。更新技能时同步更新本文件。
> 最后更新：2026-12-08

## 商业计划书评审

- [pitch-deck-reviewer](skills/pitch-deck-reviewer/SKILL.md) 用八个加权维度和逐页证据审视投资叙事、采购需求、竞争、财务、团队和资金用途。[量表](skills/pitch-deck-reviewer/references/evaluation-framework.md)与[输出模板](skills/pitch-deck-reviewer/references/output-template.md)随包存放。
- 上游为 [OneWave-AI/claude-skills 固定版本](https://github.com/OneWave-AI/claude-skills/tree/57e9c62bc97c0e941c79811f2a460bcb109bfa72/pitch-deck-reviewer)，2026-12-08 引入，附 [MIT 许可证](skills/pitch-deck-reviewer/LICENSE)。包内四个 Markdown 文件及许可证已逐件按上游 Git blob 校验。
- 科技中试项目可用本技能定位商业证据缺口，用[多专家交叉评审](proposal-writing/skills/cross-panel-review/SKILL.md)复核采购、交付、财务之间的取舍。投资演示稿的加权分仅评价材料对投资机会的说明程度，政府项目按当期模板评议。具体项目和评审结果保存在相应项目目录。

---

## 0. 架构总览

```
事实源 mylib/                        端点（junction）
├── paa/           专利族            → 项目 .claude/skills/ + .grok/skills/；四端 ~/.{claude,codex,kimi-code,grok}/skills/
├── proposal-writing/ 申报书族        → 单入口 proposal-writing；写作与评审内部路由
├── skills/        论文族+检索族       → 四端 skills 目录
├── Paper_CCF/     投稿画像          → Claude/Codex/Kimi
├── RepLLM/  ARA/  HarnessBank/ …    → Claude/Codex/Kimi
└── 四路由：proposal-writing（申报书）/ paa（专利）/ paper-writing（论文）/ npl-prior-art-search（检索）
Grok 专利端：skill-runtime/repair_grok_skills.ps1 → ~/.grok/skills（专利叶技能+paa 路由）
         + 项目 .grok/skills（paa 路由 + cluster + toolkit，shadow 掉 .claude/skills/paa 整树）
         + .grok/workflows/cn-patent.rhai；适配器 paa/adapters/grok.md
```

路由原则：说人话触发 → 族内按状态二次派发 → 出口确定性门禁兜底（validate.py / claim_formal_check / 禁编造口径）。

---

## 1. 专利族（`paa/`，路由入口 `paa`）

### 1.1 paa — PAA（Patent Application Artifact）框架
- **来源**：本项目（zhuanlishenqing）方法论沉淀；架构移植自 ARA（论文）→ GPA（基金）→ PAA（专利）的领域可移植性三连证。上游思想同 ARA（arXiv:2604.24658）
- **用处**：把一案产物编译为四层机器可执行工件（`logic/ application/ trace/ evidence/`）+ MANIFEST；四道硬门禁：①客体适格（法25/2.2）②新颖性/创造性证据绑定 ③充分公开（法26.3）④禁编造对比文件
- **效果**：`validate.py` 24 项 Seal Level 1 检查 + 四门禁程序化；example（P05-1）24 PASS 0 WARN 0 FAIL；历史教训：P03/P07 死在客体适格、P06-2 充分公开风险——均已成门禁条款
- **配套**：`engine/patent_ara/`（纯 stdlib Python 引擎：解析→claim 分解→incopat 集成→三步法→四门禁→AHP-SEM→export_paa，7 项测试全过）

### 1.2 incopat-search
- **来源**：incoPat 开放数据平台真实 API，厦门大学平潭研究院测试账号（授权至 2026-08-31，测试域 apitest.incopat.com）
- **用处**：真实专利查新——17 子命令：search/count/semantic/info/family/citation/claim/spec/legal/value/assign/licence/reexam/oned1/oned2/twod/batch
- **效果**：三步漏斗（semantic 语义召回→search 关键词补充→claim/spec 精读比对）为查新基线；2026-08-26 联调扩展 ipc/ipcm/status-lite/lgd 字段；凭证存 `paa/skills/incopat-search/scripts/credentials.json`（gitignore）

### 1.3 patent-grant-scorer
- **来源**：项目 AHP（四专家群决策）+ SEM（结构方程）方法论
- **用处**：授权成功率预测——客体适格/新颖性/创造性/充分公开/撰写质量五潜变量 16 指标；多专家仲裁版（拜占庭-马尔可夫异常评分处理、跨轮版本漂移、同批案件相对公平）
- **效果**：P05-1 修改后评估概率 0.461（入 PAA example scoring.json）；外部端点持续演进中（references/ 三篇 + tests/ 已入库）

### 1.4 cnipa-drafting-workflow / patent-disclosure-skill / cn-patent-application-cluster / paa-patent-toolkit
- **来源**：项目工作流 + Codex 原生集群
- **用处**：cnipa-drafting=四件套起草+RRAG 审查环；disclosure=项目文档挖专利点出交底书；cluster（Codex）=挖掘/检索/撰写/评审/打包编排；toolkit=Codex 侧模块路由（mylib-first）
- **效果**：闽投申报 10 篇（P01-P06×2）全套产物即此流水线输出；确定性检查 `claim_formal_check.py` + `patent_static_check.py` 对真实案件跑通

### 1.5 通用专利技能（skills/）
- **claims-drafting / specification-writing / patent-pipeline / shared-references**：来源=外部 patent skill 套件；三端原已装，统一时收敛为 mylib 单一副本
- **用处**：权利要求/说明书撰写（CN 两部式）、共享格式规范（patent-format-cn/ep/us、prior-art-databases）
- **2026-09-14 改道**：patent-pipeline 原版串联 9 个 slash command，实测 **7 个在任何端从未实现**（`/prior-art-search`、`/patent-novelty-check`、`/invention-structuring`、`/figure-description`、`/embodiment-description`、`/patent-review`、`/jurisdiction-format`）。溯源确认**非搬运丢失**——ARIS 上游 `42-wanshuiyin-ARIS` 是论文套件，本身无这些 skill，系改编时从未写出，故不可恢复、只能改道。已重写 patent-pipeline 为**薄路由**（派发到 paa 族 + cnipa-drafting-workflow，不新增平行流水线），并清除 claims-drafting / specification-writing 内 4 处同类失效引用。管辖收敛为 **CN 单管辖**（US/EP 超项目范围，格式文件仅作参考保留）
- **效果**：全部引用路径已核验可达；生产路径仍为 `/patent` → patent-orchestrator → paa 族，本组仅作 CN 文本技法补充

---

## 2. 论文写作族（`skills/paper-writing` 路由）

### 2.1 ARA — Agent-Native Research Artifact
- **来源**：论文《The Last Human-Written Paper: Agent-Native Research Artifacts》（arXiv:2604.24658）+ 仓库 AmberLJC/Agent-Native-Research-Artifact（MIT，同步 commit e52a925 / 2026-08-29）
- **用处**：把 autoresearch 变成结构化可验证产物。8 子技能：research-manager（过程记录）/ compiler（编译，Seal L1 结构校验）/ rigor-reviewer（认知审查，Seal L2）/ research-visualizer（轨迹 HTML）/ research-foresight（grounded 提问）/ context-drop（单 URL 分享）/ research-fuzzer（fuzzer 式调查）/ submit-ara（发布）
- **效果**：论文实测 PaperBench 问答 72.4%→93.7%、RE-Bench 复现 57.4%→64.4%（"保留失败轨迹"是关键）；本地 24 个 ARA artifacts（Stock_benchmark 6 + geo-benchmark 18）Seal Level 1 全 PASS
- **四层结构**：PAPER.md（~200 token 渐进披露）+ logic/（认知层）+ src/（物理层）+ trace/exploration_tree.yaml（探索图，死路一等节点）+ evidence/（原始证据）；跨层绑定、溯源标签

### 2.2 博导推荐表达三件套（2026-08-29 接入，已 ARA 式收敛）
| 工具 | 来源 | 用处 | 融合决策 |
|---|---|---|---|
| **Supervisor-Skills** | HKUSTDial/Supervisor-Skills（**CC-BY-NC-SA-4.0 非商用**） | 导师式方法+专项 Skill | **收敛为 paper-writing 子技能**（`skills/paper-writing/skills/` 下 junction 指向上游源，不独立注册）：paper-polish（忠于原意润色，"需作者确认"机制）/ paper-writer（证据门控正文）/ intro-drafter（六段式引言）/ pre-submission-reviewer（五维投稿前审查）/ idea-evaluator（五维选题评估）/ figure-designer（核心三图审计）。deep-research 重名冲突不融合 |
| **research-writing-skill** | Norman-bury/research-writing-skill | 长项目工程系统（术语表/证据图/进度回写，工社医法分流） | **收敛为子技能**（长项目场景按需加载）；短摘要润色场景"流程比正文重" |
| **academic-paper-skills** | lishix520/academic-paper-skills | 哲学/跨学科：strategist 分析平台→composer 逐章写作（28/35 大纲门槛） | **收敛为子技能链**：strategist → composer；需 8-10 篇样例风格校准 |

### 2.3 其他写作/评估执行器
- **paper-meta-review v1.1（2026-11-15）**：维护源 [`skills/paper-meta-review`](skills/paper-meta-review/SKILL.md)。逐段/章节范文对比、同席修订复评、跨席证据裁决、三种比较集合排名；按需加载 [`Paper_CCF共享协议`](Paper_CCF/resources/comparative-revision-calibration.md)。蒸馏依据为闽投C11/R14/C12实际读者稿和纠错记录，含标签转录错误、原理初等与功能强证据的等级校准、P1同分名次漂移；不是录用模型。新增stdlib排名助手及行为测试，V3权重不变；来源与限制见[案例](Codex-Academic-Research/digests/mintou-review-calibration-2026-11.md)。此前仅存在用户目录的副本归入mylib维护源，运行时manifest同步登记。
- **academic-research-suite**（Academic-Research-Skills-Codex）：ARS 学术全流程（outline→draft→revision+审稿模拟）
- **academic-humanizer**（v0.3.3）：学术化改写降 AI 痕迹，保事实/引用/数字
- **idea_spark / scoop_check**（微软 ResearchStudio-Idea）：可证伪想法生成 / 查重先防
- **Paper_CCF**（paper-ccf）：投稿路由与会场标定评审——期刊/会议画像（fit/证据门槛/APC/审稿模式/desk-reject 风险/备选）；评审请求按需加载 [`evidence-calibrated-review.md`](Paper_CCF/resources/evidence-calibrated-review.md)。2026-10-01 从 LightGMEM 的 AAAI/paperreview.ai 原评审及自身报告复核中提炼机制反例、跨表/子集/取整核查、实验归因与文献时间边界；加入 stdlib 数值助手 [`audit_review_numbers.py`](Paper_CCF/scripts/audit_review_numbers.py)，用输入账本实际核查加总、倍数与差值。源路径、验证和回放局限见 [`案例蒸馏`](Paper_CCF/resources/worked-examples/lightgmem-review-distill.md)。这是单案例方法升级，不是已校准的录用概率或通用能力排名。
- **逆向复现族**：repllm-content-parse（PDF→paper.json）→ paper-to-code（Paper2Code 三阶段：规划 UML+依赖图→逐文件逻辑→依赖序生成）→ experiment-code / experiment-design / paper-compilation（LaTeX 编译）
- **harnessbank-gated-evolution**：研究自动化 agent 栈进化（非论文写作本体）

---

## 3. 检索族（`paa/skills/npl-prior-art-search` 路由）

### 3.1 执行器（9+1）
| 工具 | 来源 | 覆盖 | 实测效果 |
|---|---|---|---|
| paper_search | 微软 ResearchStudio-Idea | 六源并发（arXiv/DBLP/OpenAlex/OpenReview/S2/Crossref），自动年份 | NPL 初扫基线 |
| academic-search | ustc-ai4science（570★，MIT） | arXiv/S2/OpenAlex/Crossref/Unpaywall/PubMed/GS/知网；两段式检索；CCF 分级；OA PDF 级联 | 中文/CCF 线首选 |
| paper-search-pro | O0000-code（147★，Apache-2.0） | 七源四档（Quick→Audit）+ PRISMA-S + 中科院/JCR 分区 + NSSD/yiigle 中文 | 系统综述深度扫描 |
| papers-skill | sickn33/agentic-awesome-skills | S2 2 亿篇 + arXiv PDF（自带 CLI） | 无 key 通道 |
| scholar-search | mrshu/agent-skills | uvx 四 CLI：s2cli/openalexcli/arxivy/dblpcli | 引用追溯主力 |
| literature-search / deep-research / literature-review / citation-management | lingzhi227/agent-research-skills | S2/arXiv/OpenAlex→JSONL+BibTeX；六阶段系统综述；多视角对话综述；BibTeX 管理 | deep-research 系脚本默认读 S2_API_KEY |
| anysearch | AnySearch Team（claude-user-skills） | 通用实时搜索（web/学术/专利垂直域） | 兜底层 |

### 3.2 关键经验（实测 2026-08-29）
- **查询拆短**：arXiv/DBLP 是关键词匹配，长句 0 命中（"knowledge graph retrieval augmented generation hallucination"→arxiv=0；"graph RAG hallucination"→5733 条）
- **中文线降级**：OpenAlex 中文语义对工科技语召回差（返回教学/法医噪声）；知网/GS 需 Chrome CDP（未开时如实标注"未检索"）；工科以英文检索为主
- **限流**：S2/OpenAlex 已配 key（环境变量 S2_API_KEY + ~/.paper-search-pro/config.yaml）；突发连发仍会瞬时 429，重试前等 ≥10s
- **合规**：每条 NPL 带真实 DOI/arXiv ID+检索日期；WebSearch 摘要=source-degraded 线索；不绕付费墙

---

## 4. 领域专项与工具

- **mw-\*（管理世界，11 件）**：事实源 mylib/skills/（自 Claude 插件缓存拷贝）；Claude 走插件机制，Codex/Kimi 走 junction；选题/综述/机制/政策/复现/投稿/回复全套
- **aers-powergrid-bridge / codex-ars-powergrid**：电网/AI 论文域路由（AERS/ARS 最小必要子技能）
- **论文升级经验族（2026-09-22 新增）**：`Codex-Academic-Research/digests/mdpi-information-upgrade-2026-09.md`（MA-SQLGrid 迁 MDPI Information：长度控制、图表预算、补充材料迁移、新证据入稿判据、打包投递纪律）+ `Codex-Academic-Research/tools/manuscript_display_audit.py`（页数/末页余量/图表清单/孤儿图/双源一致/哈希 的确定性审计，失败即退出码 1，可挂 paper_harness 的 `custom:` 验收）；期刊侧场标定写入 `Paper_CCF/journals/mdpi-information/SKILL.md`（标定版本 2026-09-22.1），通用规则与 issue 类型追加进 `paper_harness/resources/paper_experience_digest.json`
- **Zero_Carbon（2026-10-26，公开页补遗 2026-10-27）**：事实源 `skills/Zero_Carbon/`。从 `D:/aicoding/zero` 的 19 份 PDF 与 2 个已保存产品页蒸馏的零碳园区工作技能：国家级试行核算与 2023 年电力因子、零碳工厂指导意见、江苏三类路径、EIP v2 / OECD、2015 年能源管理指南、泵与空压手册、七篇仿真论文、HOMER Grid 1.9 导航页、ThingJS-X 方案页、IES STEP-WISE 2024-12-16 指南。2026-10-27 另读公开网页并写入 `references/public-supplements.md`：HOMER 逐步平衡与六污染物排放、ThingJS 平台四种数据对接、PVWatts V5 与 SAM 参数不可混用、Annex 60 结论章的三标准。ASHRAE 正文按其页面声明不收录。官方数字只在 `references/carbon-accounts.md`。零碳项目 `.grok/skills/Zero_Carbon` 是指向本目录的 junction。
- **skill-runtime/**（新）：三端 skill 路径审计/修复运行时 + ara/paa/paper-ccf 路由器（外部端搭建）
- **素材库**（未进活跃层，按需启用）：Auto-Empirical-Research-Skills（顶层 22 件，统计/计量/降AIGC）、Research-Paper-Writing-Skills（彭思达方法论）、cnki-skills、gs-skills、thesis-writing-skill 等

---

## 5. 凭证与合规清单

| 项 | 位置 | 状态 |
|---|---|---|
| incoPat 凭证 | `paa/skills/incopat-search/scripts/credentials.json`（gitignore） | ✓ 授权至 2026-08-31 |
| OpenAlex key | `~/.paper-search-pro/config.yaml`（0600） | ✓ 已配（2026-02 起强制） |
| S2 key | 环境变量 `S2_API_KEY` + psp config | ✓ 已配并实测（2026-08-29） |
| NCBI/CrossRef | psp config 可选位 | 未配（医疗线增强用） |
| 禁编造 | 对比文件号必须真实 API 返回 | 硬约定 |
| 许可注意 | Supervisor-Skills=CC-BY-NC-SA-4.0（非商用）；research-writing-skill/academic-paper-skills 待核 | 商用前核 |

---

## 6. 效果时间线（2026-08）

- 08-21：专利四件套流水线 + incopat API 接入（授权账号实测）
- 08-22：PAA 上线（ARA→GPA→PAA 三连证）
- 08-25：mylib 建档，PAA/五技能同步
- 08-26：incopat 联调扩展字段（ipc/status-lite）
- 08-27：P05-1 v3（封箱+元适配），CN121659916A 退出语义 top5
- 08-28：学术检索组安装（8 件）+ NPL 路由 + OpenAlex key
- 08-29：单一事实源重构（三端 99+ junction）→ S2 key → ARA 对齐上游 e52a925（8 子技能）→ 逆向复现族 → 博导三件套融合 → 本 wiki
- 09-12→09-15：MA-SQLGrid 迁 MDPI Information（v1/v2/v3）；两路独立评审（paperreview.ai + mylib 投稿前审计）合并处理，新增免训练共识基线与 11 条核实引用
- 09-20→09-22：60 题现场批与 640 题扩展批入稿（判据先写、结果后判）；正文 42→30 页瘦身；同刊/同域对标评审（F-1…F-6）；图表密度修复回迁为四联结果图，定稿 31 页 3 图 6 表并投递作者包
- 09-22：本轮经验蒸馏入库——`Codex-Academic-Research` 新增 case digest + 确定性审计工具，`Paper_CCF` Information 画像升级到 2026-09-22.1，`paper_harness` 经验契约新增 5 条规则/5 类 issue/mdpi_information overlay（19 项 smoke 全过）
- 09-25：授权率升级（PAPERS-GRANT-RATE-26，蒸馏自 zhuanlishenqing/docs/专利申请技巧论文.zip 26 篇论文研读）——新建 `paa/references/oa-response-playbook.md`（OA 答复武器库：五步法/朱丽莎第二作用模板/协同效应/反后见之明/禁止反悔/单独对比核实）；cluster references 三件套注入（claim-strategy 独权最小化+星型布局+功能性特征、review-gates 新增 Gate F + Gate A/C 补强、disclosure-structure 撰写规则 6 条）；paa/references 四门禁补强（Gate 1 三要素闭环+删商业词、Gate 3 逐特征效果+实验数据+协同数据）+ validation-checklist 对齐检查 + paa-schema 定义 oa_response_plan.md schema；3 个 agent toml 约束注入；grant-scorer/cnipa-drafting-workflow knowledge/claims-drafting 同步升级；安装端为 symlink 即时生效

## 申报书族（2026-10-07 新增，`proposal-writing/`）

- **入口**：[proposal-writing/SKILL.md](proposal-writing/SKILL.md)；运行时 [单入口](skill-runtime/routers/proposal-writing/SKILL.md)，由 `skill-runtime/manifest.json` 注册，三个上游 skill 不独立注册。
- **分类**：科研基金 → fund-research-content-writer；科技项目 → research-grants；教改 / 人才计划 → doc-coauthoring，各有 [内部适配说明](proposal-writing/README.md)。
- **来源**：Chinese-Grant-Writer-Skills、K-Dense scientific-agent-skills、Anthropic skills，固定版本、完整文件清单和许可依据见 [sources.json](proposal-writing/upstream/sources.json) 与 [模块说明](proposal-writing/README.md)。
- **口径**：当年指南和模板优先；事实注明材料编号；缺项【待补】；不编造文献、数据、成果、指标、经费或单位承诺。先缺口和提纲，再逐节起草并独立审查。
- **验证边界**：26 个上游文件通过 Git blob/SHA-256 与完整性检查，注册与路径审计通过；真实项目写作及申报结果未验收。doc-coauthoring 固定版未见单独 LICENSE，保留 README 许可概述与不确定性。


## 申报书评审与修订能力更新 2026-10-08

- **多专家协同评审**：通过既有申报书入口调用[交叉评审技能](proposal-writing/skills/cross-panel-review/SKILL.md)。固定基线、逐席评议、协调冲突、验证新版，附[可运行的计分与双向认可示例](proposal-writing/skills/cross-panel-review/references/example.json)。

- 维护入口仍为 proposal-writing；四类申报写作路线保留，新增 review-revise 内部路线，不额外注册评审叶技能。
- 引入固定版本 review-grant（d12975697b8603ec4dd6f0e922fcc1251d5355d1）与 peer-review（92ace75ac21efe19a620434e0ca4e356081fe807）。原文、许可及完整文件来源记录保留；review-grant 的本地入口与原始快照分别记录，不能把适配文件当成上游原文。
- 采用五类独立审查视角加第六仲裁视角，核查指南、原句、证据和可执行修改；外部证明未到仍保留 needs_external_evidence/partial，不输出官方评分、资助建议或获批概率。
- 本地修订台账校验器检查结构、来源标识、状态及占位；51个固定上游文件来源校验和10个合成台账测试通过。此结果不证明材料真实、外部授权已落实或项目已获批。
- 专业中文编辑减少教学式元说明与空泛套话，保持研究问题、创新、任务、验收和团队证据对应；不承诺AI检测结果。私人申报资料和案例审查记录留在各项目，不存入技能库。
- 使用与来源详见 proposal-writing/SKILL.md、references/review-revise.md、README.md 及 upstream/sources.json。

## 电网项目评审能力更新 2026-10-11

- 保留proposal-writing单入口和既有六角色，电网/能源科技项目评审及大型指南能力学习按需加载 [领域适配](proposal-writing/references/power-grid-review.md)。普通申报任务不强制加载领域标准。
- [能力profile](proposal-writing/references/power-grid-review-profile.json)收录10种通用推断能力、30个审查问题和22个公开来源入口；题录读取层次、版本核验时点和适用边界明确，不存私人申报书、内部评分、指南原文或私人路径。
- 新增 [依据校验器](proposal-writing/scripts/validate_review_basis.py)及合成测试，检查声明中的来源层次、版本、生效、机构/批次/类别/阶段与采用关系；历史/题录可作软参考，不能自动作为硬要求。[记录格式](proposal-writing/references/review-basis-schema.md)说明CLI和示例。
- 用户明确要求时可输出内部工作评分并公开自定维度；不称官方权重或获批概率，文本与材料状态分开，来源不适用及外部补证由仲裁角色复核。
- 校验只证明记录结构及声明一致；需实际原文、专家判断和业主确认才能评价技术、材料与正式条件。固定上游快照不改写，适配仅在本地维护层。
- 验证：23项新依据/能力库测试与10项原台账测试通过；独立合成前向评审区分本轮要求、历史装备条件、标准题录和补证缺口。51件上游来源、主入口/运行时格式及路径审计通过。profile保留22条题录/历史/未知状态提示，不将参考资料伪标成已读全文。
