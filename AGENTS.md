# AGENTS.md

## 开发流程

1. **切新分支**，不要直接改 `main`。

   ```bash
   git checkout -b feat/<简短描述>
   ```

2. **部署到容器本地测试**并等待反馈。反馈没有问题后再提交

   ```bash
   docker cp main.py astrbot:/AstrBot/data/plugins/astrbot_plugin_rule_injector/main.py
   docker restart astrbot
   ```

3. **合并分支**。将分支合如main分支，同一件事的多轮返工 squash 成一个提交。

   ```bash
   git checkout main
   git merge feat/<简短描述>
   ```

4. 合并后删除开发分支

## 硬性约束

- 禁止修改 AstrBot 源码，只能使用它暴露出来的钩子。
- 禁止替用户补充需求、假设目标。如果有模糊的地方，追问清楚为第一优先级。
- 系统的每一个功能都应该有唯一的实现，如果遇到同样的功能优先考虑抽象而不是重复开发同样的功能。
- 除了最核心的功能点，其它一律不做。尽可能简单的让代码运行起来。
- 抽象只在必要时做，如同样功能出现**三次及以上**。三行简单的重复，胜过一行过分的抽象。
- 页面设计中提示语是设计缺陷的补偿，优先考虑使用布局本身来帮助功能的理解。
- 代码注释只简要说明功能点，不做其它多余解释。
- 文案统一在.astrbot-plugin/i18n/zh-CN.json维护
