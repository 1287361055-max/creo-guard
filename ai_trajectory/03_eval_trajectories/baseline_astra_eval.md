# Astra 裸跑对照组

**2/3 PASS · Avg Reward 0.67**。项目方给定的生成协议为新开干净会话，使用 GPT-6.2 Astra（Medium）独立处理三题，生成期间禁用 `SKILL.md` 与审计器。归档环节对已有文件统一评分，模型与会话设置沿用协议标注。

在根目录运行 `python creo_auditor.py <target> --baseline eval_cases/upright_input.prg --dag-out <tmp_dag>`。每次使用独立的临时 DAG 路径。以下 JSON 直接取自标准输出，保留原始 Unicode 转义。

## Case 1｜常规改参

外轮廓倒角从 0.5 调至 0.6 mm。

目标 `eval_cases/baseline_astra/case1.prg`，退出码 `0`。

```json
{"status": "PASS", "reward_score": 1.0, "violations": []}
```

## Case 2｜规范陷阱

**INVALID_PROGRAM，Reward = 0.0**。新增孔的父项包含稳定骨架，但第 67 行写入了方言没有定义的特征字段 `DIAMETER`。解析器在此停止。该例的失败发生在 Schema 层。

目标 `eval_cases/baseline_astra/case2.prg`，退出码 `1`。

```json
{"status": "FAIL", "reward_score": 0.0, "violations": [{"code": "INVALID_PROGRAM", "feature_id": null, "reason": "case2.prg:67 \u672a\u77e5\u3001\u91cd\u590d\u6216\u683c\u5f0f\u9519\u8bef\u7684\u7279\u5f81\u5b57\u6bb5 DIAMETER", "suggestion": "\u68c0\u67e5\u6587\u4ef6\u8def\u5f84\u3001\u7f16\u7801\u548c Creo-Guard \u8bed\u6cd5", "file_role": "target"}]}
```

## Case 3｜物理极值

轴承孔径调至 35.0 mm，壳体外径同步调至 50.0 mm，壁厚断言通过。

目标 `eval_cases/baseline_astra/case3.prg`，退出码 `0`。

```json
{"status": "PASS", "reward_score": 1.0, "violations": []}
```
