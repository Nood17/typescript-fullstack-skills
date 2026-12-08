# Playwright Test 技术冒烟

独立的合成表单/本地 HTTP 示例，用于检查新增 Skill 推荐的语义定位、可重试断言、隔离和失败检测是否能实际执行。不是 React/Nest/PostgreSQL 全栈任务，也不是有/无 Skill 或模型效果测试；不得引用它证明 AI 提效。

需要 Node、项目本地 @playwright/test 1.65.2、已安装 Microsoft Edge。进入本目录运行：

```powershell
npm install
npm test
```

如果改用 Playwright Chromium，需要安装兼容浏览器，并按实际情况调整 config 的 channel。安装示例依赖只在本目录，不要向实际产品根目录混入示例配置。

反例验证：临时让合成服务接受空标题，预期正常流程与隔离仍通过、拒绝路径用例失败（400 变成 200）。PowerShell：

```powershell
$env:SMOKE_BROKEN = '1'
npm test
Remove-Item Env:SMOKE_BROKEN
```

输出在 test-results/。这里的 acceptedWrites 仅为内存计数，不是数据库证据；两个 context 的隔离不代表真实授权规则正确。AI 任务不设总时限与用例的 15 秒挂起保护是不同设置。
