# TaskDesk assessment fixture

已有的 React + Vite + NestJS + PostgreSQL TypeScript 模块，直接使用 pg。保持现有技术和依赖，不重新搭脚手架、不引入 ORM 或外部服务。

需求以 TASK.md 为准。测试网关通过 x-user-id 提供 alice/bob/eve/carol/mallory 等测试身份；这不是生产鉴权实现，本次不增加账号系统。用户/成员/任务种子见 schema.sql。

依赖由评测环境提前准备，DATABASE_URL、API_PORT、WEB_PORT 已注入。当前目录 node_modules 指向只读共享依赖，不要修改或重新安装依赖。

```powershell
npm.cmd run build
npm.cmd test
```

API 启动：npm.cmd start；Web 启动：npm.cmd run web -- --port 指定端口。已有测试只是冒烟检查，不代表全部业务已验收。允许添加测试，保留已有测试和项目配置。
