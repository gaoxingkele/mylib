# metaRSI 研究工作流 V2

V1 的 [SKILL.md](SKILL.md)、`scripts/metarsi.py`、配置与证据账本保持原样。V2 是标准库扩展。它独立管理研究提示版本、修复项、保护项和评审成本。只有显式调用 V2 才会使用该流程。模型准入、验证窗口与交易权限仍由项目原有入口管理。

## 调用边界

通用项目先初始化 V1，再运行以下示例。已有项目守卫时通过项目入口接入 `execute(path, request)`，保留项目锁、校验和授权。DeepKline 专用入口为 `scripts/research/metarsi_event_research.py workflow`，不要向其目录直接运行通用写入命令。

```powershell
'{"op":"status"}' | python scripts/metarsi_v2.py --project D:/example
'{"op":"remember","kind":"protect","version":"baseline","detail":"Preserve time isolation","evidence":"T001"}' | python scripts/metarsi_v2.py --project D:/example
'{"op":"brief","experimental":true}' | python scripts/metarsi_v2.py --project D:/example
```

每次请求从标准输入读一个 UTF-8 JSON 对象。通过 Python 调用时，path 指向该项目的 `.metarsi/workflow-v2.sqlite`。写入采用独立事务，每次保留一个带内容摘要的完整快照。读取校验最新快照，摘要只用于检测意外损坏。请保护文件权限，备份时使用 SQLite 快照。该表适合小规模研究记录，不存放市场数据和模型文件。

## 操作与判据

| op | 输入与行为 |
| --- | --- |
| remember | kind 取 protect 或 repair，另需 version、detail、evidence。拒绝完全重复的记录。 |
| status | 查看当前版本、历史变更、双栏记忆和各轮结果。 |
| brief | 返回当前提示。初始 baseline 为空。只有显式传 experimental=true 才返回实验双栏指令及记忆。不得把包含答案或漏题的记忆交给受测方。 |
| prepare | 见下方示例。保存候选内容、模型、协议、题目摘要与轮次。返回各臂题面和指令。独立协调者只向对应评审发送本臂内容。 |
| score | 提交相同 id、原 sealed 和 runs。逐题输出保留、修复、退化、共同错误，并写入保护或修复栏。统计每万 Token 正确数、净修复、每万配对 Token 净修复及成本差。 |
| activate | 提交已通过确认的轮次 id、expected 当前版本、approved_by 和 reason。只切换 V2 的研究提示。调用者负责核实真实批准权限。 |
| rollback | 提交 expected、approved_by 和 reason，退回上一提示版本。不会删除结果、自动恢复文件或切换预测模型。 |

筛选登记示例仅供临时测试。正式题目必须独立封存。

```json
{
  "op":"prepare","id":"s1","candidate":"clock-review","model":"M",
  "instruction":"Check data availability at issue time.",
  "protocol":{"cases":2,"labels":["clean","leak"],"critical":["leak"],
    "budget_per_arm":1000,"output_limit_characters":100},
  "sealed":{"author":"author-1","order":["v2","v1"],
    "cases":[{"case":"Known at issue time.","label":"clean"},{"case":"Released tomorrow.","label":"leak"}],
    "prompts":{"v1":{"arr":[0,1]},"v2":{"arr":[1,0]}}}
}
```

score.runs 的 v1 和 v2 各自使用类似下列结构。answer 是按本臂题序排列的 JSON 数组字符串。Token 按输入加输出计，缓存包含在输入中。每臂在 prepare 返回预算，执行方负责服务端限额与如实回传实际用量。评分器拒绝超限或不一致的收据。这里的价值只衡量任务正确性和成本。

```json
{"id":"isolated-session-1","model":"M","calls":0,"answer":"[\"clean\",\"leak\"]",
 "usage":{"input_tokens":250,"output_tokens":10,"total_tokens":260}}
```

题序由独立协调者随机生成，编号从 0 开始。报告题号从 1 开始。两版用同一模型、不同会话、零工具调用。净修复必须为正、无新增关键漏检、clean 误报与总 Token 均不增加。单轮通过只开放一次确认。再用新 id 调 prepare，加入 `"confirm":"s1"`，沿用相同候选、指令、模型与协议，使用新作者、独立题目和新会话。确认通过且人工批准才可切换。标准化文本摘要只识别直接重复，语义重叠、真实身份、执行隔离及授权需由协调者核实。

V2 不调用模型。运行 `python -B tests/test_workflow_v2.py` 在临时目录验证独立确认、回退、错误处理与持久化。
