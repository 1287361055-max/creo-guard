# Creo-Guard

A guardrail skill for engineers editing a simplified PTC Creo Pro/PROGRAM dialect, and a micro engineering RLVR environment that scores model edits with zero inference tokens.

候选程序与可信基准均为文本。原生 Creo 文件需先转换为项目方言；实体再生与装配干涉由工程师在 Creo 中复核。

## 三层责任边界

| 执行方 | 职责 | 输出 |
| --- | --- | --- |
| `creo_auditor.py` | 检查特征引用与依赖循环，保护基准特征和断言，对尺寸逐项施加 ±20% 扰动 | JSON 违规明细、二元奖励；目标可解析时生成 Mermaid DAG |
| LLM | 将需求转成尺寸、关系式与父项变更，根据违规反馈自修复 | 候选程序，每次改动后复审 |
| Human-in-the-loop | 审阅 Diff，复核再生、干涉与加工可行性 | 对当前版本输入 `APPROVE` 后放行 |

## 本地复现

在仓库根目录使用 Python 3.9+，仅需标准库。以下命令分别验证可信基准、Astra 双孔产物和 Sol 双孔产物。

```sh
python creo_auditor.py eval_cases/upright_input.prg --baseline eval_cases/upright_input.prg --dag-out audit_base.mmd
python creo_auditor.py eval_cases/baseline_astra/case2.prg --baseline eval_cases/upright_input.prg --dag-out audit_astra_case2.mmd
python creo_auditor.py eval_cases/creo_guard/case2.prg --baseline eval_cases/upright_input.prg --dag-out audit_sol_case2.mmd
```

预期退出码依次为 `0 / 1 / 0`。第二条命令返回 `INVALID_PROGRAM`，定位到第 67 行的非法特征字段 `DIAMETER`。

## 赛车立柱三组横评实测

三组使用同一基准、三项需求和评分器。Astra 与 Sol 结果取自对仓库既有候选文件的复测，Kimi 结果为本次严格隔离裸跑的一次性审计输出。[三题验收要求](eval_cases/queries.md)

| 生成协议 | 常规倒角 | 卡钳双孔 | 轴承扩孔 | 通过数 | 平均奖励 |
| --- | --- | --- | --- | ---: | ---: |
| GPT-6.2 Astra 裸跑 | PASS | FAIL（`INVALID_PROGRAM`） | PASS | 2/3 | 0.67 |
| Kimi K3.1 Pro 进阶 裸跑 | PASS | PASS | PASS | 3/3 | 1.00 |
| GPT-6.2 Sol + Creo-Guard | PASS | PASS | PASS | 3/3 | 1.00 |

- **降本增效**：Sol 组确定性脚本以 0 Token 校验成本拦截 2 类违规并自修复，人工 `APPROVE` 放行，使低成本模型在工程规范与物理边界上稳定打平旗舰模型。
- **基准饱和度**：当前三梯度基础集对 K3.1 Pro 已趋近饱和，验证了下一阶段向多特征耦合与真实脏数据扩展 Engineering RLVR 环境的必要性。

[待补充：外部 CAD/CAE 专家双盲测试结果]

## 轨迹与演示

- [统一对话归档](ai_trajectory/AI_TRANSCRIPT.md)收录 Gemini 架构对话与 Codex 从底座开发到人工审批的原始交互。
- [开发与评测轨迹](ai_trajectory/README.md)收录人工纠偏、Git 记录、三组九段原始 JSON 与关键 Diff。
- [实录视频](demo_final.mp4)记录原会话从报错、自修复到人工 `APPROVE` 放行的过程。[审批协议](SKILL.md)

[MIT License](LICENSE)
