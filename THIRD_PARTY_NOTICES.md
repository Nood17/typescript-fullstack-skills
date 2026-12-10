# Third-party sources and local modifications

This repository distributes a curated snapshot of third-party Agent Skills.
It is not an official distribution of the upstream projects. Original toolkit
material is MIT-licensed; the root license does not replace upstream terms.

The exact source commits and paths are recorded in `skills.lock.json`.
Copyright and attribution statements in vendored files are retained.

| Upstream | Included material | Terms / retained notice |
| --- | --- | --- |
| [obra/superpowers](https://github.com/obra/superpowers) | TDD, systematic debugging, completion verification | [MIT](docs/licenses/obra--superpowers--LICENSE.txt) |
| [mattpocock/skills](https://github.com/mattpocock/skills) | Research, domain modeling, codebase design, code review | [MIT](docs/licenses/mattpocock--skills--LICENSE.txt) |
| [vercel-labs/agent-skills](https://github.com/vercel-labs/agent-skills) | React best practices and web design guidelines | React SKILL.md declares MIT; this pinned tree contains no LICENSE/NOTICE file. Original metadata, author attribution, source commit and rules are retained; web-design-guidelines uses a bundled upstream snapshot identified in its SKILL.md. |
| [anthropics/skills](https://github.com/anthropics/skills) | frontend-design | [Apache-2.0](.agents/skills/frontend-design/LICENSE.txt); [upstream notices](docs/licenses/anthropics--skills--THIRD_PARTY_NOTICES.md) |
| [antfu/skills](https://github.com/antfu/skills) | Vite and Vitest | [MIT](docs/licenses/antfu--skills--LICENSE_md.txt); source documentation attribution retained |
| [supabase/agent-skills](https://github.com/supabase/agent-skills) | PostgreSQL best practices | [MIT](docs/licenses/supabase--agent-skills--LICENSE.txt) |
| [wshobson/agents](https://github.com/wshobson/agents) | Tailwind design system | [MIT](docs/licenses/wshobson--agents--LICENSE.txt) |
| [nestjs/agent-skills](https://github.com/nestjs/agent-skills) | Six NestJS skills | [MIT](docs/licenses/nestjs--agent-skills--LICENSE.txt) |
| [wxt-dev/wxt](https://github.com/wxt-dev/wxt) | wxt-docs | [MIT](docs/licenses/wxt-dev--wxt--LICENSE.txt) |
| [microsoft/playwright-cli](https://github.com/microsoft/playwright-cli) | playwright-cli skill and references | [Apache-2.0](docs/licenses/microsoft--playwright-cli--LICENSE.txt) |
| [currents-dev/playwright-best-practices-skill](https://github.com/currents-dev/playwright-best-practices-skill) | Playwright Test guidance and references | [MIT](docs/licenses/currents-dev--playwright-best-practices-skill--LICENSE.md) |
| [shareAI-lab/lab-skills](https://github.com/shareAI-lab/lab-skills) | skill-judge and rubric | [Apache-2.0](docs/licenses/shareAI-lab--lab-skills--LICENSE.txt) |

Anthropic skill-creator is additionally included under the local name skill-benchmark, with its bundled LICENSE.txt. The local entry and statistics helper adapt it to Codex and preserve unknown metrics.

## Modified files

Nine upstream entrypoints are adapted: research, code-review, codebase-design,
frontend-design, test-driven-development, nestjs, nestjs-production,
playwright-best-practices and skill-benchmark. Adaptations scope lifecycle routing, validation,
terminology, visual briefs and optional services to this toolkit. The modified files identify the adaptation. Their original hashes
and changes are retained in `skills.lock.json` and `docs/skill-patches/`.

The `beginner-fullstack` and `nextjs-docs` entrypoints, Chinese project manuals, packaging and
installation scripts are toolkit-authored. Other vendored files are kept
at their pinned upstream snapshots. Framework documentation references can
have their own terms; retain those attributions when reusing their contents.
