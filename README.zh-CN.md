# orca-bot-rsi

[English](README.md) | **简体中文**

> **让你的 AI Bot 团队越用越流畅、越用越聪明、越来越懂你的工作方式。**  
> 一套围绕 **RSI（Recursive Self-Improvement，持续自我进化）** 的多 Agent 协作方法论与零依赖 Python 巡检工具包。

[![Version](https://img.shields.io/badge/version-0.1.0-blue.svg)](CHANGELOG.md)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.10%2B%20stdlib%20only-informational.svg)](#5-分钟本地试跑)

---

## 为什么做这个仓库（我的初心）

如果你长期用 AI 干活，尤其是搭过几个不同分工的 AI Bot（比如负责产品、写代码、做运维、做研究），大概率会遇到同一个挫败感：

**刚搭好的头两天非常惊艳，但用上两三周，它们反而开始变笨、变乱、变吵。**

每次 AI 犯错、返工或者没听懂你意思，我们习惯性的做法就是在 Prompt、记忆或 Skill 文档里多加一句「以后严禁 XXX」「记住必须 XXX」。结果一个月下来，每个 Bot 的说明书膨胀成几千字：
- 规则越写越长，AI 越看越晕，开始选择性无视；
- 几个 Bot 各自记了一套过期的规矩，交接时互相打架；
- 同一个低级错误，上周刚提醒过，下周换个说法又踩一遍；
- 自己写代码、自己给自己打满分，表面全绿，真用起来全是坑。

我整理并开源这套工作流的初心很简单：**我不希望 AI 只是一次性工具，而是想围绕 RSI（持续自我进化）把它养成一个「越用越顺手、越用越聪明、越来越理解我的工作方式和真实需求」的长期搭档。**

好的工作流不是靠人天天当保姆去改 Prompt，而是让团队自己长出两套反射弧：**干完活会趁热反思，过两周会自己做减法。**

> 本仓库开源的只是**脱敏后的通用工作方法与脚手架**，不绑定任何具体业务场景——不管你是做独立开发、SaaS、内容创作还是研究工作流，都可以直接搬走骨架；即便你不用 [Orca](https://orca.dev/)，用 Claude Code、Cursor、Codex 或其他 Agent 框架，核心方法一样能直接落地。

---

## 最懒的用法：直接把仓库丢给你的 AI 读

不想自己啃文档和脚本？把下面这段话直接发给你的 AI，让它替你读完并按你的习惯裁剪：

```text
请读取 https://github.com/liuyejinghong/orca-bot-rsi （重点看 README.zh-CN.md、docs/PLAYBOOK.md 和 docs/ARCHITECTURE.md）。
1. 先用大白话告诉我这套「双环 RSI（事件驱动趁热反思 + 双周只读剪枝 + 文字规则升格机械门禁）」最核心的思路；
2. 问我 2–3 个关于我当前 AI 工具和工作场景的问题，帮我裁剪出一套今天就能落地的最小版本。
```

---

## 核心就一件事：双环 RSI（怎么让 Bot 越用越聪明？）

真正让 AI 团队越用越流畅的，不是“只增不减”的规则堆砌，而是**一快一慢两个闭环**：

### 环 1：事件驱动 · 趁热反思（边干活边长脑子）
平时正常干活绝不搞形式主义复盘，**只在真出事的时候触发**（线上故障、发版回滚、返工 ≥ 2 轮、被你明确纠偏、跨 Bot 配合卡壳）：
1. **先找真病灶，不只口头认错**：当时 AI 看到了什么、错在哪、为什么旧检查没拦住？
2. **能机械拦住的，绝不靠写文字提醒**：如果是能复现的错误，优先补 1 条「旧版跑红、修后转绿」的测试或脚本检查；实在没法机械化的，才精简改写进本地 `SKILL.md`，并在 `memory/rsi-log.md` 里只记 **1 行结构化账本**（`event:<id> | rule:<slug>`）。
3. **跨 Bot 趁热互评 1 个来回**：两个 Bot 交接扯皮时，趁上下文还热，只让涉事双方互发 **1 轮纯事实互评**（`保持什么 + 建议改什么 + 边界归谁`），当场改掉，不留隔夜账。

### 环 2：每两周一次 · 只读体检与剪枝（定期做减法，防越用越蠢）
每 14 天由一个统筹 Bot（比如产品经理角色）先跑一遍 **0 Token Python 预检脚本**，静默只读扫描所有 Bot 的人设、记忆、Skill 和日志，不拉大家回来翻旧账，只干 3 件事：
1. **抓打架与僵尸规则**：谁和谁的口径漂移了？哪条规则写了 30 天一次都没用过？直接建议删掉。
2. **强制升格机械门禁**：某条文字提醒 14 天内反复失效 ≥ 2 次？说明“嘱咐 AI”已经没用了——提议升格成脚本/单测/CI，并**把那条文字规则彻底删掉**。
3. **只给你一张半屏拍板卡**：每两周最多打扰你 1 次，哪些该删、哪些该升格，你点一下就行。

> **自带防形式主义止损线**：如果连续两期双周审计都产不出「真删掉废规则」或「真消除了重复返工」的硬成果，主动降频为月度或直接关停，绝不为了复盘而复盘。

---

## 顺带配齐 4 个「越用越顺手」的小习惯

除了双环 RSI，这套模板还沉淀了 4 个实战里最省心的小规矩：
1. **一张共享黑板（SSOT）**：全团队共用的规矩和项目地图只写在一份只读共享目录（`shared/`）里，改一处全员同步，不各抄各的（绝不存任何密钥）。
2. **写活和审活彻底分开**：谁写的代码或方案，绝不让同一个上下文自己审批，交给独立盲审或只读验收。
3. **低噪异步沟通**：没事就彻底安静（`NO_REPLY`），聊天消息带红绿灯前缀（`✅ 已完成` / `🔔 等你拍板` / `🚨 异常告警`），真正要你做决定时弹带选项的拍板卡（`Needs you`），不淹没聊天框。
4. **待办不烂尾**：跨 Bot 派单自动附带 `Closes-Item: #<id>`，完工回执即刻核销；每周日跑一次 0 Token 扫雷脚本（`sweep_ghost_items.py`），自动揪出吃灰超期的幽灵任务。

---

## 系统架构图（各模块如何串起来）

```mermaid
flowchart LR
    M["team.manifest.json\n(机读策略配置)"] --> INIT["scripts/init_workspace.py\n(离线演示脚手架)"]
    M --> DRIFT["scripts/audit_drift.py\n(14 天环 2 零 Token 预检)"]
    M --> SWEEP["scripts/sweep_ghost_items.py\n(每周零 Token 幽灵卡扫雷)"]
    INIT --> SB["shared/ 共享黑板 (SSOT)\nREADME + TEAM_RULES + SYSTEM_MAP"]
    INIT --> BOTS["各岗位 Bot\nSOUL + MEMORY + skills + rsi-log"]
    BOTS -->|"环 1：事故 / 返工"| GATE["机械门禁 > 文字规则\n(结构化 event/rule 日志)"]
    GATE --> BOTS
    DRIFT -->|"命中漂移/膨胀/复发退出 0"| AUDIT["治理统筹 Bot\n(半屏剪枝拍板卡)"]
    SWEEP -->|"命中超期卡或异常退出 0"| AUDIT
    AUDIT -->|"人类拍板"| SB
    AUDIT -->|"跨 Bot 交接"| BOTS
```

> **定制提示**：`templates/` 与 `docs/PLAYBOOK.md` 默认使用中文，内置 3 个起步角色（`PM` / `CTO` / `Ops`）。想 2 个 Bot 极简起步，只需从复制出的 manifest 里删掉 `ops` 即可。完整机器检查与团队约定边界见 [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)，完整实战手册见 [docs/PLAYBOOK.md](docs/PLAYBOOK.md)。

---

## 仓库目录

| 路径 | 作用 |
| :--- | :--- |
| `README.md` / `README.zh-CN.md` | 中英双语总览、初心说明与快速上手 |
| `team.manifest.example.json` | 示例配置：定义 Bot 列表、防膨胀行数上限、漂移正则、14 天锚点、复发窗口与待办 SLA |
| `docs/PLAYBOOK.md` | 完整中文实战手册：多 Bot 协作、双环 RSI 与 7 天落地路径 |
| `docs/ARCHITECTURE.md` | 脚本机械强制 vs 团队约定边界、环 1/环 2 衔接与安全升级指南 |
| `docs/SANITIZATION_CHECKLIST.md` | 对外发布前脱敏自检清单（自动扫描 + 人工核查项） |
| `templates/shared/` | 共享黑板模板（`README.md`、`TEAM_RULES.md`、`SYSTEM_MAP.md`） |
| `templates/bot/` | 单 Bot 目录模板（`SOUL.md`、`MEMORY.md`、`memory/rsi-log.md`） |
| `templates/skills/` | 3 个可复用 SOP Skill（`bounded-brief`、`pre-delivery-ux-qa`、`biweekly-rsi-audit`） |
| `scripts/manifest_utils.py` | 供各巡检脚本复用的严格 manifest 校验器 |
| `scripts/init_workspace.py` | 安全的离线演示目录脚手架（支持 `--dry-run`，绝不覆盖已有文件） |
| `scripts/audit_drift.py` | 只读环 2 漂移、完整性、膨胀与复发审计脚本（`--precheck`、`--biweekly`、`--json`） |
| `scripts/sweep_ghost_items.py` | 零 Token 分页 Orca 待办幽灵卡扫雷脚本（`--precheck`、`--mock-json`、`--json`） |
| `scripts/check_sanitization.py` | 发布前防泄密扫描器，覆盖正文、二进制、文件名与 git 提交邮箱（`--check-git`） |
| `tests/test_toolkit.py` | 纯 Python 标准库离线单测套件 |

---

## 5 分钟本地试跑

全部脚本仅依赖 **Python 3.10+ 标准库**（零第三方包）。请不要在克隆的公开仓里直接改私有 `team.manifest.json`，把私有工作区留在仓库外部。

```bash
# 1. 禁用 .pyc 写入，并在仓库外创建独立演示目录
export PYTHONDONTWRITEBYTECODE=1
KIT="$(pwd)"
DEMO="$(mktemp -d)"

# 2. 预览初始化脚手架（安全 dry-run）
python3 -B "$KIT/scripts/init_workspace.py" --manifest "$KIT/team.manifest.example.json" --target-root "$DEMO" --dry-run

# 3. 生成独立演示工作区（会把 manifest 快照复制到 $DEMO/team.manifest.json）
python3 -B "$KIT/scripts/init_workspace.py" --manifest "$KIT/team.manifest.example.json" --target-root "$DEMO"

# 4. 跑一遍环 2 漂移、膨胀与复发审计（报告模式退出 0；--precheck 干净时退出 1）
python3 -B "$KIT/scripts/audit_drift.py" --manifest "$DEMO/team.manifest.json" --target-root "$DEMO"

# 5. 跑离线单测与发布前脱敏检查（含 git 提交身份检查）
python3 -B "$KIT/tests/test_toolkit.py"
python3 -B "$KIT/scripts/check_sanitization.py" --root "$KIT" --check-git
```

### 接入真实 Orca 工作区

`init_workspace.py` 只会在独立目录里生成 Markdown 文件，**不会替你创建或注册 Orca Bot**。在真实 Orca 环境里：
1. 先用 Orca 正常创建 Bot（`orca bot create` 或桌面端 UI），只把你需要的模板段落合入各 Bot 目录（`SOUL.md`、`MEMORY.md`、`memory/rsi-log.md`、`skills/`），不要动 Orca 托管的 `bot.json`。
2. 在你的 Orca 根目录（`$ROOT`）放一份私有 `team.manifest.json`（把 `bots[].id` 映射到真实目录名、`bots[].name` 映射到真实 Bot 名）。
3. 先手动跑一遍报告模式确认路径正确，再挂两条 **0 Token `--precheck` 定时任务**（只有查出异常或命中双周日才退出 `0` 唤醒 Bot，平时安静退出 `1`，消耗 0 LLM Token；详见 [Orca Automations 文档](https://orca.dev/docs/cli/automations)）：

```bash
# 请将 /ABS/PATH/TO/KIT、/ABS/PATH/TO/ROOT 替换为你的真实绝对路径，将 PM 替换为你的统筹 Bot 名称

# 每周幽灵卡零 Token 扫雷（每周日 20:30）
orca automations create \
  --name 'Weekly Ghost-Card Zero-Token Sweeper' \
  --bot 'PM' \
  --trigger '30 20 * * 0' \
  --runs-in new \
  --results-to chat \
  --precheck 'python3 -B "/ABS/PATH/TO/KIT/scripts/sweep_ghost_items.py" --manifest "/ABS/PATH/TO/ROOT/team.manifest.json" --precheck' \
  --prompt '先运行 python3 -B "/ABS/PATH/TO/KIT/scripts/sweep_ghost_items.py" --manifest "/ABS/PATH/TO/ROOT/team.manifest.json"，区分采集报错与真实超期卡，再输出 1 份极简清淤摘要。'

# 每双周环 2 RSI 漂移与复发审计（每周日 20:00，由基准周一门控为每 14 天触发一次）
orca automations create \
  --name 'Biweekly Loop-2 RSI Drift Audit' \
  --bot 'PM' \
  --trigger '0 20 * * 0' \
  --runs-in new \
  --results-to chat \
  --precheck 'python3 -B "/ABS/PATH/TO/KIT/scripts/audit_drift.py" --manifest "/ABS/PATH/TO/ROOT/team.manifest.json" --target-root "/ABS/PATH/TO/ROOT" --biweekly --precheck' \
  --prompt '先运行 python3 -B "/ABS/PATH/TO/KIT/scripts/audit_drift.py" --manifest "/ABS/PATH/TO/ROOT/team.manifest.json" --target-root "/ABS/PATH/TO/ROOT"，按 biweekly-rsi-audit 技能输出 1 张半屏剪枝拍板卡。'
```

> 退出码说明：报告模式（不带 `--precheck`）即使查出问题也退出 `0`（仅参数或配置错误才非 0）；`--precheck` 模式适配 Orca Automation 约定（`0` = 唤醒 Bot，`1` = 静默跳过）。创建后建议等一次真实定时触发验证，因为手动点击「立即运行」会绕过 `--precheck`。

---

## 7 天极简上手路线

从小处起步，**第一天千万别一口气建 6 个 Bot**：
- **第 1–2 天**：只建 2 个 Bot（`执行者` + `把关/产品`；把示例 manifest 里的 `ops` 删掉），每个 `SOUL.md` 控制在 1 页以内，先守住「写活和审活分开」。
- **第 3–4 天**：启用 `shared/TEAM_RULES.md` + `Needs you` 拍板卡边界 + `Closes-Item: #<id>` 核销约定 + 严格 `NO_REPLY`。
- **第 5–6 天**：挂上你的第一条 `--precheck` 零 Token 自动化，并开启环 1 结构化 `memory/rsi-log.md`（把 1 个反复犯的错升级成自动化测试）。
- **第 7 天**：跑一次 `audit_drift.py`，把冗余或没人用的条款删掉，完成第一个瘦身闭环。

---

## License

MIT — 详见 [LICENSE](LICENSE)。
