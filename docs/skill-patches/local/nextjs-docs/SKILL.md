---
name: nextjs-docs
description: 处理 Next.js 路由、Server/Client Components、数据缓存、Server Actions、构建和升级时，先定位实际安装版本的官方文档；不用于普通 React SPA 或 WXT。
---

# Next.js 版本匹配入口

本工具包编写的文档路由 Skill，不是 Vercel 官方 Skill。依据 [Next.js 官方 Agent 指南](https://nextjs.org/docs/app/guides/ai-agents)，核对日期 2026-12-08。

1. 在实际 Web 应用目录读取 package.json、锁文件和已有 AGENTS.md。确认已安装 Next 版本、App/Pages Router、包管理器与构建脚本；声明的版本区间不等于安装版本。只读调研或工具包空目录不得为了查询而创建应用。
2. 优先定位该应用可解析的 next 包目录，读取 dist/docs/llms.txt 后只打开对应章节。Next 16.2+ 提供随包文档，但实际文件是否存在仍须检查；旧包目录可能带数字前缀。在 pnpm/monorepo 中不能假定仓库根 node_modules/next 存在。可在 Web 包目录执行 node -p "require.resolve('next/package.json')" 定位。
3. 本地文档不存在时，查询与安装版本对应的官方文档或 vercel/next.js 对应 tag 的 docs 源码；当前网站可能描述更新版本，标明差异。不能查到则明确未确认 API，不以记忆冒充事实。不要自动执行 canary codemod 或升级项目来满足 Skill。
4. 按任务读取路由、RSC 边界、数据获取/缓存/失效、变更、错误、配置或测试章节。缓存行为先分版本与配置；用户/租户私有数据不得跨身份共享缓存。Server Actions/Route Handlers 仍需验证身份、权限和输入。
5. 本项目业务规则与数据写入由 Nest 应用层负责。Next 页面/Server Actions 可作 UI 或 BFF（前端专用的接口适配层），不能复制领域规则、直接共享 ORM 实体或泄露服务端密钥。Next 使用自身构建链，不另配 Vite。
6. 按现有脚本运行受影响的类型检查、Lint、构建及必要浏览器流程。构建通过不证明运行行为正确；记录实际命令、结果和未验证项。纯文档变更不要求构建应用。

官方 next-dev-loop 仅在已选择该工作流、Next 16.3+、Turbopack、agent-browser >=0.31.1 且运行时工具可用时另行安装使用；该最低要求来自本次核对的官方快照，后续先重查。缺少条件时继续本项目可执行的验证，不为启用它强行升级、全局安装工具或停止整个交付。持久化 E2E 测试读 ../playwright-best-practices/SKILL.md，React 性能读 ../react-best-practices/SKILL.md。
