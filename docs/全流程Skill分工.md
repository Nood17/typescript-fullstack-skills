# 全流程 Skill 分工与调用方法

适用：新手/实习生团队，TypeScript 全栈 ToC/ToB，React + Tailwind + Next.js，独立前端 Vite，可选 WXT 浏览器扩展，NestJS + PostgreSQL，按业务复杂度使用 DDD + MVC。用户原写 WTX，已确认指 WXT。本文的开发阶段地图形成于 v1.3.0；当前新增评判能力与准确清单见 [Skills 索引](Skills索引.md)。

Skill 是给 AI 的工作指导；框架、数据库、测试运行器和浏览器仍需实际安装、启动。只记住 `$beginner-fullstack` 作为阶段入口，专项按当前工作读取；不把下面所有 Skill 一次塞入每个对话。

## 按阶段选择

“主责”负责该阶段产物；“按需配合”仅在任务确实触及该能力时读取。表内名称是 Skill 的 name；React Skill 目录名为 vercel-react-best-practices。

| 阶段 / 任务 | 主责 Skill | 按需配合 | 应交付的结果与验收 |
| --- | --- | --- | --- |
| 0. 项目、环境、里程碑 | beginner-fullstack | research | 实际目录、版本/命令、运行条件、下一步；工具包不冒充已建应用 |
| 1. 用户/竞品/技术调研 | research | beginner-fullstack | 问题、来源、事实/推断、推荐、限制；业务信息来自用户或已有资料 |
| 2. ToC 闭环、ToB 角色与范围 | beginner-fullstack | domain-modeling | 规格、范围、权限矩阵、成功/失败验收；不重复访谈已确认需求 |
| 3. 领域术语与不变量 | domain-modeling | codebase-design | 术语表、领域规则、必要 ADR（架构决策记录）；简单 CRUD 不强制聚合/CQRS |
| 4. DDD + MVC 模块设计 | codebase-design | domain-modeling、nestjs-feature | 模块职责、调用关系、测试接口；沿用框架术语，不为词汇重命名 |
| 5. HTTP / TypeScript 契约 | nestjs-feature | beginner-fullstack、nextjs-docs | DTO/运行时校验、状态码/错误、OpenAPI；前后端不共享 ORM 实体 |
| 6. PostgreSQL 数据设计 | supabase-postgres-best-practices | nestjs-data | 列类型、外键、唯一/检查约束、索引、迁移与隔离方案 |
| 7. 初始化 Nest 与业务模块 | nestjs | nestjs-feature | 按安装版本可启动 API、依赖注入；已有应用只补当前模块 |
| 8. Next 路由、布局、骨架 | nextjs-docs | vercel-react-best-practices | 版本匹配的路由/Server-Client 边界、启动/构建证据 |
| 9. 独立 React SPA 构建 | vite | vercel-react-best-practices | 独立前端 Vite 配置；Next 项目不重复配置 Vite |
| 10. 页面视觉与交互草图 | frontend-design | beginner-fullstack | 围绕产品的布局；ToB 表格/表单、ToC 核心操作优先，非默认宣传首屏 |
| 11. Tailwind 主题与组件 | tailwind-design-system | frontend-design | 令牌、组件状态、响应式；核对 v3/v4，复用已有组件库 |
| 12. React 组件与渲染 | vercel-react-best-practices | nextjs-docs（仅 Next） | 加载/空/错状态、交互、请求/渲染；SPA/WXT 不套 Next 专用规则 |
| 13. Nest Controller / API | nestjs-feature | test-driven-development | 薄 Controller、输入与错误契约、应用用例；真实 HTTP 校验 |
| 14. 业务规则与状态变更 | domain-modeling | nestjs-feature、test-driven-development | 不变量、用例、事务边界；简单规则可保持现有 Service |
| 15. 身份、权限与租户隔离 | nestjs-auth | nestjs-testing、PostgreSQL Skill | 服务端身份、资源归属、跨用户/团队拒绝路径；隐藏按钮不替代鉴权 |
| 16. ORM、仓储、迁移接入 | nestjs-data | supabase-postgres-best-practices | 沿用 ORM；空项目默认 TypeORM，已有 pg 沿用仓储；验证并发/失败 |
| 17. 联调与类型检查 | beginner-fullstack | nestjs-feature、nextjs-docs、vitest | 客户端、错误映射、真实请求；实际 typecheck/build 与 OpenAPI 漂移检查 |
| 18. WXT 扩展（可选） | wxt-docs | vite、React Skill、tailwind-design-system | 版本匹配的 entrypoints、消息/storage、权限、构建；无需求不建扩展 |
| 19. 业务测试先行 | test-driven-development | 当前框架 Skill | 错误行为上失败的测试→实现→回归；文档/样式按风险验证 |
| 20. 单元/React 组件测试 | vitest | test-driven-development | Vitest 用法；React Testing Library 按版本文档；已有运行器不强换 |
| 21. Nest / HTTP / DB 集成测试 | nestjs-testing | nestjs-data、PostgreSQL Skill | DI/鉴权/HTTP/真实隔离库证据；不只测绕过 Controller 的方法 |
| 22. TypeScript E2E 回归 | playwright-best-practices | nestjs-testing、wxt-docs（扩展） | spec/config、语义定位、等待、多用户隔离、trace；区分 mock 与真实链路 |
| 23. 临时交互式浏览器检查 | playwright-cli | web-design-guidelines | 仅已具备对应 CLI 时使用；操作浏览器不等于保存回归测试 |
| 24. 故障复现与修复 | systematic-debugging | 相关框架/测试 Skill | 复现、根因、修复、回归；先排环境故障，避免重复撞同一阻塞 |
| 25. 需求 + 工程复查 | code-review | 相关框架/DB Skill | 验收证据表、具体缺陷/影响/位置；无 body 与 {} 分别核对 |
| 26. UI / 无障碍验收 | web-design-guidelines | playwright-best-practices | 键盘、焦点、对比、错误、响应式与状态；好看不代表可用 |
| 27. 配置、日志与生产准备 | nestjs-production | nextjs-docs、PostgreSQL Skill | 配置校验、日志脱敏、健康/就绪、停机、迁移与恢复；APM 按项目选择 |
| 28. 完成验证、发布与交接 | verification-before-completion | beginner-fullstack、code-review | 实际结果、启动/验收、配置示例、回滚、限制；见上线与交付文档 |

表内“React Skill”指 vercel-react-best-practices，“PostgreSQL Skill”指 supabase-postgres-best-practices。部署、备份恢复、产品调研和需求沟通由入口协调文档与实际工具，当前没有一个通用 Skill 能自动连接任意云平台或证明恢复成功。

## 技术和架构如何配合

- **React** 是界面层；**Tailwind** 是样式工具。Next.js 提供 Web 路由/渲染/构建；Vite 用于独立 SPA 或 WXT 构建，按应用分工。
- **MVC** 是职责分离：Controller 接收 HTTP，View 由 React/Next 承担，Model 包含业务状态与规则；不要求 Nest 再渲染一套模板页面。
- **DDD** 按业务概念组织模型。本项目从模块化单体开始：`presentation → application → domain`，`infrastructure` 实现仓储接口。Controller 不写领域规则，领域不依赖 React/Nest HTTP/ORM。复杂度不够时保持简单 Nest 模块。
- **TypeScript** 各层共用。JSON 是运行时数据，静态类型不能代替 DTO/schema 校验；公开 DTO/生成客户端负责契约，ORM 实体留在后端。复查可空、日期/时区、decimal/bigint 传输格式、错误类型和权限，不滥用 `as` 掩盖不匹配。
- PostgreSQL Skill 负责 SQL/约束/隔离，nestjs-data 负责框架/ORM 接入。Skill 名含 Supabase 不代表必须使用 Supabase 云服务。

## 直接复制的调用

从零开始：

```text
使用 $beginner-fullstack。产品：【使用者和问题】。
按 docs/全流程Skill分工.md 判断阶段，先检查现有文件。
明确页面→Nest API→PostgreSQL 最小闭环和验收，按需调用专项 Skill。
沿用已有技术选择，缺少的关键业务信息先澄清；已授权范围持续实施，给出真实验证。
```

前端开发：

```text
使用 $beginner-fullstack，按 docs/specs/当前功能.md 实现页面。
先判断 Next 还是 Vite/WXT；Next 读 nextjs-docs，React 读 vercel-react-best-practices。
仅改主题组件时补 tailwind-design-system，复用现有设计系统，验证加载/空/错和成功状态。
```

接口开发：

```text
读取 .agents/skills/nestjs-feature/SKILL.md。
任务：【接口与修改范围】；验收：【行为与错误】。
身份改动补 nestjs-auth；表/SQL 改动补 PostgreSQL Skill；ORM/事务接入补 nestjs-data。
沿用现有 ORM 与运行器，业务行为按 TDD，验证 HTTP 输入与拒绝路径数据不变。
```

浏览器回归：

```text
使用 $playwright-best-practices，任务：【用户闭环】。
先检查本地 @playwright/test、浏览器与服务，把测试保存进现有目录。
区分 mock UI 与真实 API/数据库验证；按语义区分多个按钮，报告实际结果和未验证项。
```

团队用两个独立对话时，需求方持有原始验收，执行方按表选 Skill；按“验收项→产物→证据→接受/缺口/未验证”反馈，缺口回原执行对话修正。详见 [团队协作](团队协作.md) 和 [使用手册](使用手册.md)。无 AI 任务总时限不等于关闭测试超时或无限重复阻塞检查。

## 当前覆盖与限制

当前 27 个 Skills：25 个第三方 Skill（部分入口适配）+ 2 个本地入口 beginner-fullstack、nextjs-docs。候选取舍、来源与验证见 [选型更新](research/Skills选型更新-2026-12-08.md)。此前两轮对照实验不覆盖本次新增 Skill，不能证明本次性能或漏检率改善。
