# Poteto

[简体中文](#简体中文) · [Skill instructions](SKILL.md) · [Research and privacy](references/research.md)

A requirements coach for Codex. Bring a rough idea, an existing prompt, or a result that felt off. Poteto helps you decide what matters, then writes a prompt you can hand to another AI.

## Try it

> $poteto Our booking app goes live next week. It works in the demo. Help me ask an AI to check it properly. Reply in English.

Poteto might ask a question like this.

> I’d start with the booking flow. Try tapping twice, then cancel and check that the slot reopens. That tells us what a customer can see. To find out whether past customers were affected, we’d also need access to historical records. Should this check cover past bookings too?

If you already know the scope, say so. Poteto goes straight to the draft.

> $poteto Write a prompt to test booking and cancellation through the UI only. No code or production data. Report steps, expected behavior, and what actually happened. Reply in English.

**Explicit invocation only.** The skill defaults to Simplified Chinese. You can request another language. By default it drafts the prompt and stops. Ask separately or explicitly in the same request if you also want the task performed.

## Working with Plan

If you have Plan installed, invoke both skills for a single conversation.

> $plan:plan $poteto Help me write a prompt for an AI to analyze two creators’ early videos. I’m still figuring out what I want to make. Reply in English.

Plan manages the questions and records your decisions. Poteto helps you compare options from the first turn. For instance, the same screen recording could teach a technique or tell the story of a mistake. Each goal changes which moments the analysis should focus on. You can leave the format open.

When the brief is ready, ask for the prompt. You get one copyable prompt in chat. Approving it does not run the task inside it.

## Install for Codex

Clone into your personal skills directory. If you already have a folder named `poteto`, check its contents before choosing a location.

```sh
git clone https://github.com/XiaoSQM/poteto.git "$HOME/.agents/skills/poteto"
```

For a single project, clone into `.agents/skills/poteto` at the project root instead. Select `$poteto` in Codex. If it does not appear, restart Codex and check that `poteto/SKILL.md` exists. See the [Codex skills guide](https://developers.openai.com/codex/skills/).

## What happens before a draft

1. **Clarify the outcome.** If two choices change the cost, permissions or acceptance standard, Poteto recommends one, explains the trade-off and asks one focused question.
2. **Check the evidence.** It looks for hidden requirements in authorized inputs and checks public sources with a de-identified query. Say “no web search” for offline work.
3. **Review the draft.** Complex requests get a separate review when the host supports it. The final prompt includes constraints and observable checks.

| Component | Requirements and data access |
| --- | --- |
| [Word reader](scripts/read_requirements.py) | Python 3.11+. Reads selected local files, including comments. For legacy `.doc` files install `olefile` with `python -m pip install olefile`. Text extraction cannot confirm page layout. |
| [Delivery check](references/delivery.md) | Python 3.11+. Reads the current Codex session log locally to match tool receipts. For specified Word inputs it can reuse matching read receipts from the same session. No network requests from the checker. |
| [Browser integration](references/ego.md) | Optional. Uses an existing authorized profile. The Windows helper needs PowerShell 7 and a compatible Ego Lite installation. No profiles or credentials are bundled. |

The assistant can see text returned by the reader. Only provide files you are allowed to share with your AI environment. You can prohibit access to session logs. When tools, reviewers or compatible receipts are unavailable, Poteto should disclose the gap and check manually. The checker cannot enforce compliance across all hosts or establish that a claim is true.

## 简体中文

**Poteto 是一个帮你想清需求、写出可执行提示词的 Codex 技能。** 可以从一句想法开始，也可以带上已有的提示词或让你觉得不对劲的结果。

### 安装

将仓库克隆到个人技能目录。若已有同名文件夹，请先检查内容，避免覆盖自己的版本。

```sh
git clone https://github.com/XiaoSQM/poteto.git "$HOME/.agents/skills/poteto"
```

只想在一个项目中使用，可以将目标目录改为项目下的 `.agents/skills/poteto`。在 Codex 中选择 `$poteto`。如果没有出现，重启 Codex 并确认目录里有 `SKILL.md`。

### 怎么用

还没想清楚时，可以直接说出自己的顾虑。

> $poteto 我们的预约小程序下周就上线。演示能跑通，我想让 AI 认真检查一下，帮我想想该怎么说。

Poteto 会先帮你判断检查到哪一步值得。

> 建议先模拟顾客重复点击预约、取消后重新查看名额。这能判断顾客会遇到什么问题。要弄清过去有没有人受影响，还需要查历史记录。这次要把历史预约也纳入检查吗？

范围已经明确时，可以直接给条件。

> $poteto 只从界面测试预约和取消，不查代码，不碰线上数据。报告要有步骤、预期和实际结果。只给我提示词。

仅在点名时调用。默认用简体中文，交付提示词后停止。需要继续执行原任务时，请明确说明。

### 与 Plan 搭配使用

如果已安装 Plan，可以同时点名两个技能。

> $plan:plan $poteto 帮我完善一段提示词，让 AI 分析两位创作者的早期视频。我还没想好自己适合做什么。

Plan 负责提问和记录决定。Poteto 从第一轮就帮你比较不同做法。比如同一段录屏，教人操作要看步骤是否清楚，讲一次失败的经历则要看转折发生在哪里。你可以先想清楚想讲什么，稍后再决定怎么拍。

确认简报后，告诉它“按简报写提示词”，就能在聊天里拿到一份可复制的完整提示词。确认定稿不会启动提示词里的任务。

### 查证与隐私

- **需求判断**。先查允许使用的规则，区分硬要求、建议和例外。遇到影响投入、权限或验收的选择，先给建议，再问一个关键问题。
- **联网调研**。默认在出稿前用脱敏问题查找公开原文。需要离线处理时，可以直接说“不要联网”。只提供允许当前 AI 环境处理的材料，读取工具返回的内容会进入对话。
- **本地工具**。脚本使用 Python 3.11 及以上版本。读取旧版 `.doc` 需安装 `olefile`。可选的 [Ego 浏览器助手](references/ego.md) 使用本地已有配置，Windows 启动脚本需要 PowerShell 7。
- **独立复核与交付检查**。复杂任务会在环境支持时请另一位智能体复核。检查脚本在本机读取当前 Codex 会话的工具回执，指定 Word 文件时可核对同一会话中该文件先前的读取记录。可以明确禁止读取日志。工具不可用时，改为人工核对并说明缺口。脚本不能保证模型每次都遵守流程。

[技能入口](SKILL.md) · [调研与隐私](references/research.md) · [交付检查](references/delivery.md)

---

Inspired by [@poteto’s public examples](https://x.com/poteto/status/2104744961904394699) and [pstack](https://github.com/cursor/plugins/tree/main/pstack). Independent project by [XiaoSQM](https://github.com/XiaoSQM).
