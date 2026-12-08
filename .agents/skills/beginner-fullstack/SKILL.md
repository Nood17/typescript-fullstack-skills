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

已有规格和依赖时，先确定允许修改的文件及可观察验收，再直接处理当前缺口；仅在技术事实不确定时读相应专项参考。只读复查直接进入 code-review，已定位范围的故障进入 systematic-debugging，避免把完整产品规划重复套在小任务上。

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

| 任务 | 相邻 Skill 目录 |
| --- | --- |
| 核对技术事实/调研 | ../research/SKILL.md |
| 业务术语与领域关系 | ../domain-modeling/SKILL.md |
| 模块接口与测试边界 | ../codebase-design/SKILL.md |
| React/Next 性能 | ../react-best-practices/SKILL.md |
| UI 视觉/主题/复查 | ../frontend-design/SKILL.md、../tailwind-design-system/SKILL.md、../web-design-guidelines/SKILL.md |
| Nest 基础/接口/鉴权/数据库/测试/生产 | ../nestjs/SKILL.md、../nestjs-feature/SKILL.md、../nestjs-auth/SKILL.md、../nestjs-data/SKILL.md、../nestjs-testing/SKILL.md、../nestjs-production/SKILL.md |
| PostgreSQL Schema/SQL/迁移 | ../supabase-postgres-best-practices/SKILL.md |
| Vite/Vitest/WXT | ../vite/SKILL.md、../vitest/SKILL.md、../wxt-docs/SKILL.md |
| TDD/排错/完成前验证 | ../test-driven-development/SKILL.md、../systematic-debugging/SKILL.md、../verification-before-completion/SKILL.md |
| 浏览器与复查 | ../playwright-cli/SKILL.md、../code-review/SKILL.md |

Superpowers 文内 `superpowers:` 前缀在本项目映射到同名本地 Skill；未安装全套插件。默认单 Agent，独立完成需求与工程两个复查视角；用户要求并行且工具可用时再分工。Skill 是指导，不会自动安装框架、连接数据库或发布项目。

Nest 官方副本面向 NestJS 12，Tailwind 副本面向 v4；具体实现先核对项目依赖版本。Playwright CLI Skill 已安装不等于 CLI/浏览器已安装：按项目需求补齐工具，再验证运行。WXT 模块仅在用户确实要扩展时创建。
