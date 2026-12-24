# Poteto

[简体中文](#简体中文) · [Skill instructions](SKILL.md) · [Upstream pstack](https://github.com/cursor/plugins/tree/48669ee2546d78385e7ef9373fa389050f03b910/pstack)

Turn a rough idea, a reference, or an existing draft into one prompt you can give to an AI. In Codex, type `$poteto` followed by what you have in mind.

> $poteto I want to understand how two AI creators got started. I'm still figuring out what I want to make.

“Got started” could mean choosing a topic, finding a format, or attracting an audience. The distinction changes what you should look at. Early videos can show how each creator introduced a topic. Explaining audience growth also takes historical data.

## How it works

A single invocation combines three instructions from Lauren Tan’s pstack.

1. [Reframe](references/reframe.md) identifies possible meanings of your request, teaches useful terms through examples with checked sources, and draws on related fields.
2. [Sharpen](references/sharpen.md) adds the original material, methods, tools, and evidence a professional would use, while keeping the scope intact. The prompt asks the executor to try out choices an experiment can settle.
3. [In your own words](references/in-your-own-words.md) restates the goal and the problem so you can correct any assumptions.

The skill uses your language. When a choice depends on you, it asks through the Codex question interface and waits for your answer. By default, it delivers the prompt and stops. Plan and a separate pstack installation are unnecessary.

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

### 一次调用，三个步骤

1. [Reframe](references/reframe.md) 从你的原话和材料里辨别可能的需求，结合可核实的实例讲解专业词汇，并介绍相邻领域的做法。
2. [Sharpen](references/sharpen.md) 保持任务范围，补充专业人士会用的原始材料、方法、工具和判断依据。能靠实验决定的事，写进提示词交给执行者验证。
3. [In your own words](references/in-your-own-words.md) 用自己的话复述你的目标和要解决的问题，方便你发现并纠正误解。

Poteto 用你的语言回答。遇到需要你决定的取舍，会通过 Codex 提问界面等你回答，再把更正合并到最终提示词中。核实来源需要联网，交互提问需要当前环境提供 `functions.request_user_input_async`。

### 安装与更新

首次安装可在 PowerShell 或 Unix 终端运行以下命令。

```sh
git clone https://github.com/XiaoSQM/poteto.git "$HOME/.agents/skills/poteto"
```

只在某个项目中使用时，把目标目录换成项目根目录下的 `.agents/skills/poteto`。已通过 Git 克隆的用户可在原目录运行 `git pull --ff-only` 更新。

## Credits

The three reference files reproduce the original instructions from [Lauren Tan’s pstack 0.15.51](https://github.com/cursor/plugins/tree/48669ee2546d78385e7ef9373fa389050f03b910/pstack/skills) under the [MIT license](LICENSE). [XiaoSQM](https://github.com/XiaoSQM) maintains this independent Codex integration.
