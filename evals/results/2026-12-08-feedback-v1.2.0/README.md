# 第二轮双对话实测证据

完整说明见 [第二轮实测报告](../../../docs/第二轮实测报告.md)。三种条件，每种三个任务各两次，共18个任务、36个独立可续接CLI会话。

- protocol.json：实际模型、冻结提交、资料白名单、源文件哈希和时间政策；旧与优化Skill时间预算为null，无Skill执行方累计360秒。
- harness/：原实验实际执行字节副本，按协议相对路径保存；留证用，复跑请在完整Git克隆中使用评测入口。
- summary.json：逐组算术；accepted表示执行方正常结束且需求方接受，不表示独立质量全过。requester_accepted单独统计真实接受，包含预算耗尽但被接受的任务。
- 每轮 result.json、dialogue.md、*.prompt.txt：双方独立会话ID、全部交付与反馈、命令审计和时间。只发布脱敏消息，不含认证或原始私有会话存储。
- 每轮 executor-0.review.json、review.json：初次与最终复查；本轮没有发生返工，两者字节相同。review-adjudication.json记录非盲评的主Agent语义匹配，索引从0开始。
- candidate.patch：脱敏代码／测试差异，Vite生成缓存仅保留路径，避免发布构建产物。
- supplement-protocol.json、supplement/：原定位器误判多按钮后登记的统一语义提交控件补验，适用于全部六份功能产出；原分数保留。
- supplement/rejection-diagnostic*.json：针对17/18结果的错误文案诊断，证明实际HTTP400、可见有效反馈、可重试且数据不变；不覆盖原评分，也不把定点诊断当18项全重跑。
- calibration-*.json、probe-summary.json、excluded-startup.json：正式前真实校准、独立会话续接／工具探针及没有模型任务调用的失败启动记录。

复查grader的7/7或11/11是缺陷种子复现、正例与格式检查，不是AI召回分。命中按冻结rubric逐条核对；16处次不是16个独立样本。

```powershell
python -X utf8 evals/verify_feedback.py evals/results/2026-12-08-feedback-v1.2.0
```

验证器检查可追溯性与算术，不能代替语义审阅。EVAL_ROOT与测试连接已脱敏，回放要使用自己的隔离运行目录；缺失Token记录不等于免费。
