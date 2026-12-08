# 2026-12-08：v1.0.0 冻结版对照证据

本目录是 3 个任务 × 两组 × 每组 3 次的实测证据，不是示例成绩。完整解释见 [实测报告](../../../docs/实测报告.md)。

- protocol.json：模型、CLI、沙箱、Git 快照、评分器和夹具哈希。
- harness/：当时实际使用的 runner、grader、任务、rubric 和参考夹具字节副本；归档留证，不从此目录直接启动 runner。
- summary.json：逐组可重新核算的结果；复查功能分为 null，必须结合下面的裁定。
- review-adjudication.json：非盲评的主 Agent 逐条语义裁定；finding_index 为从 0 开始的报告索引。
- exploratory-findings.json：两个额外缺陷的真实 HTTP 复现；不改变原主评分分母。
- oracle-*.json：正式实验前参考实现的固定验收校准。
- 每轮 result.json：耗时、退出、用量、命令审计、修改文件和独立检查。final.md 汇编进度及最终 agent_message；有文件不代表已在时限内收尾。candidate.patch 保留脱敏后的源代码／测试差异，Vite 生成缓存仅保留路径列表。

认证、数据库、依赖、原始 JSONL/stderr 不在这里。路径和测试连接已脱敏；命令回放须替换 EVAL_ROOT 等标记。超时未记录到用量的轮次不能按零费用处理。

从完整工具包根目录复核：

```powershell
python -X utf8 evals/verify_results.py evals/results/2026-12-08-v1.0.0
```

该脚本核对哈希、样本、算术、文件范围与裁定索引；它不能自动证明语义裁定正确。原始首轮 runner 固定复制 v1.0.0 的 docs；不要直接用它评测带有本报告答案的新版本，否则会产生答案泄漏。新实验应先排除评测报告／答案资料并记录新协议哈希，不与首轮混写。
