# v1.3.0 Skill 选型验证

日期：2026-12-08。本次是发布站选型、固定安装、本地指引优化与技术冒烟，不是第三轮模型对照实验。

## 实际检查

| 检查 | 实际结果 |
| --- | --- |
| `python -X utf8 scripts/workspace_skills.py verify` | 25/25 Skills，262 个安装文件哈希匹配 |
| `python -X utf8 -m unittest discover -s scripts/tests -v` | 21 个测试通过；覆盖安装冲突/保留规则/幂等、完整性失败、适配升级、原评测隔离与导出 |
| 本地适配源与实际安装文件逐字节比较 | 14/14 一致 |
| 本次维护入口中的 Markdown 本地资源链接 | 24 条可解析；首次发现 TDD 参考文件名误写，修正为实际 writing-good-tests.md 后通过 |
| 适配入口的上游原文件 SHA-256 | 8/8 与 lock 的原始哈希一致 |
| 重复运行 `python -X utf8 scripts/workspace_skills.py install` | 11 个上游来源均跳过已有目录，14 份本地源重新应用；安装 Skill 字节不变，verify 通过 |
| 安装进独立空项目后运行 verify、configure，再次 verify | 25/25、262 个哈希匹配；第二次项目安装 0 文件需写入，未复制 evals |
| 官方 skill-creator 附带 `quick_validate.py` | 24/25 通过；新增的 nextjs-docs、playwright-best-practices 和改写 TDD 均通过；Nest 的已有 compatibility 字段被该附带校验器拒绝，原因见下 |
| 合成浏览器/HTTP 冒烟 | 正常模式 3/3 通过；故意关闭空标题拒绝时 2/3 通过，拒绝路径准确失败；无跳过、无重试 |

格式校验器例外：本机附带工具的顶层字段白名单不含 `compatibility`，Nest 上游原入口已有该字段，当前 [Agent Skills 规范](https://agentskills.io/specification) 明确允许。保留真实版本要求，没有为取得绿色结果删除字段或篡改校验器，也不声称所有工具格式检查全通过。name、description 和唯一性由工作区验证器检查；React 的上游目录名 react-best-practices 与 name vercel-react-best-practices 的映射继续保留在 lock 与手册。

## 浏览器示例及反例

源码与执行摘要在 [evals/skill-fit-smoke](../evals/skill-fit-smoke/README.md) 和 [result-summary.json](../evals/skill-fit-smoke/result-summary.json)。使用 Node v26.14.0、缓存的 Node @playwright/test 1.65.2、已安装 Microsoft Edge。把示例复制到隔离目录，复用固定工具链运行本地 Playwright Test；没有调用 PATH 上的 Python playwright，也没有下载 latest。

| 用例 | 正常模式 | 错误变体 |
| --- | --- | --- |
| 两个按钮按语义选择“保存”，真实 HTTP 成功 | 通过 | 通过 |
| 空标题返回 400、显示反馈、内存写入计数不变 | 通过 | **失败，实际 200** |
| 两个浏览器 context 不共享 localStorage | 通过 | 通过 |

错误变体通过 `SMOKE_BROKEN=1` 关闭合成服务的拒绝逻辑，预期测试进程退出 1；正常模式退出 0。摘要保留用例状态、版本、源文件哈希；trace 和原始运行目录不放入公开包，避免误当产品证据。

这里是独立 HTML + Node HTTP 示例，没有真实 React、Nest、数据库或登录。写入计数不是 PostgreSQL 事务证明，context 隔离不是授权证明；作用只是验证新增测试入口推荐的部分技术可以执行，并证明拒绝路径断言有区分力。

## 不能据此得出的结论

- 没有测量本次 Skills 相对无 Skill 或 v1.2.0 的 AI 耗时、完成率和漏检率；新增 Next 路由尚未在真实 Next 应用上做运行验证。
- 没有逐条执行 Playwright 参考库、全部 Nest 版本、Tailwind v3/v4 或 WXT 各浏览器场景。
- 没有创建 TaskDesk 应用、启动业务数据库、部署云服务、连接 APM/MCP 或完成真实产品上线。
- 本次新安装文件在磁盘可读，不等于已验证当前旧对话的自动发现；新开对话使用，路径调用可以作为兜底。

既有 [首轮报告](实测报告.md)、[第二轮报告](第二轮实测报告.md) 和评测证据未改写。要证明方法效果，需以新版本和新任务另做双角色对照，保持双方模型与任务可比，有 Skill 组不设 AI 执行总时限，区分反馈接受、真实测试通过和最终完成。
