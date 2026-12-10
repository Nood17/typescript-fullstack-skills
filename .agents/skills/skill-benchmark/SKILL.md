---
name: skill-benchmark
description: 用真实任务比较有无 Skill 或新旧 Skill 的完成质量、耗时与 token；固定模型、任务和验收，保留原始证据与缺失指标。不把静态评分当性能实测。
license: See LICENSE.txt
metadata:
  upstream-name: skill-creator
  adaptation: Codex evaluation workflow
---

# Skill 性能对照

适配自 Anthropic skill-creator，别名 skill-benchmark 用于避开 Codex 自带 skill-creator。来源与固定提交见 skills.lock.json；上游原文及差异见 docs/skill-patches/。静态内容质量用 skill-judge；普通业务开发不启动此流程。

## 决定测什么

明确被评 Skill/版本、目标任务和可观察验收。使用尚未泄露评分答案的新任务；先冻结验收，再运行。只请求下载或安装时，完成安装和工具验证即可，不自动执行昂贵的全量模型实验。

区分三种结论：格式/结构有效、任务结果正确、耗时/token 有改善。前两者不能推导第三者。试验只覆盖实际运行的任务与环境，不把主观评分宣传为官方认证。

## 运行与取证

1. 固定模型、推理配置、代码基线、工具环境、任务和输入；明确无 Skill/旧 Skill 基线与候选条件。不同条件使用独立上下文与工作副本，无 Skill 方不能读到候选正文、历史答案或评分器。
2. 同一任务每个条件建议至少 3 次；未达到时如实记录实际次数。重复断言命中不是独立缺陷样本。运行顺序交错或随机化，记录缓存/网络差异；并行需用户要求且工具允许。
3. 用户要求双角色时，每个条件使用需求方、执行方两个独立可续接对话。需求方持有原验收，按产物和运行证据反馈；记录接受、返工和未验证。反馈接受不代替独立评分。
4. 沿用实际 Codex CLI 或项目已有评测运行器。原包 scripts/run_eval.py、run_loop.py、improve_description.py 面向 Claude CLI，会创建 .claude/commands；未核对兼容性与隔离目录时不运行，不把 Claude 的触发机制结论套到 Codex。
5. 记录真实 pass_rate、elapsed_seconds、duration_seconds、total_tokens、状态与证据路径。elapsed 是直到退出/截止的观察时间；duration 是完整任务完成时间。超时不能当正常完成。token 未采集写 null，不以字符数、0 或估算补齐。
6. 有 Skill 组按用户既定要求不设 AI 任务总时限；测试/浏览器命令仍设合理挂起保护。比较时披露不同条件的时间预算，不能把解除限制后的完成率变化直接归因于 Skill。
7. 客观验收优先用程序核对；需要主观比较时参考 [grader](agents/grader.md)、[comparator](agents/comparator.md)、[analyzer](agents/analyzer.md)。对照标签对评判方隐藏，比较顺序交换后不一致则保留不确定性；不自动把额外 AI 调用视为已授权。

## 汇总命令

本地适配入口为 [scripts/summarize_runs.py](scripts/summarize_runs.py)，输入 [记录格式](references/codex-runs.md)：

```bash
python -X utf8 .agents/skills/skill-benchmark/scripts/summarize_runs.py runs.json --candidate with_skill --baseline without_skill --output summary.json
```

命令仅处理已存在的 JSON，不启动模型、浏览器或网络请求。差值固定为 candidate − baseline；缺失指标单独计数，样本标准差在只有一次观测时为 null。默认不使用原包 aggregate_benchmark.py 的字符数 token 回退和固定重复次数元数据；原脚本保留用于追溯。

原包 [schemas](references/schemas.md)、报告与 eval-viewer 用于了解其结构；要使用其查看器，先按该 schema 显式转换记录，生成静态 HTML 前审查内容与敏感数据。不能把本地 summary.json 直接冒充原查看器的 benchmark.json。

## 报告

交付方法、实际样本数、条件、正确性、完成/超时、时间与 token 的已知/缺失数量、取舍、失败案例和未验证项。没有真实运行只能报告计划或技术验证；技术冒烟、合成数据测试必须明确标记。修改方法后另存结果，不覆盖历史实验或用隐藏答案反向修正旧分数。
