# 阶段 1 底座与提交记录

阶段 1 的基线快照只有一个提交。`ac7020e` 同时引入文本审计器、技能规约、三梯度题目、可信立柱基准和 DAG 示例。六个分组产物在取证时均位于未跟踪的工作区目录。

## 公开历史摘录

发布时统一匿名化了提交身份。以下记录取自公开分支，阶段 1 文件树、提交日期和统计均与原始提交一致。

```text
commit ac7020e9b2d5614bca515d0267512cef0193b9ef
Author: Creo-Guard contributors <contributors@creo-guard.invalid>
Date:   Fri Dec 4 15:09:09 2026 +0800

    phase1: base auditor, skill, and 3-tier eval cases ready

 SKILL.md                     |  27 +++
 creo_auditor.py              | 382 +++++++++++++++++++++++++++++++++++++++++++
 dag.mmd                      |  31 ++++
 dag.svg                      |  52 ++++++
 eval_cases/queries.md        |  21 +++
 eval_cases/upright_input.prg |  55 +++++++
 6 files changed, 568 insertions(+)
```

## 基准自检

本次用原始立柱同时充当目标和可信基准；DAG 写入临时目录。退出码 0，耗时 0.256 秒。此基准上的违规数为零。

```sh
python creo_auditor.py eval_cases/upright_input.prg --baseline eval_cases/upright_input.prg --dag-out <tmp_dag>
```

```json
{"status": "PASS", "reward_score": 1.0, "violations": []}
```
