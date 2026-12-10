---
name: beginner-fullstack
description: 帮助新手按阶段完成 TypeScript ToB/ToC 项目的需求、设计、实现、测试和交付；用于从零启动或继续产品里程碑。
---

# 新手全栈项目落地

围绕用户当前阶段交付可验收结果。默认示例是 TaskDesk：个人任务清单逐步扩展为团队看板；用户指定产品时沿用其需求。

## 判断当前任务

读取工作区 AGENTS.md、实际目录和已有进度。新项目/阶段选择读 [项目路线](../../../docs/项目路线.md)，架构/模型/技术选择读 [技术与架构](../../../docs/技术与架构.md)，部署读 [上线与交付](../../../docs/上线与交付.md)。普通问题、简单样式或文档修改直接按范围处理，不强制全流程。

用简体中文。首次出现术语用一句话解释；推荐一个默认方案并说明理由。只追问会改变业务结果、数据模型、权限、预算或部署目标的信息，常规本地实现选择继续完成。用户只要求调研、设计或复查时，交付该结果，不转为业务开发。

## 已有项目的小任务

已有规格和依赖时，先确定允许修改的文件及可观察验收，再直接处理当前缺口；按实际改动选择下表的专项 Skill；涉及 PostgreSQL、鉴权、框架版本约束时，即使自认为熟悉也先核对相应指导。只读复查直接进入 code-review，已定位范围的故障进入 systematic-debugging，避免把完整产品规划重复套在小任务上。

检查已经通过且后续改动未影响它时，复用该证据；关键业务变更后重跑受影响检查。浏览器、依赖路径或沙箱启动失败，先区分环境和产品错误；同一障碍经一次针对性诊断确认后，记录未验证项，完成其余可执行检查并交付。只有环境或输入发生变化时重试该路径。

结束条件是范围内实现或复查完成、关键验收逐项有证据或明确阻塞、改动和生成文件已核对、交付说明已给出。工具仍在运行或必需验证阻塞时，明确状态和下一步；不以反复增加相同检查替代收尾。用户未给时间上限时不自行计时终止，仍按此结束条件交付。

用户明确要求需求方与执行方两个对话时，读取 [双角色交付](references/two-role-delivery.md)。

## 从零到阶段交付

1. **核对起点。** 检查实际 Node、包管理器、项目脚本和数据库连接条件。空目录先给初始化计划；工具存在不代表服务可用。依赖选择核对当前官方支持版本，固定到锁文件。完成条件是明确哪些步骤可执行、哪些被环境阻塞。
2. **明确规格。** 识别目标用户、核心业务闭环、成功与失败行为、角色和数据归属。重要功能使用 [规格模板](../../../docs/templates/功能规格.md)，写入 docs/specs；小改动在回复中列清验收即可。已确认需求不重复访谈。只请求规划时到此或计划结束；已授权实现时继续。
3. **设计最小方案。** 用一个页面→接口→数据库切片证明闭环。按业务复杂度引入领域层，说明 DTO、领域对象、数据库模型的边界；共享 API 契约不等于共享 ORM 对象。Next.js 自带构建链，Vite 用于独立应用/WXT。完成条件是接口、校验、Schema/迁移、页面状态、测试位置能支持验收项。
4. **实现并验证。** 按切片逐个实现业务行为。业务和缺陷用失败测试→实现→重构；样式、文档、配置、原型按风险验证。每个切片完成后运行相关检查。依据实际脚本执行，不能在空工具包里编造应用测试命令。环境缺失时可继续完成规格、代码与可审阅配置，但明确未验证项。
5. **复查与修复。** 分别检查需求符合性和工程正确性。检查加载/空/错状态、输入校验、资源归属、跨用户/团队访问、事务/并发和迁移。只读复查不擅自修改；已授权开发则修复可复现问题并复验。完成条件是验收项都有实现/验证状态和依据。
6. **交付与接续。** 给出启动方法、手工验收步骤、实际检查结果与限制。重要阶段更新 docs/progress.md；部署材料使用 [交付模板](../../../docs/templates/交付记录.md)。标清代码完成、运行验证、人工验收和上线状态。授权范围内的本地工作持续推进；实际外部发布遵循当前授权。

## 按需使用项目内专项 Skills

只读取相关文件。当前项目副本在 `.agents/skills/`；若同名全局 Skill 不一致，使用本项目路径。

| 当前任务 | 主读入口；其他仅在确实涉及时读取 |
| --- | --- |
| 技术选型、API 事实 | ../research/SKILL.md |
| 业务术语、领域规则、ADR | ../domain-modeling/SKILL.md |
| 复杂模块边界与可测试接口 | ../codebase-design/SKILL.md |
| Next 路由、RSC、缓存、构建 | ../nextjs-docs/SKILL.md |
| React 渲染、请求、性能 | ../vercel-react-best-practices/SKILL.md；区分 Next 与 SPA/WXT |
| 新视觉方向 / Tailwind 主题组件 / UI 验收 | 分别选 ../frontend-design/SKILL.md、../tailwind-design-system/SKILL.md、../web-design-guidelines/SKILL.md |
| Nest 初始化、模块与依赖注入 | ../nestjs/SKILL.md |
| Nest HTTP、DTO 与错误响应 | ../nestjs-feature/SKILL.md |
| Nest 身份、会话、角色与资源权限 | ../nestjs-auth/SKILL.md |
| Nest ORM、事务和迁移集成 | ../nestjs-data/SKILL.md 适用于其支持的 ORM；Prisma/原生 pg 项目沿用现有仓储和对应版本文档，不迁移 ORM 来匹配 Skill |
| PostgreSQL 表、SQL、迁移、隔离和性能 | ../supabase-postgres-best-practices/SKILL.md；与 ORM 集成分工 |
| Nest 测试 / 上线配置 | 分别选 ../nestjs-testing/SKILL.md、../nestjs-production/SKILL.md |
| 独立前端 Vite 构建 / Vitest 测试 / WXT 扩展 | 分别选 ../vite/SKILL.md、../vitest/SKILL.md、../wxt-docs/SKILL.md |
| 业务 TDD / 排错 / 完成前验证 | 分别选 ../test-driven-development/SKILL.md、../systematic-debugging/SKILL.md、../verification-before-completion/SKILL.md |
| 保存到仓库的 TypeScript 浏览器测试 | ../playwright-best-practices/SKILL.md |
| 交互式浏览器操作，已具备对应 CLI | ../playwright-cli/SKILL.md；不作为持久化测试默认入口 |
| Skill 内容诊断 / 真实任务性能对照 | 分别选 ../skill-judge/SKILL.md、../skill-benchmark/SKILL.md |
| 需求与工程复查 | ../code-review/SKILL.md |

快速查找见 [Skills 索引](../../../docs/Skills索引.md)。阶段、主责、产物和团队交接见 [全流程 Skill 分工](../../../docs/全流程Skill分工.md)。TypeScript 契约的运行时校验、OpenAPI 客户端和类型检查按该文档核对。不要一次加载整张表。

Superpowers 文内 `superpowers:` 前缀在本项目映射到同名本地 Skill；未安装全套插件。默认单 Agent，独立完成需求与工程两个复查视角；用户要求并行且工具可用时再分工。Skill 是指导，不会自动安装框架、连接数据库或发布项目。

Nest 官方副本面向 NestJS 12，Tailwind 副本面向 v4；具体实现先核对项目依赖版本。Playwright CLI Skill 已安装不等于 CLI/浏览器已安装：按项目需求补齐工具，再验证运行。WXT 模块仅在用户确实要扩展时创建。
