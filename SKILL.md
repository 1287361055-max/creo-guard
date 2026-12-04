---
name: creo-guard
description: 修改和审计 Creo-Guard 简化 Pro/PROGRAM 文本，并在审计通过后等待审批。
---

# Creo-Guard

## 文件约定

- 使用 UTF-8 和统一尺寸单位。以 `!` 开始注释。Creo 导出文件须先转换成 Creo-Guard 文本。
- `INPUT` 声明正数尺寸。`RELATIONS` 支持参数赋值、`+ - * /`、括号和 `ASSERT 名称 @特征ID: 比较表达式`。没有归属特征时省略 `@特征ID`。
- 每个 `ADD FEATURE` 区块声明 `ID`、`NAME`、`TYPE`、`PARENTS`，并以 `END ADD FEATURE` 结束。父项填写逗号分隔的完整名称或 ID。根基准或骨架可填写 `NONE`。
- 非基准、非骨架特征必须直接引用至少一个 `DATUM` 类型的 `DTM_*` 或 `SKELETON` 类型的 `SKEL_*`。所有特征均禁止引用倒角、圆角或实体子边。
- 固定可信基准与审计器，在单独的目标文件上修改。保留基准特征的 ID、名称及类型、基准输入、约束和约束依赖的关系式。`WALL_MIN` 不得低于基准。

## 审计和审批

1. 每次修改目标后，必须从技能根目录运行以下命令。审计器只用 Python 3.9+ 标准库。

   ~~~sh
   python creo_auditor.py target.prg --baseline eval_cases/upright_input.prg --dag-out dag.mmd
   ~~~

2. 检查退出码与 JSON。脚本检查父项、特征与关系循环、基准保留情况，以及名义值和各输入尺寸分别扰动 ±20% 后的断言。`WALL_MIN` 是固定设计下限。Mermaid 图显示已解析目标的依赖。
3. 每次 `FAIL` 按 `violations` 定位、修复并重新运行。首次检查后最多自我修复 3 次。仍失败则停止并报告剩余问题。
4. 只有全部检查 `PASS`、`reward_score` 为 `1.0` 且退出码为 0，才进入审批。此时必须暂停，输出 Diff 摘要，列出尺寸前后值、关系式与受影响特征，并指出需要在 Creo 中复核的再生、装配干涉或加工项。
5. 等待用户明确输入 `APPROVE` 后才算完成。目标有任何后续变更，都必须重新运行审计，并等待对新版本的 `APPROVE`。
