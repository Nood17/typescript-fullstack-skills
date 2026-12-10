# 已安装 Skills 与来源

安装日期：2026-12-06。共 **23 个**：1 个工作区编写的入口，22 个固定提交的上游 Skills。完整提交 SHA、来源路径和文件哈希在根目录 skills.lock.json；本文件只说明使用方法。

当前共 **27 个 Skills**；阶段分工见 [全流程 Skill 分工](全流程Skill分工.md)，本次发布站检索与取舍见 [选型更新](research/Skills选型更新-2026-12-08.md)。

## 流程与设计（8 个，含入口）

| Skill 名称 | 用途 | 来源 |
| --- | --- | --- |
| beginner-fullstack | 新手从零启动、分阶段开发、验收和交付的本地入口 | 本工作区编写 |
| research | 调研官方资料、记录来源与结论 | [Matt Pocock](https://github.com/mattpocock/skills)；本地单 Agent 适配 |
| domain-modeling | 统一业务术语和领域规则，维护术语表及必要 ADR | Matt Pocock |
| codebase-design | 划分模块职责、接口和可测试边界 | Matt Pocock |
| code-review | 分别检查需求符合性与代码质量 | Matt Pocock；支持本地规格和无 Git 的文件范围 |
| test-driven-development | 业务功能的失败测试→实现→重构 | [Superpowers](https://github.com/obra/superpowers) |
| systematic-debugging | 复现、定位根因、验证修复 | Superpowers |
| verification-before-completion | 完成前核对真实验证结果 | Superpowers |

这里安装了 Superpowers 的三个独立 Skills，**没有安装完整 Superpowers 插件、启动钩子或 using-superpowers 全局调度**。需求澄清和计划由 beginner-fullstack 组织，避免新手同时面对两套主流程。

本地适配保留上游来源与原文件哈希，变更记录在 skills.lock.json。research 不再强制后台 Agent；code-review 不再要求额外配置任务平台或默认多 Agent。项目内数据与授权范围仍由当前任务决定。

## 前端、样式与测试（9 个）

| Skill 名称 | 适用任务 | 来源与限制 |
| --- | --- | --- |
| vercel-react-best-practices | React/Next 请求、渲染、包体积和性能复查 | [Vercel](https://github.com/vercel-labs/agent-skills)；目录名为 vercel-react-best-practices |
| web-design-guidelines | 界面可用性、交互和无障碍检查 | Vercel；引用的规则已随目录安装 |
| frontend-design | 视觉方向、字体、配色和布局 | [Anthropic](https://github.com/anthropics/skills) |
| tailwind-design-system | 主题、设计令牌、组件变体 | [wshobson 社区](https://github.com/wshobson/agents)；主要面向 Tailwind v4 |
| vite | Vite 构建配置与插件 | [Anthony Fu](https://github.com/antfu/skills)；旧版项目注意 API 差异 |
| vitest | 单元/集成测试的工具用法 | Anthony Fu；业务测试配合 TDD 使用 |
| nextjs-docs | 按安装版本定位 Next 官方文档，处理路由/RSC/缓存/构建 | 本工具包编写，不是 Vercel 官方 Skill |
| playwright-best-practices | 仓库中的 TypeScript Playwright Test、语义定位、等待、隔离 | [Currents](https://github.com/currents-dev/playwright-best-practices-skill)；本地精简入口、参考按需读取 |
| playwright-cli | 已具备对应 CLI 时的交互操作、调试辅助；非落盘测试默认入口 | [Microsoft](https://github.com/microsoft/playwright-cli)；本次仅安装 Skill，CLI/浏览器按实际项目需要安装 |

TypeScript 的接口、DTO 和契约约束已纳入架构与入口，无需为普通 CRUD 默认加载高级类型教程。

## 后端与数据库（7 个）

| Skill 名称 | 适用任务 | 来源 |
| --- | --- | --- |
| nestjs | NestJS 基础项目与模块组织 | [NestJS 官方](https://github.com/nestjs/agent-skills) |
| nestjs-feature | Controller、接口、校验、状态码和错误 | NestJS 官方 |
| nestjs-auth | 登录、会话、身份与权限 | NestJS 官方 |
| nestjs-data | ORM 集成、迁移、事务和并发写入 | NestJS 官方 |
| nestjs-testing | 单元、服务与 HTTP 测试 | NestJS 官方 |
| nestjs-production | 环境校验、日志、健康检查与生产准备 | NestJS 官方 |
| supabase-postgres-best-practices | PostgreSQL Schema、SQL、索引、连接与隔离 | [Supabase](https://github.com/supabase/agent-skills)；适用运行在各处的 PostgreSQL |

该固定提交的 NestJS 主 Skill 声明面向 NestJS 12。不要把其新包或示例直接用到 NestJS 10/11；先检查当前 package.json 和官方对应版本文档。空项目创建时也应核对包仓库实际版本与支持范围。

## 扩展（1 个）

`wxt-docs` 来自 [WXT 官方](https://github.com/wxt-dev/wxt/tree/main/packages/wxt/skills/wxt-docs)，先读取项目锁文件/安装包版本，再查对应版本源码和文档。当前单独固定安装指南，不代表 WXT 应用本身已安装。

## Next.js 与 CodeGraph

Next.js 使用 nextjs-docs 定位实际安装版本的官方章节，React 性能使用 Vercel 规则，并分别核对运行行为。没有默认安装带严格版本前提的 next-dev-loop，也没有沿用已迁移的 next-best-practices。将来满足运行版本和工具条件后再选用 [Next.js 官方工作流 Skills](https://github.com/vercel/next.js/tree/canary/skills)。[迁移说明](https://github.com/vercel-labs/next-skills)

截图已确认 CodeGraph 指的是 [colbymchenry/codegraph](https://github.com/colbymchenry/codegraph)。它属于代码索引/MCP 工具，不是本套 Skills 的启动依赖。当前工作区尚无业务源码，未安装或初始化 CodeGraph；等出现跨模块代码理解需求时再配置，并单独核实安装范围与连接。不能把 CLI 安装成功当作 MCP 已连通。

## 选用规则

普通新功能：入口→本地规格→领域/模块设计（需要时）→相关框架 Skill→业务测试→复查→验收。

Bug：systematic-debugging→相关技术参考→修复→回归验证。纯解释、文档和简单样式修改不必走完整产品流程。

Skills 提供方法和知识；编译器、测试、数据库和浏览器提供实际运行证据。来源可靠不能替代项目实测。

本包 v1.0.0 已完成真实任务的有／无 Skill 对照，方法、结果和使用限制见 [实测报告](实测报告.md)。本轮按需读取一部分 Skills，不是 23 个专项能力逐一认证；文件哈希完整也不保证使用效果。

## v1.2.0 本地优化（历史记录）

beginner-fullstack 增加已有任务收尾与可选双角色指引；code-review 增加请求入口和数据库范围边界参考。仍为 23 个 Skills，共 201 个文件；旧上游提交未整体升级。限定修改与实测取舍见 [第二轮报告](第二轮实测报告.md)，按需使用，不把文件读取等同于规则全部执行。

## v1.3.0 发布站选型与路由优化

新增 Playwright Test 适配和本地 Next 文档路由，共 25 个 Skills、262 个安装文件。8 个第三方入口有本地适配，所有原始哈希/原文/补丁保留；本地入口与适配源集中在 docs/skill-patches/local，由维护脚本应用。TDD 按业务与风险选验证，模块设计沿用框架术语，视觉方案遵循实际 ToB/ToC，外部 APM 仅按项目选择。没有删除原有专项 Skill，不把无调用记录当无用证据。

## v1.4.0 本地整理

新增 skill-judge 与 skill-benchmark；React 目录统一为 vercel-react-best-practices。准确来源、触发与文件清单见 [Skills 索引](Skills索引.md)，安装、性能工具验证和去重取舍见 [整理记录](Skills整理记录-2026-12-10.md)。旧版章节与实测对应历史快照。
