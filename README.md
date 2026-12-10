# TypeScript Fullstack Skills

面向新手与实习生的中文 TypeScript 全栈开发 Skills 工具包，覆盖 **调研 → 需求 → 设计 → 开发 → 测试 → 复查 → 上线交付**。

当前版本为 v1.4.0，共 27 个 Skills；新增内容评判、任务性能对照与可生成索引，并完成第三轮 18 组主对照、27 组消融。准确清单见 [Skills 索引](docs/Skills索引.md)，结果与限制见 [最终对照报告](docs/第三轮最终对照报告.md)。

[Skills 索引](docs/Skills索引.md) · [完整使用手册](docs/使用手册.md) · [团队协作](docs/团队协作.md) · [全流程 Skill 分工](docs/全流程Skill分工.md) · [最新实测](docs/第三轮最终对照报告.md) · [发布包](https://github.com/Nood17/typescript-fullstack-skills/releases) · [来源与许可证](THIRD_PARTY_NOTICES.md)

这里是项目内的 Skills 与开发手册，示例项目名为 **TaskDesk**。它从个人任务清单（ToC）起步，再扩展为团队任务看板（ToB）。目前交付的是开发工具包，尚未生成 TaskDesk 应用、数据库或线上服务。

## v1.3.0 选型与优化

从 skills.sh、SkillsMP 和原仓库筛选后，新增 TypeScript Playwright Test 适配入口与本地 nextjs-docs，共 25 个 Skills；细化框架/阶段分工，修正测试范围、视觉预设及可选监控接入。见 [候选取舍](docs/research/Skills选型更新-2026-12-08.md)、[验证记录](docs/Skill选型验证.md) 和 [阶段职责表](docs/全流程Skill分工.md)。本次没有重跑完整对照，下面的历史结果不代表本次改进效果。

## 已有实测

v1.4.0 第三轮使用新合成任务、真实模型/数据库/浏览器和两个独立角色对话，双方均无 AI 任务总时限。主实验 18/18、消融 27/27 已独立评分，原始检查全过分别为 14/18、19/27；名称与提示角色造成的评分误判另附诊断，未覆盖原分数。保留路由、传输失败与收尾缓存误报记录，详见 [第三轮报告](docs/第三轮最终对照报告.md)、[恢复说明](docs/第三轮恢复与复跑.md) 和 [公开证据](evals/round3/evidence)。本轮没有显示主实验完整包整体提速；不能把小样本消融解读为单个 Skill 无用。

v1.2.0 的一轮使用 18 个双对话任务、36 个独立会话，旧／优化 Skills 都不限时。已知复查命中由 **12/16 到 15/16**；功能实现耗时中位数下降约 27%，原题复查耗时上升约 47%，仍有遗漏。详见 [第二轮实测报告](docs/第二轮实测报告.md) 与 [首轮报告](docs/实测报告.md)，不承诺全面提效。

实验代码与证据在 evals/，安装到已有团队项目时不会复制。两个角色的日常操作见 [使用手册](docs/使用手册.md#用两个独立对话协作)。

## 下载与安装

需要 Git（克隆时）和 Python 3.10+（校验/安装脚本）；Skills 文件本身已包含在仓库和 ZIP 中，无需再次下载上游。

新项目：

```bash
git clone https://github.com/Nood17/typescript-fullstack-skills.git
cd typescript-fullstack-skills
python -X utf8 scripts/workspace_skills.py verify
```

也可从 Releases 下载 ZIP，解压后将内部的 `typescript-fullstack-skills` 文件夹作为工作区打开。

已有团队项目：从本工具包目录运行下面两条命令，将 `../your-project` 换成项目实际路径：

```bash
python -X utf8 scripts/install_into_project.py ../your-project
python -X utf8 scripts/install_into_project.py ../your-project --apply
```

第一条仅预览；第二条才写入。已有不同内容的 Skill 或文档会阻止安装，已有 AGENTS.md 保留并附加工具包入口。详情见[使用手册](docs/使用手册.md)。**不要仅复制 beginner-fullstack 一个目录，它依赖同包文档和专项 Skills。**

## 第一次使用

1. 在 Codex 中选中已克隆/解压的工具包，或已安装的实际项目工作区，开启一个新对话。新装 Skills 在后续对话加载。
2. 复制下面的话。只做环境检查，不需要先安装 Docker 或理解全部术语。

```text
使用 $beginner-fullstack，按 docs/新手上手.md 的第 0 步检查当前工作区。
解释当前已安装的 Skills、开发项目还缺什么，以及推荐的下一步。
只读检查，不安装运行环境、不创建业务代码。
```

3. 按 [新手上手](docs/新手上手.md) 开始一个阶段。只需记住 `$beginner-fullstack`，专项 Skills 按任务使用。

如果界面无法选中这个名称，直接说：

```text
读取 .agents/skills/beginner-fullstack/SKILL.md，并按其中流程处理这次任务。
```

## 去哪里找什么

| 想做的事 | 文档 |
| --- | --- |
| 从零开始，理解术语和工作方式 | [新手上手](docs/新手上手.md) |
| 下载、已有项目安装、日常使用与维护 | [完整使用手册](docs/使用手册.md) |
| 多人分工、接口约定、联调与合并 | [团队协作](docs/团队协作.md) |
| 选定功能、安排里程碑、判断完成 | [项目路线](docs/项目路线.md) |
| 看框架分工、目录与 DDD/MVC 约束 | [技术与架构](docs/技术与架构.md) |
| 复制调研、开发、排错、复查提示词 | [提示词](docs/提示词.md) |
| 看 Skill 来源、版本限制与调用方式 | [Skills 汇总](docs/Skills汇总.md) |
| 准备部署、验证和回滚 | [上线与交付](docs/上线与交付.md) |
| 检查工具安装与文件完整性 | [安装与维护](docs/安装与维护.md) |
| 查看本次实际执行结果与限制 | [安装验证记录](docs/安装验证.md) |
| 看不限时双对话、优化前后结果与限制 | [第二轮实测报告](docs/第二轮实测报告.md) |
| 看第三轮有无 Skill、分组消融和原始证据 | [第三轮最终报告](docs/第三轮最终对照报告.md) |
| 看首轮有／无 Skill 对照与原始问题 | [首轮实测报告](docs/实测报告.md) |

## 已安装范围

- 项目级入口：`.agents/skills/beginner-fullstack/`。
- 25 个上游 Skills：测试/调试/验收、领域设计、调研、复查、React、Tailwind、Vite、Vitest、NestJS、PostgreSQL、WXT、Playwright，以及内容评判与性能对照；另有 2 个本地入口。
- 上游提交、来源和实际安装文件哈希：`skills.lock.json`。
- 中文工作协议：`AGENTS.md`，只对当前目录及子目录生效。
- 示例规格和复查模板：`docs/templates/`。

校验安装文件：

```powershell
python -X utf8 scripts/workspace_skills.py verify
```

这条命令验证 Skills 文件，不代表业务应用测试通过。没有修改个人级 Codex 配置，也没有安装全局插件、CodeGraph 或发布服务。
