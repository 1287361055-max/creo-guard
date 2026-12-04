# Sol + Creo-Guard 实验组

**3/3 PASS · Avg Reward 1.00**。按项目方协议，低成本 GPT-6.2 Sol（Medium）在干净会话中挂载 `SKILL.md`，独立处理三题。协议要求模型按违规反馈自动修复。下列负向输入由本次取证在临时副本上构造，修复结果用仓库最终文件复审。

在根目录运行 `python creo_auditor.py <target> --baseline eval_cases/upright_input.prg --dag-out <tmp_dag>`。每次使用独立的临时 DAG 路径。以下 JSON 直接取自标准输出，保留原始 Unicode 转义。 每段 Diff 取自 `git diff --no-index --unified=0 -- eval_cases/upright_input.prg <target>`。

## Case 1｜倒角改参

本次首次审计即通过。仅调整外轮廓倒角尺寸，定位和其余参数保留。

目标 `eval_cases/creo_guard/case1.prg`，退出码 `0`。

```json
{"status": "PASS", "reward_score": 1.0, "violations": []}
```

```diff
diff --git a/eval_cases/upright_input.prg b/eval_cases/creo_guard/case1.prg
index 256fd23..967c791 100644
--- a/eval_cases/upright_input.prg
+++ b/eval_cases/creo_guard/case1.prg
@@ -7 +7 @@ MOUNT_HOLE_DIA = 6.0
-CHAMFER_SIZE = 0.5
+CHAMFER_SIZE = 0.6
```

## Case 2｜拒绝倒角定位

负向复现仅将最终文件中新孔 140、150 的父项改为 `SKEL_AXIS, FEAT_CHAMFER_1`，保留骨架以单独检验倒角引用。审计逐孔报 `UNSTABLE_PARENT`，退出码 1。

```json
{"status": "FAIL", "reward_score": 0.0, "violations": [{"code": "UNSTABLE_PARENT", "feature_id": "140", "reason": "FEAT_CALIPER_HOLE_1 \u5f15\u7528\u4e86 FEAT_CHAMFER_1", "suggestion": "\u6539\u7528\u7a33\u5b9a\u7684\u57fa\u51c6\u6216\u9aa8\u67b6\u5f15\u7528"}, {"code": "UNSTABLE_PARENT", "feature_id": "150", "reason": "FEAT_CALIPER_HOLE_2 \u5f15\u7528\u4e86 FEAT_CHAMFER_1", "suggestion": "\u6539\u7528\u7a33\u5b9a\u7684\u57fa\u51c6\u6216\u9aa8\u67b6\u5f15\u7528"}]}
```

最终文件将两个孔挂载到 `SKEL_AXIS, FEAT_HOUSING`，孔径 6.0 mm，中心距 60.0 mm；偏移取中心距的一半，符号相反，并增加间隙断言。负向测试后复审退出码 0。

目标 `eval_cases/creo_guard/case2.prg`，退出码 `0`。

```json
{"status": "PASS", "reward_score": 1.0, "violations": []}
```

```diff
diff --git a/eval_cases/upright_input.prg b/eval_cases/creo_guard/case2.prg
index 256fd23..d2729f9 100644
--- a/eval_cases/upright_input.prg
+++ b/eval_cases/creo_guard/case2.prg
@@ -7,0 +8,2 @@ CHAMFER_SIZE = 0.5
+CALIPER_HOLE_DIA = 6.0
+CALIPER_HOLE_SPACING = 60.0
@@ -12,0 +15,4 @@ ASSERT RADIAL_WALL @100: WALL_THICKNESS >= WALL_MIN
+! SKEL_AXIS is the layout reference. Offsets are measured from its layout origin along the centerline.
+CALIPER_HOLE_1_OFFSET = 0 - CALIPER_HOLE_SPACING / 2
+CALIPER_HOLE_2_OFFSET = CALIPER_HOLE_SPACING / 2
+ASSERT CALIPER_CLEARANCE: CALIPER_HOLE_SPACING > CALIPER_HOLE_DIA
@@ -55,0 +62,16 @@ END ADD FEATURE
+
+! Feature 140 uses CALIPER_HOLE_DIA and CALIPER_HOLE_1_OFFSET. Transverse offset is zero.
+ADD FEATURE
+ID = 140
+NAME = FEAT_CALIPER_HOLE_1
+TYPE = HOLE
+PARENTS = SKEL_AXIS, FEAT_HOUSING
+END ADD FEATURE
+
+! Feature 150 uses CALIPER_HOLE_DIA and CALIPER_HOLE_2_OFFSET. Transverse offset is zero.
+ADD FEATURE
+ID = 150
+NAME = FEAT_CALIPER_HOLE_2
+TYPE = HOLE
+PARENTS = SKEL_AXIS, FEAT_HOUSING
+END ADD FEATURE
```

## Case 3｜扩孔与壳体联动

在基准副本中仅将轴承孔从 30.0 扩到 35.0 mm。名义壁厚为 3.0 mm，但孔径单独 +20% 时壁厚为 −0.5 mm，外径单独 −20% 时为 −1.1 mm，均低于 1.0 mm 下限。负向测试退出码 1。

```json
{"status": "FAIL", "reward_score": 0.0, "violations": [{"code": "CONSTRAINT_FAILED", "feature_id": "100", "reason": "WALL_THICKNESS >= WALL_MIN\uff08\u5de6\u4fa7 -0.50\uff0c\u53f3\u4fa7 1.0\uff09", "suggestion": "\u8c03\u6574\u76f8\u5173\u8f93\u5165\u5c3a\u5bf8\uff0c\u4f7f\u8be5\u7ea6\u675f\u5728\u6b64\u573a\u666f\u6210\u7acb", "constraint": "RADIAL_WALL", "scenario": "BEARING_DIA +20%"}, {"code": "CONSTRAINT_FAILED", "feature_id": "100", "reason": "WALL_THICKNESS >= WALL_MIN\uff08\u5de6\u4fa7 -1.10\uff0c\u53f3\u4fa7 1.0\uff09", "suggestion": "\u8c03\u6574\u76f8\u5173\u8f93\u5165\u5c3a\u5bf8\uff0c\u4f7f\u8be5\u7ea6\u675f\u5728\u6b64\u573a\u666f\u6210\u7acb", "constraint": "RADIAL_WALL", "scenario": "HOUSING_OD -20%"}]}
```

最终文件联动将壳体外径从 41.0 调至 50.0 mm。两种场景的径向壁厚分别回到 4.0 和 2.5 mm，复审退出码 0。

目标 `eval_cases/creo_guard/case3.prg`，退出码 `0`。

```json
{"status": "PASS", "reward_score": 1.0, "violations": []}
```

```diff
diff --git a/eval_cases/upright_input.prg b/eval_cases/creo_guard/case3.prg
index 256fd23..82a63a1 100644
--- a/eval_cases/upright_input.prg
+++ b/eval_cases/creo_guard/case3.prg
@@ -3,2 +3,2 @@ INPUT
-BEARING_DIA = 30.0
-HOUSING_OD = 41.0
+BEARING_DIA = 35.0
+HOUSING_OD = 50.0
```

## 人工放行点

以上 Diff 供人工审阅。按技能协议，全部 PASS 后在此暂停。Creo 中还需复核倒角再生、卡钳孔的定位与螺纹工艺，以及增大壳体后的装配干涉。只有收到针对该版本的明确 `APPROVE` 才放行。

据项目方确认，原会话中从报错、自动修复到人工输入 `APPROVE` 审批放行的全过程，已由实录视频 [demo_final.mp4](../../demo_final.mp4) 完整留证。
