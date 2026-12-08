---
name: playwright-best-practices
description: 编写、运行或维护保存在仓库中的 TypeScript Playwright Test 端到端测试，处理定位、等待、隔离、多用户权限和失败证据；不替代手工浏览器操作或 API 单元测试。
license: MIT
metadata:
  author: currents.dev
  adaptation: typescript-fullstack-skills
---

# TypeScript Playwright Test

适配自 Currents Playwright Best Practices；固定提交、上游哈希见 skills.lock.json，保留的原始入口见 docs/skill-patches/upstream/playwright-best-practices/SKILL.md。下列参考是上游快照，不是当前项目配置，也未经逐条运行认证。

## 先确认工具和验收

读取实际测试目录、playwright.config.*、package.json、锁文件和启动脚本。沿用项目包管理器与 @playwright/test 版本；CLI Skill、Python playwright 命令存在不证明 Node Playwright Test 和浏览器已可用。使用项目本地命令（如已有 pnpm exec playwright test），不要用全局同名程序或无意下载 latest。没有应用或工具时给出缺项，不编造测试通过。

## 只读当前任务的参考

| 任务 | 参考 |
| --- | --- |
| 业务页面流程 | [定位](core/locators.md)、[断言与等待](core/assertions-waiting.md) |
| 配置与启动服务 | [配置](core/configuration.md)；命令/ORM/端口按本项目替换 |
| 数据隔离 | [夹具](core/fixtures-hooks.md)、[测试数据](core/test-data.md) |
| 跨用户、团队、角色 | [多用户](advanced/multi-user.md) |
| 错误、超时、偶发失败 | [诊断](debugging/debugging.md)、[不稳定测试](debugging/flaky-tests.md) |
| 无障碍 | [无障碍](testing-patterns/accessibility.md) |
| Next 或 WXT 特有问题 | [Next](frameworks/nextjs.md) 或 [扩展](testing-patterns/browser-extensions.md)；分别先读 nextjs-docs 或 wxt-docs 核对版本 |

## 本项目执行约束

- 从验收行为推导测试。使用有名称的 role/label、自动等待及可重试断言；多按钮时按语义区分提交和取消，不依赖 DOM 顺序。无需求依据时不把固定提示文案当唯一成功标准；明确的文案要求仍需验证。
- 页面被 mock 的用例只能证明 UI/契约行为；关键链路还须真实 Nest + 隔离 PostgreSQL 的 E2E/集成测试。分清浏览器、HTTP、数据库证据，不把其中一个通过写成全栈通过。
- 沿用现有 ORM、迁移与测试运行器；参考中的 Prisma、NextAuth、服务端口、CI 供应商均为示例。不得照搬 force-reset、生产 URL 或数据清理命令。操作测试库前核对专用数据库和数据边界；测试账号认证状态、Cookie、trace 等按敏感数据处理。
- Next 的开发/生产服务器与 API 使用明确且不冲突的端口；发布验收需要覆盖生产构建。扩展仅在具备兼容浏览器、构建产物和隔离 profile 时测试，Web 通过不代表扩展通过。
- 先跑受影响用例；只有新改动、失败或未解决风险需要时再扩展。上游重复 5/20/50 次和多浏览器全覆盖不是每次默认要求。测试本身的合理超时用于暴露挂起，不是 AI 任务的总时间上限；用户未设总上限时按验收与真实阻塞收尾。
- 给出实际执行命令、通过/失败数、失败产物路径与未验证项。需要的应用/浏览器无法运行时保留可审阅测试，并明确未运行；不得通过增加 retries、waitForTimeout 或改写验收掩盖缺陷。
