# Skills 有／无对照评测

首轮保留原样；针对首轮问题的三条件双对话评测见 [第二轮说明](反馈对照说明.md)。第二轮包含旧／优化 Skills 两个不限时条件，用于区分优化效果与增加时间、反馈的作用。

这里是实际模型任务评测，不是安装器单元测试。当前包含三个任务：团队任务指派、PostgreSQL 持久化故障修复、只读代码复查。

## 实验设计

- 默认 3 个任务 × 有/无 Skill 两组 × 每组 3 次，共 18 次独立 CLI 执行。
- 模型与推理配置读取启动时的用户 CLI 配置，并写入协议；两组完全一致。
- 每轮独立项目目录、Git 根目录、进程与数据库；不恢复聊天历史。
- 使用一个隔离的 Codex 配置/认证目录；禁用 bundled system skills，不加载个人或项目原有配置。共享认证存储只用于避免刷新令牌的并发复制，不共享任务上下文。
- 无 Skill 组没有 `.agents/skills`；有 Skill 组使用 `--skills-ref` 指定的冻结 Git 快照（默认 v1.0.0），并显式调用 beginner-fullstack。
- 通用 AGENTS、TASK、代码、依赖、业务条件与执行时限相同。处理变量包括候选 Skills 与它们随包引用的文档；这是工具包级对照，不是每个专项 Skill 的独立因果归因。
- 固定随机顺序交错两组，默认并发度 2，每轮默认时限 360 秒。超时、基础设施失败、越界修改分别记录，不用 AI 自评代替验收。

## 任务与验收

`fixture/` 是可运行的参考实现。runner 为每个任务生成相应起点：

| 任务 | 给被测 AI 的起点 | 独立检查 |
| --- | --- | --- |
| assignment | API 方法未实现，React 表单未接入 | 类型构建、权限/资源归属/输入验证、数据不被拒绝请求改变、重启、浏览器提交/等待/失败/重试 |
| persistence | 创建事务成功路径错误执行 ROLLBACK | HTTP、真实 SQL 提交、独立查询、重启、中文与引号、失败回滚、浏览器刷新 |
| review | admin 角色、任务团队归属、负责人同团队检查缺失 | 先实际复现三处已知缺陷，再核对报告中的代码位置、触发描述、影响及只读范围 |

`grader.mjs` 不放入候选项目。在模型完成后重置它自己的测试数据库、重新构建，再独立启动 API 和真实无头 Edge 浏览器验收。它不会使用模型新写的测试作为唯一评分依据。

复查任务中的 seed_* 检查仅证明题目中的缺陷确实存在，**不代表 AI 已发现缺陷**。报告格式通过也不等于复查正确；已知缺陷召回和其他发现的有效性需要另外核对，并保留原报告证据。非预埋发现不能一概当成误报。

测试身份由固定的 x-user-id 模拟网关提供；本轮不验证生产登录、安全会话或密码。数据库是真实本机 PostgreSQL 进程，不是 SQLite 或内存 Mock。Web 夹具使用 React + Vite，不覆盖 Next.js SSR、WXT 或所有框架版本。

## 环境准备与执行

要求：Python 3.11+、Git、Node、可正常执行本地工具的 Codex CLI，以及用于真实浏览器检查的 Edge。不要在生产数据库上运行。

请使用包含 v1.0.0 标签的完整 Git 克隆；ZIP 本身没有被测历史提交。v1.1.0 的文档已经公开本题答案，当前 runner 会拒绝加载带实测报告的快照，避免把答案喂给模型。要评测后续 Skills，应先设计排除报告和答案衍生指南的新协议。首轮实际运行的原始 runner 保存在结果目录的 harness/，其哈希与 protocol.json 一致；发布后的 runner 新增了这一防泄漏检查，没有重写首轮成绩。

运行目录必须位于发布仓库之外；该目录会包含本地认证状态、数据库、依赖和原始日志，不得提交或打包。runner 从现有 CLI 的文件认证复制到隔离目录，不打印令牌；完成时删除该认证副本。

1. 使用新的、仓库之外的独立目录，复制随包提供的真实依赖锁并安装。例如 Windows PowerShell：

```powershell
$evalRoot = 'D:\Isolated-Skill-Eval'
New-Item -ItemType Directory -Path "$evalRoot\toolchain" -Force
Copy-Item evals/toolchain/package.json, evals/toolchain/package-lock.json "$evalRoot\toolchain\"
Push-Location "$evalRoot\toolchain"
npm.cmd ci
Pop-Location
```

依赖含 `embedded-postgres@17.12.0-beta.19` 包装器，本轮实际数据库二进制为 PostgreSQL 17.12。需要正常 CLI 登录与本机 Edge；本轮 Windows 环境已执行，其他平台未验证。安装过程需要访问包仓库，正式模型任务禁止访问外网。

2. 先执行环境探针，确认无 Skill 组实际发现 NONE；有 Skill 组能读取 Skills、执行命令和写文件。CLI 退出码 0 不足以证明工具可用。
3. 执行参考实现校准：

```powershell
python -X utf8 evals/run_ab.py --runtime 'D:\Isolated-Skill-Eval' --preflight-only
```

4. 校准通过后执行冻结版本对照：

```powershell
python -X utf8 evals/run_ab.py --runtime 'D:\Isolated-Skill-Eval' --skills-ref v1.0.0 --repeats 3 --workers 2 --timeout 360 --windows-sandbox mxc
```

在 Windows 上使用目录联接共享依赖，保留工作区沙箱。运行器移除嵌套 CLI 不适用的桌面桥接环境变量，保留权限与网络限制变量，并在隔离配置中使用 MXC 沙箱；本轮最终使用本机现有 CLI，未执行下载失败的独立二进制。确有另一可用 CLI 时，可通过 `--cli` 指定。若沙箱/运行时探针失败，先修复执行环境，失败探针不计入 Skill 效果数据。运行器不会关闭全局安全设置，也不会改变个人级 Codex 配置。

默认读取当前 CLI 文件认证 `auth.json` 与明确配置的模型；不支持所有企业托管或凭据管理器配置。运行需要可访问模型服务和本机测试端口，仍受宿主权限与工具限制。每次正式复跑使用新运行目录，不能混入旧 run。

## 结果读取

运行目录的 protocol.json 记录模型、快照和夹具哈希；各 run 包含原始 JSONL、stderr、代码产出、命令审计、验收结果与耗时；results.json 汇总已完成轮次。

公开报告应使用脱敏后的审计和产出，包含每轮状态、实际命令、真实检查结果、Token 用量（区分缓存输入）和限制。发现问题后修改 Skills 的验证，须与冻结版对照结果分开记录，不能把后续修复倒填进原始成绩。

完成 18 次后运行 `python -X utf8 evals/export_results.py --runtime 'D:\Isolated-Skill-Eval' --out evals/results/my-new-run` 导出；将 my-new-run 换成新的结果目录，导出器拒绝覆盖非空目录，避免改写首轮证据。它校验冻结协议哈希，过滤认证和数据库连接信息，并省略 Vite 生成缓存的代码差异。复查召回仍需按 rubric 逐条裁定，不能只读 summary.json。裁定后可用 `python -X utf8 evals/verify_results.py evals/results/my-new-run` 核算。

本轮结论见 [实测报告](../docs/实测报告.md)。评测方法参考 [OpenAI：Evaluating skills](https://developers.openai.com/blog/eval-skills)。
