"""Apply the documented local skill adaptations without overwriting unknown edits."""
from __future__ import annotations

import difflib
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

FILES = {
    "beginner-fullstack/SKILL.md": '''---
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
''',
    "beginner-fullstack/agents/openai.yaml": '''interface:
  display_name: "新手全栈项目落地"
  short_description: "面向新手按阶段完成需求设计开发测试复查与上线交付的中文指南"
  default_prompt: "使用 $beginner-fullstack，检查当前项目与进度，推荐并完成当前阶段的下一步。"
''',
    "research/SKILL.md": '''---
name: research
description: 调研技术选型、官方文档或 API 事实，按一手来源整理可核对的结论。
---

# 技术调研

本项目适配自 Matt Pocock research；固定提交与原文件哈希见根目录 skills.lock.json。

先明确要支持的决策，再查询官方文档、源代码、标准或原始研究。会变化的事实核对当前来源；现有项目优先匹配安装版本。区分已证实、推断、未解决问题。

默认在当前 Agent 内完成。只有用户明确要求分工、且工具可用时才委派。没有浏览能力时说明限制，仍可检查本地代码和文档，不虚构外部结论。

重要选型写入 docs/research/ 下的一份中文笔记，列出问题、来源、比较、推荐、适用限制和待验证事项。普通短问答直接在回复中附来源。资料数量服从决策需要，不为凑流程增加无关比较。
''',
    "code-review/SKILL.md": '''---
name: code-review
description: 复查代码或阶段交付，分别检查需求符合性和工程正确性，支持提交差异与本地文件范围。
---

# 本地代码复查

本项目适配自 Matt Pocock code-review；固定提交与原文件哈希见根目录 skills.lock.json。

## 范围与来源

用户给定基线时验证 Git 引用并读取实际 diff、未跟踪文件及相关上下文。用户未给基线但指定文件或功能时按明确范围检查。尚无 Git 的新项目可按文件清单复查；范围不明确且会实质改变结果时再追问。不要假定 main、HEAD 或任务平台存在。

规格依次取用户指定路径、当前阶段规格、docs/specs 与当前任务明确要求。没有规格时说明需求检查的限制，继续可执行的代码检查。编码规范取项目 AGENTS.md、现有约定和适用技术文档。无需安装外部任务系统。

## 两个视角

默认在当前 Agent 顺序独立检查；只有用户明确要求且工具可用时使用多 Agent。

1. **需求符合性**：每项验收是否真正实现、是否遗漏边界、是否出现范围外行为。引用需求与对应代码。
2. **工程正确性**：输入验证、业务不变量、身份/权限/数据隔离、事务与并发、错误处理、迁移兼容性、UI 状态、测试有效性及模块职责。重复规则、过度抽象和职责散落是线索，不自动构成缺陷。

复查 HTTP／数据库功能时，沿请求解析、controller、业务规则、持久化的实际调用链检查；即使服务方法内校验正确，也要确认入口能把异常输入送到该校验。读取 [请求与数据边界](references/request-boundaries.md)，按真实参数类型和 Schema 推导检查，不依赖固定示例值。

问题优先记录能够说明触发条件与影响的缺陷。每条给出文件/行、触发场景、影响、建议；证据不足标为待验证，不把风格偏好冒充 Bug。静态分析不能替代运行证据。

## 收尾

只读复查只报告；用户授权修复或开发收尾时，修复可复现缺陷并运行匹配检查。分别报告两个视角的发现、已执行检查和未验证事项；需要记录时使用 docs/templates/阶段复查.md。没有发现问题不等于已执行所有测试，也不等于已部署。
''',
    'beginner-fullstack/references/two-role-delivery.md': '''# 双角色交付

仅在用户要求双角色协作时使用两个独立对话；一个对话内模拟两人不算独立复核。

- 需求方持有业务目标、验收与范围；提出本次需求，核对执行方的产出和运行证据。反馈指出未满足的具体行为，保持原验收稳定；新增需求单独标注，不悄悄扩大范围。
- 执行方持有代码与实现上下文；按需求实施或只读复查，回复修改、实际检查、阻塞和需要的业务决策。收到反馈后只处理对应缺口，保留已经成立的证据。
- 对话间传递原始需求、代码版本／文件范围、执行结果和可复现反馈；各自保留历史。需求方不只凭“已完成”接受，执行方不凭对方接受声称独立检查全过。
- 需求方确认验收后，执行方交付最终状态；未解决的环境阻塞和范围外问题分别列出。用户给定时间预算时遵守预算，无时间上限时以验收完成结束；同一阻塞没有新信息时报告原因，避免无进展循环。
''',
    'code-review/references/request-boundaries.md': '''# 请求与数据边界

用于有 HTTP 输入或数据库约束的复查。先看真实解析器、参数类型和 Schema，再选能区分正确与错误实现的输入；不为每个接口堆相同模板测试。

1. **到达校验之前。** 整个请求体缺失或为 null 时，controller 的属性读取、解构、trim／类型转换能否先抛异常？字段缺失、null、标量、数组和对象分别如何进入规则？只看字段级 DTO 或 service 校验可能遗漏入口异常。
2. **跨层取值范围。** 路径／查询参数经 JavaScript 转换后，是否仍符合目标数据库列、枚举和业务范围？从实际列类型推导上下界、离散值与空值。数据库拒绝坏输入不等于 API 已正确返回参数错误。
3. **权限与写入顺序。** 身份、角色和资源归属都要约束到目标资源；拒绝路径不能先写入。SQL 约束保证的数据关系与业务权限分别核对。
4. **形成证据。** 对疑点给位置、具体请求、预期与实际影响；真实 HTTP 或 SQL 证据优于“可能有问题”。只读任务使用只读事务或内存写入拦截，核对数据不变；不得为复现而改变业务数据。

收尾前核对：请求入口已覆盖，数据类型范围已核对，每项需求和已确认问题有依据。静态推断、已运行验证和环境阻塞分别报告；已有清单通过不代表其外没有缺陷。
''',
}


def apply() -> None:
    lock_path = ROOT / "skills.lock.json"
    lock = json.loads(lock_path.read_text(encoding="utf-8"))
    upstream = lock["upstream_files"]
    adaptations = []
    # Check all targets before changing any of them.
    for rel, body in FILES.items():
        target = ROOT / ".agents/skills" / rel
        if target.exists() and target.read_bytes() != body.encode("utf-8"):
            key = target.relative_to(ROOT).as_posix()
            if hashlib.sha256(target.read_bytes()).hexdigest() not in {upstream.get(key), lock.get("files", {}).get(key)}:
                raise SystemExit(f"Refusing to overwrite locally edited file: {target}")
    for rel, body in FILES.items():
        target = ROOT / ".agents/skills" / rel
        key = target.relative_to(ROOT).as_posix()
        if key in upstream:
            if target.read_bytes() != body.encode("utf-8"):
                original = ROOT / "docs/skill-patches/upstream" / rel
                source = original if original.is_file() else target
                if hashlib.sha256(source.read_bytes()).hexdigest() != upstream[key]:
                    raise SystemExit(f"Missing verified upstream original for patch: {rel}")
                patch = ''.join(difflib.unified_diff(source.read_text(encoding="utf-8").splitlines(True),
                                                    body.splitlines(True), fromfile="upstream/" + rel,
                                                    tofile="workspace/" + rel))
                p = ROOT / "docs/skill-patches" / (rel.split('/')[0] + ".patch")
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(patch, encoding="utf-8")
            adaptations.append({"path": key, "upstream_sha256": upstream[key],
                                "reason": "Local specs and scoped workflow; code review traces request/data boundaries; no tracker dependency"})
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(body, encoding="utf-8", newline="")
    lock["local_adaptations"] = adaptations
    lock_path.write_text(json.dumps(lock, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Configured {len(FILES)} local skill files; {len(adaptations)} upstream adaptations.")


if __name__ == "__main__":
    apply()
