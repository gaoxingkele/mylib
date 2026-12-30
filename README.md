# aicoding/mylib — shared skill & paper library

## Canonical library root

- The only maintained source root is `D:/aicoding/mylib`.
- The legacy sibling directory named `Lib` is retired and must not be used by runtime links, scripts, or documentation.
- User-level Codex skills are installed as junctions into curated sources under this repository.
- **技能来源/用处/效果/路由全知识 → 见 [`WIKI.md`](WIKI.md)**（2026-08-29 起，技能变动同步更新）

## GitHub 同步

本机的 Windows 任务 `Mylib-GitHub-Sync` 在当前用户登录期间每小时同步已提交的 `main` 与 GitHub `origin/main`。远端领先时仅快进，本地领先时推送；分叉或传入提交与工作区冲突时保留现场。可在 `%LOCALAPPDATA%/MylibGitSync/last-result.txt` 查看最近结果。[同步脚本](tools/sync-mylib.ps1)

## Coding Agent 中央 MCP

- [Agent Hub 试点源码与接入说明](tools/agent-hub/README.md)包含多机任务上报、额度采集、窗口反馈、mylib 经验回流和 SQLite 备份换库。

## 百度网盘上传 / 下载

- [`baidu_netdisk/`](baidu_netdisk/README.md)：BaiduPCS-Go 封装（`login_bduss` / `ls` / `mkdir` / `upload` / `download`，整盘可访问）＋按月打包增量上传（`pack_and_upload_by_month`，签名变化才重传）。
- 凭证只保存在本机 `%APPDATA%\BaiduPCS-Go`，BDUSS/STOKEN 不入库；Git Bash 直接调 exe 需 `MSYS_NO_PATHCONV=1`。

## Proposal writing / 申报书

- Main module: [`proposal-writing/`](proposal-writing/README.md), entry [`SKILL.md`](proposal-writing/SKILL.md).
- Internal routes: 科研基金 → `fund-research-content-writer`; 科技项目 → `research-grants`; 教改 / 人才计划 → `doc-coauthoring`.
- Three complete upstream skill snapshots, pinned provenance and licenses; current guides, templates and numbered evidence govern every draft.
- Runtime registers only `proposal-writing` through `skill-runtime/routers/proposal-writing`; leaf skills load on demand.
- [Cross-panel review](proposal-writing/skills/cross-panel-review/SKILL.md) supports independent specialist reviews, conflict resolution and version-by-version scoring with reciprocal votes.
- [Pitch deck reviewer](skills/pitch-deck-reviewer/SKILL.md) assesses investor presentations slide by slide across eight weighted dimensions. For government-funded pilots, retain the call's own template and evidence criteria.
- Power-grid proposal review uses [the domain adapter](proposal-writing/references/power-grid-review.md), reusable competency cards and a local source-applicability checker; current calls and evidence govern requirements.

## Patent application toolkit

- Entry: `paa/README.md` and `paa/SKILL.md`
- Portable skills: `paa/skills/`
  - `cn-patent-application-cluster` — Codex-native CNIPA mining, drafting, review, and packaging workflow
  - `incopat-search` — real incoPat prior-art retrieval
  - `patent-grant-scorer` — AHP+SEM grant-readiness scoring
  - `cnipa-drafting-workflow` — CNIPA drafting and examiner-loop workflow
  - `patent-disclosure-skill` — project material to technical-disclosure workflow
- Companion Codex agents: `paa/agents/cn-patent-*.toml`
- Inventory, installation paths, provenance, and secret-handling rules: `paa/PATENT_TOOLKIT.md`
- Patent-specific plugin scan: `paa/plugins/README.md`

The library contains templates and code only. Runtime credentials, `.env`
files, incoPat token caches, and local account files are intentionally excluded.

## ResearchStudio-Idea (arXiv:2607.04439)
- Code: `ResearchStudio/` (sparse/full clone of microsoft/ResearchStudio)
- Skill source: `ResearchStudio/ResearchStudio-Idea`; Codex installs only the three selected leaf skills.
- Paper PDF: `papers/ResearchStudio-Idea_2607.04439.pdf`
- Agent skill junctions: `~/.claude/skills/{idea_spark,paper_search,scoop_check}`

Method used by powergrid journal distill: outcome-grounded **pattern cards**
(definition / operational signature / when-to-apply / evidence expectations /
failure modes), paper tagging, and journal-level composition profiles.

## RepLLM (arXiv:2509.21074, SIGCOMM 2026)
- Paper PDF: `papers/RepLLM_2509.21074.pdf`
- Library entry: `RepLLM/` (skill + CPA schema; **upstream code not public**)
- Skill source: `RepLLM/`.
- Agent skill: `~/.claude/skills/repllm-content-parse` (junction)

Powergrid reuse: **Content Parsing only** → structured `paper.json` evidence
geometry for journal distill (`repllm_cpa_journal_distill.py`). Do **not** mass-run
Architecture/Code/Audit agents on the OA journal corpus.

## HarnessBank (arXiv:2607.13683, EverMind)
- Paper PDF: `papers/HarnessBank_2607.13683.pdf`
- Library entry: `HarnessBank/` (skill + powergrid adapt note; **upstream code not released yet**)
- Skill source: `HarnessBank/`.
- Agent skill: `~/.claude/skills/harnessbank-gated-evolution` (junction)

Powergrid reuse: **gated credit + WHERE×WHY gene bank** for evolving research-agent
harnesses (prompts/tools/runtime/recovery), not as a paper-drafting engine. See
`HarnessBank/powergrid_adapt_note.md`.

## Auto-Empirical-Research-Skills (AERS)
- Repo: `Auto-Empirical-Research-Skills/` (cloned from `brycewang-stanford/Auto-Empirical-Research-Skills`)
- Scope: very large catalog (skills + tools + workflows) for empirical research.
- Integration strategy: **selective absorption**, not full import.
- Bridge skill: `skills/AERS-powergrid-bridge/SKILL.md`

Useful absorbed modules for paper writing:
- literature tooling orchestration (`71 ... literature-review-tools`)
- citation verification (`62 ... citation-checker`)
- figure/table audit (`54 ... figure-table-audit`)
- bilingual de-AIGC (`48 ... de-AIGC-skills`)
- optional post-draft pipeline orchestrator (`67 ... paper-pipeline`)

## Graph Wiki
- Entry: `LLM_Wiki/README.md`
- Graph: `LLM_Wiki/graph.md`
- Nodes: `LLM_Wiki/nodes.md`
- Playbooks: `LLM_Wiki/playbooks.md`

## Powergrid paper capabilities (mirrored from project)
- `Paper_CCF/` — journal skills (copy of `~/.claude/skills/Paper_CCF`)
- `ARA/` — ARA orchestration skill
- `powergrid_paper/` — literature scripts, distill metadata, CMC style, journal templates
- Details: `powergrid_paper/README.md`
- Note: PDF corpora remain in `D:/aicoding/powergrid_benchmark/papers/literature/` (not mirrored)

## Codex + Academic Research Skills (ARS)
- Digest: `Codex-Academic-Research/` (姿势 + ARS 用法 + 电网 playbooks)
- Upstream suite: `Academic-Research-Skills-Codex/` → skill `academic-research-suite` (v0.1.24)
- Installed: `~/.codex/skills/academic-research-suite` and `~/.claude/skills/academic-research-suite`
- Bridge: `skills/codex-ars-powergrid/SKILL.md`
- Verify: new chat should list **one** ARS entry named `academic-research-suite`

## Claude user-level skills backup
- `claude-user-skills/` — mirror of `~/.claude/skills/` (9 skills: ARA/paper ×4,
  proposal ×3, anysearch, codex-review-loop), synced 2026-08-25
- Credentials excluded: `anysearch/.env` intentionally not mirrored

## Codex user-level backup
- `codex-user-skills/` — mirror of `~/.codex/skills/` (42 skills), synced 2026-08-25
- `codex-user-agents/` — mirror of `~/.codex/agents/` (18 role prompts), synced 2026-08-25
- Credentials excluded: `~/.codex/{auth.json,secrets/,cap_sid}` never mirrored

## Claude plugins backup
- `claude-plugins/` — `superpowers/` plugin + `marketplaces/`
  (claude-plugins-official, ralph-loop-setup) + install index JSONs, synced 2026-08-25
- Runtime cache (`plugins/cache/`) excluded
