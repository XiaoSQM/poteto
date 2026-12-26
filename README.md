# Poteto

[简体中文](#简体中文) · [Skill instructions](SKILL.md) · [Upstream pstack](https://github.com/cursor/plugins/tree/48669ee2546d78385e7ef9373fa389050f03b910/pstack)

Turn a rough idea, a reference, or an existing draft into one prompt you can give to an AI. In Codex, type `$poteto` followed by what you have in mind.

> $poteto I want to understand how two AI creators got started. I'm still figuring out what I want to make.

“Got started” could mean choosing a topic, finding a format, or attracting an audience. The distinction changes what you should look at. Early videos can show how each creator introduced a topic. Explaining audience growth also takes historical data.

## How it works

Invoke `$poteto` once. Poteto works through three instructions from Lauren Tan’s pstack, one at a time. **It pauses after every step, even when the request is clear.**

1. [Reframe](references/reframe.md) explains possible interpretations, useful terms, verified examples, and ideas from related fields. **Confirm the rewritten request** to move on.
2. [Sharpen](references/sharpen.md) identifies source material, methods, tools, and evidence of success within the agreed scope. It leaves experiments to the executor and personal choices to you. **Confirm the approach and acceptance criteria** to move on.
3. [In your own words](references/in-your-own-words.md) restates your goal and the problem, separating assumptions from decisions. **Confirm this interpretation** to receive one complete prompt.

Read the full draft and its supporting examples in the main reply, then confirm or request changes in the Codex question interface. Each revision includes the complete updated version so you can review it with progress messages collapsed. If a correction changes an earlier decision, Poteto resumes at the first affected step. Confirming the final interpretation authorizes drafting the prompt only. Poteto uses your language. No Plan mode or separate pstack installation is required.

## Install for Codex

For a new installation, run the following command in PowerShell or a Unix shell.

```sh
git clone https://github.com/XiaoSQM/poteto.git "$HOME/.agents/skills/poteto"
```

For a project installation, use `.agents/skills/poteto` under the project root. If you already cloned this repository, run `git pull --ff-only` inside the clone to update it. See the [Codex skills guide](https://developers.openai.com/codex/skills/).

Source verification needs web access. The question interface requires a Codex environment that provides `functions.request_user_input_async`.

## 简体中文

在 Codex 中输入 `$poteto`，后面直接写一句想法、贴一段草稿或附上参考材料。默认交付一份可直接使用的提示词，写到这里就停。无需开启 Plan，也无需另装 pstack。

> $poteto 我想研究两位 AI 博主是怎么起号的。我自己还没想好要做什么内容。

“起号”可能指选题、表达形式，也可能指吸引第一批观众。早期视频能让你看到博主怎样开场、怎样演示工具。要解释粉丝为什么增长，还需要当时的数据。分清这几种目标，才能决定提示词里该要求 AI 查什么。

### 一次调用，分三步确认

1. [辨别需求，补充专业知识](references/reframe.md)。从你的原话和材料找出可能的含义，结合核实过的实例讲解术语，借鉴相关领域的做法。你确认**改写后的需求**，再进入第 2 步。
2. [明确怎么做，怎样算做对](references/sharpen.md)。在已确认的范围内，列出原始材料、方法、工具和判断依据。能靠实验决定的交给执行者验证，个人取舍留给你。你确认**做法与验收标准**，再进入第 3 步。
3. [复述目标，让你看出偏差](references/in-your-own-words.md)。用自己的话复述你的目标和要解决的问题，标出推测。你确认**理解准确**，才会收到一份完整提示词。

**每一步都在正式回复里展示完整成果。** 需求描述、对照表、示例和判断依据可以直接阅读，不用展开“用时”。你在 Codex 原生提问界面确认或提出修改，无需重新输入 `$poteto`。修订后会展示完整新版本，再等你确认。如果修改影响了前面的决定，就回到最早受影响的步骤。确认仅用于推进提示词编写。

Poteto 用你的语言回答。核实来源需要联网，交互提问需要当前环境提供 `functions.request_user_input_async`。

### 安装与更新

首次安装可在 PowerShell 或 Unix 终端运行以下命令。

```sh
git clone https://github.com/XiaoSQM/poteto.git "$HOME/.agents/skills/poteto"
```

只在某个项目中使用时，把目标目录换成项目根目录下的 `.agents/skills/poteto`。已通过 Git 克隆的用户可在原目录运行 `git pull --ff-only` 更新。

## Credits

The three reference files reproduce the original instructions from [Lauren Tan’s pstack 0.15.51](https://github.com/cursor/plugins/tree/48669ee2546d78385e7ef9373fa389050f03b910/pstack/skills) under the [MIT license](LICENSE). [XiaoSQM](https://github.com/XiaoSQM) maintains this independent Codex integration.
