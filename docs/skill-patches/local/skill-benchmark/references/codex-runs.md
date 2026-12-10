# 本地性能记录格式

输入为 JSON 数组，每个对象表示一次任务执行。仅处理已收集结果，不自动启动 AI。

```json
[
  {
    "eval_id": "task-a",
    "run": 1,
    "configuration": "with_skill",
    "status": "complete",
    "pass_rate": 1.0,
    "elapsed_seconds": 120,
    "duration_seconds": 120,
    "total_tokens": null,
    "evidence": ["case-a/run-1/output.json"]
  }
]
```

configuration 必填，比较时给出实际条件名。status 可为 complete、timeout、error、blocked、unknown；省略时为 unknown。eval_id/run 同时提供时，其与 configuration 组成唯一键，重复记录报错。

指标允许省略或 null。pass_rate 范围 0–1；其余指标为非负有限数，token 必须是整数。零必须来自真实观测。脚本不推断 token、不推断完成时间、不验证 evidence 所指产物真实性。超时/错误记录可保留已独立评分的 pass_rate 和实际 elapsed_seconds，但不得填写完整任务 duration_seconds。

每组结果包含 runs、状态计数，以及各指标 mean、median、sample_stddev、observed、missing。缺失指标不参与均值，保留缺失计数；每组内部 eval_id/run 的实际分布与原记录一起保存，不能只报汇总。candidate/baseline 某项没有观测时，其差值为 null。
