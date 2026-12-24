---
name: poteto
description: "仅在用户点名 $poteto 时使用。把一句想法、参考材料或草稿改写为可直接使用的提示词。"
license: MIT
metadata:
  upstream: "https://github.com/cursor/plugins/tree/48669ee2546d78385e7ef9373fa389050f03b910/pstack/skills"
  upstream_version: "0.15.51"
---

# Poteto

`$poteto` 代表用户明确调用下面三个 pstack 技能。先完整读取三份原文，按顺序执行各自正文，用用户的语言回答。

1. [`/reframe`](references/reframe.md) 从用户原话和原始材料出发，辨别可能的问题，教会用户用专业词汇表达意图。逐一打开并核实引用的实例。
2. [`/sharpen`](references/sharpen.md) 接着深化这份描述，保持原有范围。把能靠实验决定的选择写给执行者，把需要本人判断的取舍留给用户。
3. [`/in-your-own-words`](references/in-your-own-words.md) 对照用户原话，用自己的话向用户复述你理解的目标和要解决的问题。让用户能看出哪些是你的推测。

需要用户决定时，在 Codex 普通模式用 `functions.request_user_input_async` 提问，等实际答复再继续。将更正纳入同一份最终提示词。默认交付提示词，不执行其中的任务。
