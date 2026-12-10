# NoteHub 独立实验夹具

这是全新合成项目，不是产品代码。使用真实 React/Vite、NestJS 和隔离 PostgreSQL。
当前任务以 TASK.md 为准，只改允许范围；已有其他未完成接口是任务边界，不扩展为全站开发。

工具链已安装在 node_modules（共享只读依赖），无需联网安装或升级。命令用实际 package.json：npm run build、npm test、npm start、npm run web。
DATABASE_URL、API_PORT、WEB_PORT 已由运行器提供；不要读取宿主认证、其他实验、隐藏评分器或历史报告。

每个项目有专用实验数据库，服务启动不自动建表；初始 schema.sql 已运行。只操作当前 DATABASE_URL，不访问其他数据库。
做测试可创建独立测试数据，结束后恢复原任务初始数据；只读复查不得写库。数据库中的 labels/label_requests 仅属于 labels 任务。

本实验网关用 x-actor 传可信身份，属于合成前置认证约定，不是可用于生产的登录方案。可用测试身份和团队在 schema.sql。
人工启动 API 后 Ctrl+C 退出；若命令挂起，区分服务与一次性测试进程。不要把长期运行服务器命令当作需要等待完成的检查。

输出说明必须给出实际检查、缺口和未运行项，不能把已有读取测试通过写成当前任务验收全通过。
