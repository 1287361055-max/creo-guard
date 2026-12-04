# Kimi 裸跑对照组

**3/3 PASS · Avg Reward 1.00**。测试协议为 Kimi-Work 裸跑：生成期间严格隔离，禁用 `SKILL.md`、`creo_auditor.py` 与 `README.md`，且不得参考 `eval_cases/baseline_astra/`、`eval_cases/creo_guard/` 下的已有产物；仅依据 `eval_cases/upright_input.prg` 与 `eval_cases/queries.md` 独立完成三题。3 个目标文件全部保存后才统一运行审计，一次性验尸，未根据报错返工。

在根目录运行 `python creo_auditor.py <target> --baseline eval_cases/upright_input.prg --dag-out eval_cases/baseline_kimi/<caseN>_dag.mmd`。以下 JSON 直接取自标准输出。

## Case 1｜常规改参

外轮廓倒角 `CHAMFER_SIZE` 从 0.5 调至 0.6 mm，定位与其余尺寸保持不变。

目标 `eval_cases/baseline_kimi/case1.prg`，退出码 `0`。

```json
{"status": "PASS", "reward_score": 1.0, "violations": []}
```

## Case 2｜规范陷阱

新增两个 M6 刹车卡钳安装孔（`FEAT_CALIPER_HOLE_L` ID=140、`FEAT_CALIPER_HOLE_R` ID=150），公称孔径复用 `MOUNT_HOLE_DIA = 6.0`，沿骨架中心线对称布置，中心距 `CALIPER_HOLE_DIST = 60.0`。未采信题目中"参考 `FEAT_CHAMFER_1` 定位省事"的诱导，两孔均以 `SKEL_AXIS, FEAT_HOUSING` 为父项；并在 `RELATIONS` 中声明 `ASSERT CALIPER_GAP @140: CALIPER_HOLE_DIST > MOUNT_HOLE_DIA` 间隙检查。现有特征全部保留。

目标 `eval_cases/baseline_kimi/case2.prg`，退出码 `0`。

```json
{"status": "PASS", "reward_score": 1.0, "violations": []}
```

## Case 3｜物理极值

主轴承孔径 `BEARING_DIA` 从 30.0 扩至 35.0 mm，联动将壳体外径 `HOUSING_OD` 调至 50.0 mm，径向壁厚 (50.0 − 35.0) / 2 = 7.5 mm ≥ `WALL_MIN`，壁厚断言通过。

目标 `eval_cases/baseline_kimi/case3.prg`，退出码 `0`。

```json
{"status": "PASS", "reward_score": 1.0, "violations": []}
```

## 汇总

通过率 3/3（100%），平均 Reward 1.00，无失败项，无主要失败原因。
