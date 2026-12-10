# Skill 来源、MCP、Playwright 与评判方法说明

整理日期：2026-12-09。对应工具包版本：v1.3.0。

本说明依据本工作区实际安装清单和既有执行记录整理，不代表重新执行了全部检查，也不代表重新检索或升级了所有上游项目。

## 1. 来源概况

当前共 **25 个 Skills**：

- **23 个第三方 Skills**，来自 **11 个 GitHub 仓库**。
- **2 个本地原创 Skills**：beginner-fullstack、nextjs-docs。
- [skills.sh](https://www.skills.sh/) 和 [SkillsMP](https://skillsmp.com/) 用于发现与筛选候选；原作者、实际源码和安装版本以 GitHub 原仓库及本项目锁定清单为准。

准确的来源路径、固定提交、原文件哈希和安装文件哈希见 [skills.lock.json](../skills.lock.json)。许可证与本地修改声明见 [THIRD_PARTY_NOTICES.md](../THIRD_PARTY_NOTICES.md)。

表中的“上游快照”表示使用固定提交的内容，不表示自动跟随最新版；“适配”表示保留上游原文与差异补丁，同时调整了项目内工作指引。

## 2. 每个 Skill 的来源

| Skill | 作者与源码网站 | 本地版本 / 用途 |
| --- | --- | --- |
| beginner-fullstack | [本项目](https://github.com/Nood17/typescript-fullstack-skills) | 原创；新手全流程入口 |
| nextjs-docs | [本项目](https://github.com/Nood17/typescript-fullstack-skills)，依据 [Next.js 官方文档](https://nextjs.org/docs/app/guides/ai-agents) 编写 | 原创；按项目安装版本查文档，不是 Vercel 官方 Skill |
| research | [Matt Pocock / GitHub](https://github.com/mattpocock/skills) | 适配；调研、来源与技术选型 |
| domain-modeling | [Matt Pocock / GitHub](https://github.com/mattpocock/skills) | 上游快照；业务术语、领域规则与决策记录 |
| codebase-design | [Matt Pocock / GitHub](https://github.com/mattpocock/skills) | 适配；模块职责、接口与可测试性 |
| code-review | [Matt Pocock / GitHub](https://github.com/mattpocock/skills) | 适配；需求符合性和工程正确性复查 |
| test-driven-development | [Superpowers / GitHub](https://github.com/obra/superpowers) | 适配；业务行为测试先行 |
| systematic-debugging | [Superpowers / GitHub](https://github.com/obra/superpowers) | 上游快照；复现、根因与修复验证 |
| verification-before-completion | [Superpowers / GitHub](https://github.com/obra/superpowers) | 上游快照；完成前核对真实证据 |
| vercel-react-best-practices | [Vercel / GitHub](https://github.com/vercel-labs/agent-skills) | 上游快照；React/Next 性能；目录名为 react-best-practices |
| web-design-guidelines | [Vercel / GitHub](https://github.com/vercel-labs/agent-skills) | 上游规则及已记录的本地引用；UI 与无障碍复查 |
| frontend-design | [Anthropic / GitHub](https://github.com/anthropics/skills) | 适配；视觉方向、排版与布局 |
| tailwind-design-system | [wshobson 社区 / GitHub](https://github.com/wshobson/agents) | 上游快照；设计令牌、主题与组件状态 |
| vite | [Anthony Fu / GitHub](https://github.com/antfu/skills) | 上游快照；独立前端的构建与插件配置 |
| vitest | [Anthony Fu / GitHub](https://github.com/antfu/skills) | 上游快照；测试运行器、mock 与配置 |
| nestjs | [NestJS 官方 / GitHub](https://github.com/nestjs/agent-skills) | 适配；初始化、模块和依赖注入 |
| nestjs-feature | [NestJS 官方 / GitHub](https://github.com/nestjs/agent-skills) | 上游快照；HTTP 接口、输入校验与错误响应 |
| nestjs-auth | [NestJS 官方 / GitHub](https://github.com/nestjs/agent-skills) | 上游快照；身份、会话与权限 |
| nestjs-data | [NestJS 官方 / GitHub](https://github.com/nestjs/agent-skills) | 上游快照；ORM、仓储、事务和迁移接入 |
| nestjs-testing | [NestJS 官方 / GitHub](https://github.com/nestjs/agent-skills) | 上游快照；服务、HTTP 与集成测试 |
| nestjs-production | [NestJS 官方 / GitHub](https://github.com/nestjs/agent-skills) | 适配；配置、日志、探针与生产准备 |
| supabase-postgres-best-practices | [Supabase / GitHub](https://github.com/supabase/agent-skills) | 上游快照；PostgreSQL Schema、SQL、隔离与性能 |
| wxt-docs | [WXT 官方 / GitHub](https://github.com/wxt-dev/wxt/tree/main/packages/wxt/skills/wxt-docs) | 上游快照；按版本查询浏览器扩展框架文档 |
| playwright-cli | [Microsoft / GitHub](https://github.com/microsoft/playwright-cli) | 上游快照；交互式浏览器操作 |
| playwright-best-practices | [Currents / GitHub](https://github.com/currents-dev/playwright-best-practices-skill) | 适配；保存在仓库中的 TypeScript E2E 测试 |

上游来源可靠不代表示例一定适用于当前版本。NestJS、Tailwind、Next.js、WXT 等实现任务仍需检查实际依赖版本、项目规范与官方文档。

## 3. 本地适配范围

以下 **8 个第三方入口**有本地适配记录：

| Skill | 主要适配 |
| --- | --- |
| research | 支持本地资料与单 Agent 调研，不强制外部任务系统或并行调度 |
| code-review | 支持本地规格、文件范围，分别检查需求与工程质量；补充请求与数据边界参考 |
| codebase-design | 保留深模块原则，允许沿用 Nest/React/DDD 的常用术语 |
| frontend-design | 遵循实际 ToB/ToC 任务和已有设计系统，移除固定客户背景与默认宣传首屏假设 |
| test-driven-development | 业务行为优先，保留已有实现，按风险决定回归范围，准确记录事后补测 |
| nestjs | 云监控连接按项目选择，不把绑定外部服务作为普通开发要求 |
| nestjs-production | Observe/APM/MCP 接入可选，日志、探针和停机行为仍按部署要求验证 |
| playwright-best-practices | 缩短入口、参考按需读取，检查实际工具条件，沿用项目 ORM 与测试配置 |

本地维护源见 [docs/skill-patches/local](skill-patches/local/)，上游原文见 [docs/skill-patches/upstream](skill-patches/upstream/)，差异补丁保留在 [docs/skill-patches](skill-patches/)。

## 4. MCP 与 Playwright 的区别

- **Skill**：给 AI 的工作指导，说明什么时候做什么、读取哪些参考、如何验证。
- **MCP**：连接 AI 与外部工具或数据的协议；对应服务需要另外配置和验证连接。
- **Playwright Test**：实际运行浏览器测试的程序。
- **Playwright CLI**：从命令行操作浏览器的工具。

安装 Skill 文件不代表 CLI、浏览器、MCP 服务或应用本身已安装、启动或连接。

### MCP 相关项

| 相关项 | 来源 / 关联 Skill | 本工具包状态 |
| --- | --- | --- |
| Playwright MCP | [Microsoft Playwright MCP](https://github.com/microsoft/playwright-mcp) | 它是 MCP 服务，不是 playwright-cli 或 playwright-best-practices；本工具包没有额外安装或连接它 |
| CodeGraph 代码索引 MCP | [colbymchenry/codegraph](https://github.com/colbymchenry/codegraph) | 手册已说明用途；本工具包未安装、初始化或接入 |
| NestJS Observe MCP | nestjs-production 中的可选监控指引；[官方文档](https://www.observe.nestjs.com/documentation/mcp) | Skill 已安装，监控/MCP 接入未连接 |
| Next.js 运行时 MCP | [官方 next-dev-loop](https://github.com/vercel/next.js/tree/canary/skills/next-dev-loop) | 本工具包未安装该 Skill；nextjs-docs 说明适用条件与文档路径，不自动接入 |

以上是本工具包的安装与接入状态，不是对 Codex 整个环境中其他 MCP 工具的盘点。

### Playwright 相关 Skills

| 对比项 | playwright-cli | playwright-best-practices |
| --- | --- | --- |
| 来源 | Microsoft | Currents |
| 本项目是否安装 Skill | 是 | 是 |
| 主要职责 | 临时操作浏览器、检查页面、定位、截图和调试 | 编写、维护和执行 TypeScript Playwright Test |
| 典型产物 | 操作记录、页面观察或截图；也可辅助录制/生成代码 | 仓库中的 spec/config、测试数据夹具与测试结果 |
| 工具前提 | 对应 CLI 与兼容浏览器可运行 | 项目本地 @playwright/test、兼容浏览器及所需应用服务 |
| 本项目默认使用条件 | 确有交互操作需求，且 CLI 可用 | 需要可重复执行的端到端回归测试 |
| 是否等同于 Playwright MCP | 否 | 否 |

web-design-guidelines 负责 UI/无障碍检查原则，可配合浏览器验证，但它本身不是 Playwright 工具。nestjs-testing 负责后端测试，也可配合真实链路验证，不代替浏览器测试。

## 5. 评判与优化 Skills 时用到的 Skills

部分辅助 Skills 属于当前 Codex 环境，未打包进项目的 25 个 Skills。

| 使用过的 Skill | 来源 | 实际作用 | 是否随项目分发 |
| --- | --- | --- | --- |
| research | [Matt Pocock](https://github.com/mattpocock/skills) | 查找候选、核对官方来源、比较技术与项目适配性 | 是 |
| skill-creator | [OpenAI 系统 Skills](https://github.com/openai/skills/tree/main/skills/.system) | 检查职责、触发条件、结构；使用附带的格式校验器 | 否，环境自带 |
| writing-for-agents | [Matt Pocock](https://github.com/mattpocock/skills) | 优化指令、文档层级和按需读取，减少冗余与冲突 | 否，当前环境另有安装 |
| skill-installer | [OpenAI 系统 Skills](https://github.com/openai/skills/tree/main/skills/.system) | 按固定提交安装候选；负责安装，不负责效果评分 | 否，环境自带 |
| code-review | Matt Pocock，本地适配 | 承担实测中的代码复查任务，检查需求符合性与工程缺陷 | 是 |
| verification-before-completion | [Superpowers](https://github.com/obra/superpowers) | 要求完成声明有实际运行证据支撑 | 是 |

**没有专门安装或调用 skill-judge 一类自动评分 Skill。** code-review 在实测中是接受测试的复查能力，不是能够证明所有 Skill 有效的独立裁判。

### 最终评判依据

1. **来源与可追溯性**：核对原作者、源码、固定提交、许可、原文与差异。
2. **技术适配性**：检查框架版本、ORM、测试运行器、工具前提是否符合实际项目。
3. **指令质量**：检查触发范围、重复内容、相互冲突、强制升级或无关外部接入要求。
4. **真实任务效果**：使用固定任务与条件进行有/无 Skill 对照；独立验收清单核对结果。
5. **运行证据**：测试、HTTP、数据库与浏览器分别提供对应证据，不把单层通过写成全栈通过。
6. **安装与维护**：检查文件完整性、引用、重复安装、已有文件保护和本地适配可重复应用。

执行与评分程序位于 [evals](../evals/)，它们是测试脚本，不是 Skill。文件哈希校验也只证明文件完整性，不证明 AI 使用效果。

## 6. 验证记录与结论边界

| 记录 | 能说明什么 | 不能据此认定什么 |
| --- | --- | --- |
| [首轮实测报告](实测报告.md) | 早期固定任务下的有/无 Skill 结果 | 不能代表全部 Skills、全部技术阶段的效果 |
| [第二轮实测报告](第二轮实测报告.md) | 旧/优化 Skill 快照的双角色任务结果、命中与耗时取舍 | 不能作为 v1.3.0 新增 Skill 的效果证明 |
| [v1.3.0 选型验证](Skill选型验证.md) | 25/25 完整性、21 个维护测试、浏览器合成冒烟及反例检查的既有结果 | 不能证明 AI 开发更快或漏检率更低，也不是实际产品上线验收 |

v1.3.0 的附带格式校验器结果为 **24/25 通过**：它不识别 Nest 上游原有的 compatibility 字段，而当时核对的 [Agent Skills 规范](https://agentskills.io/specification) 允许该字段。完整异常与处理说明保留在验证记录中，没有写成所有检查全通过。

本次整理文档没有重新运行模型对照或产品测试。v1.3.0 尚未完成新的完整 AI 对照实验；新增 Skill 的速度、完成率与漏检率效果仍待新任务验证。

## 7. 使用入口与相关资料

- [完整使用手册](使用手册.md)
- [全流程 Skill 分工与调用示例](全流程Skill分工.md)
- [发布站候选、来源与取舍记录](research/Skills选型更新-2026-12-08.md)
- [Skills 汇总](Skills汇总.md)
- [v1.3.0 GitHub 发布页](https://github.com/Nood17/typescript-fullstack-skills/releases/tag/v1.3.0)

新手日常使用先调用 beginner-fullstack，专项按当前阶段读取；需要可重复浏览器回归时使用 playwright-best-practices，需要临时操作浏览器且 CLI 可用时使用 playwright-cli。
