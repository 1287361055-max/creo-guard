# Creo-Guard 开发与评测轨迹

## 工具与模型分工

按项目方提供的分工，Gemini 负责架构与 Eval 协议对齐；Codex（GPT-6.2 Sol）开发 `creo_auditor.py`、`SKILL.md` 并执行实验组。GPT-6.2 Astra 裸跑提供旗舰模型强基线。

## 三次人工纠偏

1. **架构**　将操作面收敛到简化 Pro/PROGRAM 文本，移除对封闭 Creo 二进制内核的运行依赖。目标是在具备 Python 的环境中 5 秒内完成单例无头审计；本机六例各耗时 0.254–1.137 秒。
2. **评测视角**　把改参脚本扩展为微型 Engineering RLVR 环境：确定性校验消耗 0 个模型 Token，可信基准防止删特征、弱化约束刷分，人工 `APPROVE` 控制放行。
3. **评测协议**　固定赛车立柱、三题和评分器，覆盖常规改参、规范陷阱、物理极值。既有产物复测结果为 Sol + Creo-Guard **3/3 PASS**，Astra 裸跑 **2/3 PASS**。

## 文件索引

- [统一对话归档](AI_TRANSCRIPT.md) · Gemini 四轮架构对话与 Codex 三阶段开发、评测原始记录
- [策略与人工纠偏](01_strategy_human_steering.md) · 从改图需求到三层责任边界
- [开发与 Git 记录](02_dev_and_git_trajectory.md) · 阶段 1 提交与基准自检
- [Astra 对照组](03_eval_trajectories/baseline_astra_eval.md) · 三例原始输出与非法字段定位
- [Kimi K3.1 Pro 对照组](03_eval_trajectories/baseline_kimi_eval.md) · 严格隔离裸跑协议、三例原始 JSON 与 3/3 PASS 汇总
- [Sol 实验组](03_eval_trajectories/creo_guard_sol_trajectory.md) · 负向复现、最终输出、变更与审批条件
