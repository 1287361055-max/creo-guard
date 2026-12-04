"""Deterministic audit and binary reward for the Creo-Guard text dialect."""

import argparse
import ast
from dataclasses import dataclass, field
from decimal import Decimal
from graphlib import CycleError, TopologicalSorter
import json
import math
import operator
from pathlib import Path
import re


NAME = r"[A-Z][A-Z0-9_]*"
FEATURE_ID = r"[1-9][0-9]*"
REFERENCE = rf"(?:{NAME}|{FEATURE_ID})(?:[.:]{NAME})?"
NUMBER = r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:E[+-]?[0-9]+)?"
ARITHMETIC = {ast.Add: operator.add, ast.Sub: operator.sub,
              ast.Mult: operator.mul, ast.Div: operator.truediv,
              ast.UAdd: operator.pos, ast.USub: operator.neg}
COMPARE = {ast.Lt: operator.lt, ast.LtE: operator.le, ast.Gt: operator.gt,
           ast.GtE: operator.ge, ast.Eq: operator.eq, ast.NotEq: operator.ne}
ANCHORS = {"DATUM": "DTM_", "SKELETON": "SKEL_"}
UNSTABLE_TYPES = {"CHAMFER", "ROUND", "EDGE", "SOLID_EDGE", "ENTITY_EDGE"}
DESIGN_LIMITS = {"WALL_MIN"}


@dataclass
class Feature:
    id: str
    name: str
    kind: str
    parents: list


@dataclass
class Constraint:
    expression: ast.Compare
    text: str
    feature_id: str


@dataclass
class Program:
    inputs: dict = field(default_factory=dict)
    relations: dict = field(default_factory=dict)
    constraints: dict = field(default_factory=dict)
    features: dict = field(default_factory=dict)


def finite(value):
    if not math.isfinite(value):
        raise ValueError("数值必须有限")
    return value


def arithmetic(node, values):
    if isinstance(node, ast.Name) and re.fullmatch(NAME, node.id):
        return values[node.id]
    if isinstance(node, ast.Constant) and isinstance(node.value, Decimal):
        return node.value
    if isinstance(node, ast.UnaryOp) and type(node.op) in ARITHMETIC:
        return finite(ARITHMETIC[type(node.op)](arithmetic(node.operand, values)))
    if isinstance(node, ast.BinOp) and type(node.op) in ARITHMETIC:
        left = arithmetic(node.left, values)
        right = arithmetic(node.right, values)
        return finite(ARITHMETIC[type(node.op)](left, right))
    raise ValueError("仅支持数值、参数名和 + - * / 算术表达式")


def dependencies(node):
    return sorted({item.id for item in ast.walk(node) if isinstance(item, ast.Name)})


def expression(source, comparison=False):
    node = ast.parse(source, mode="eval").body
    values = dict.fromkeys(dependencies(node), 1.0)
    terms = [node]
    if comparison:
        if (not isinstance(node, ast.Compare) or len(node.ops) != 1
                or type(node.ops[0]) not in COMPARE):
            raise ValueError("ASSERT 必须包含一个数值比较")
        terms = [node.left, node.comparators[0]]
    # 检查全部语法节点，数值计算留给压测阶段。
    for term in terms:
        for item in ast.walk(term):
            if isinstance(item, (ast.BinOp, ast.UnaryOp)):
                if type(item.op) not in ARITHMETIC:
                    raise ValueError("不支持的算术运算符")
            elif not isinstance(item, (ast.Load, *ARITHMETIC)):
                if not isinstance(item, (ast.Name, ast.Constant)):
                    raise ValueError("不支持的表达式语法")
                if isinstance(item, ast.Constant) and type(item.value) in (int, float):
                    literal = ast.get_source_segment(source, item)
                    item.value = finite(Decimal(item.value if type(item.value) is int else literal))
                arithmetic(item, values)
    return node


def parse(path):
    program = Program()
    section = None
    seen = set()
    fields = {}
    feature_ids = set()
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    patterns = {"ID": FEATURE_ID, "NAME": NAME, "TYPE": NAME,
                "PARENTS": rf"{REFERENCE}(?:\s*,\s*{REFERENCE})*"}
    for line_no, raw in enumerate(lines, 1):
        line = re.split(r"!(?!=)", raw, maxsplit=1)[0].strip().upper()
        if not line:
            continue
        try:
            if section is None:
                if line not in {"INPUT", "RELATIONS", "ADD FEATURE"}:
                    raise ValueError("需要 INPUT、RELATIONS 或 ADD FEATURE")
                if line != "ADD FEATURE" and line in seen:
                    raise ValueError(f"重复区块 {line}")
                section = line
                seen.add(line)
                fields = {}
                continue
            if line == f"END {section}":
                if section == "ADD FEATURE":
                    if fields.keys() != patterns.keys():
                        raise ValueError("特征必须包含 ID、NAME、TYPE、PARENTS")
                    name = fields["NAME"]
                    feature_id = fields["ID"]
                    if name in program.features or feature_id in feature_ids:
                        raise ValueError(f"重复特征 NAME 或 ID ({name}, {feature_id})")
                    parents = fields["PARENTS"]
                    parents = [] if parents == "NONE" else [p.strip() for p in parents.split(",")]
                    if "NONE" in parents or len(set(parents)) != len(parents):
                        raise ValueError("NONE 必须单独使用，PARENTS 不得重复")
                    program.features[name] = Feature(feature_id, name, fields["TYPE"], parents)
                    feature_ids.add(feature_id)
                section = None
                continue
            if section == "RELATIONS" and line.startswith("ASSERT "):
                match = re.fullmatch(rf"ASSERT\s+({NAME})(?:\s+@({FEATURE_ID}))?\s*:\s*(.+)", line)
                if not match:
                    raise ValueError("需要 ASSERT 名称 [@特征ID]: 比较表达式")
                name, feature_id, source = match.groups()
                if name in program.constraints:
                    raise ValueError(f"重复约束 {name}")
                program.constraints[name] = Constraint(expression(source, True), source, feature_id)
                continue
            key, separator, source = line.partition("=")
            key, source = key.strip(), source.strip()
            if not separator or not source or not re.fullmatch(NAME, key):
                raise ValueError("需要 名称 = 值")
            if section == "ADD FEATURE":
                if key not in patterns or key in fields or not re.fullmatch(patterns[key], source):
                    raise ValueError(f"未知、重复或格式错误的特征字段 {key}")
                fields[key] = source
            elif key in program.inputs or key in program.relations:
                raise ValueError(f"重复参数 {key}")
            elif section == "INPUT":
                if not re.fullmatch(NUMBER, source):
                    raise ValueError(f"INPUT {key} 必须是数值字面量")
                program.inputs[key] = finite(Decimal(source))
            else:
                program.relations[key] = expression(source)
        except (SyntaxError, ValueError, ArithmeticError) as error:
            raise ValueError(f"{path.name}:{line_no} {error}") from None
    if section or seen != {"INPUT", "RELATIONS", "ADD FEATURE"} or not program.inputs:
        raise ValueError(f"{path.name} 缺少完整的 INPUT、RELATIONS 或 ADD FEATURE")
    return program


def topological_order(graph):
    sorter = TopologicalSorter(graph)
    cycle = []
    try:
        sorter.prepare()
    except CycleError as error:
        cycle = error.args[1]
    order = []
    while sorter.is_active():
        ready = sorter.get_ready()
        order.extend(ready)
        sorter.done(*ready)
    return order, cycle


def feature_graph(program, report):
    features = program.features
    by_id = {feature.id: feature.name for feature in features.values()}
    graph = {}
    for name, feature in features.items():
        graph[name] = []
        anchored = False
        anchor_prefix = ANCHORS.get(feature.kind)
        if anchor_prefix and not name.startswith(anchor_prefix):
            report("INVALID_ANCHOR_NAME", f"{name} 必须使用 {anchor_prefix} 前缀",
                   "按基准或骨架类型命名", feature_id=feature.id)
        for reference in feature.parents:
            token = re.split(r"[.:]", reference, maxsplit=1)[0]
            parent_name = by_id.get(token, token)
            parent = features.get(parent_name)
            qualified = token != reference
            graph[name].append(parent_name if parent or not qualified else reference)
            if qualified or (parent and parent.kind in UNSTABLE_TYPES):
                report("UNSTABLE_PARENT", f"{name} 引用了 {reference}",
                       "改用稳定的基准或骨架引用", feature_id=feature.id)
            elif parent is None:
                report("UNKNOWN_PARENT", f"{name} 的父项 {reference} 未定义",
                       "使用已声明特征的 ID 或 NAME", feature_id=feature.id)
            elif parent.kind in ANCHORS and parent.name.startswith(ANCHORS[parent.kind]):
                anchored = True
        if not anchor_prefix and not anchored:
            report("MISSING_ANCHOR", f"{name} 没有直接引用稳定基准或骨架",
                   "在 PARENTS 中加入 DTM_* 基准或 SKEL_* 骨架", feature_id=feature.id)
    _, cycle = topological_order(graph)
    if cycle:
        report("FEATURE_CYCLE", " → ".join(cycle), "移除循环路径上的父引用",
               feature_id=features[cycle[0]].id,
               feature_ids=[features[name].id for name in cycle[:-1]])
    return graph


def check_baseline(program, baseline, report):
    by_id = {feature.id: feature for feature in program.features.values()}
    for name, feature in baseline.features.items():
        candidate = by_id.get(feature.id)
        if candidate is None or (candidate.name, candidate.kind) != (name, feature.kind):
            report("BASELINE_FEATURE_CHANGED", f"基准特征 {name} ({feature.kind}) 缺失或被替换",
                   "恢复原有 ID、NAME 与 TYPE", feature_id=feature.id)
    for name in sorted(baseline.inputs.keys() - program.inputs.keys()):
        report("BASELINE_INPUT_MISSING", f"基准输入 {name} 缺失",
               "将该尺寸保留在 INPUT 中", parameter=name)
    if "WALL_MIN" in program.inputs and program.inputs["WALL_MIN"] < baseline.inputs.get("WALL_MIN", 0):
        report("BASELINE_WALL_MIN_REDUCED", "WALL_MIN 低于基准设计要求",
               "恢复基准最小壁厚或提高要求", parameter="WALL_MIN")
    for name, constraint in baseline.constraints.items():
        candidate = program.constraints.get(name)
        if (candidate is None or candidate.feature_id != constraint.feature_id
                or ast.dump(candidate.expression) != ast.dump(constraint.expression)):
            report("BASELINE_CONSTRAINT_CHANGED", f"基准约束 {name} 缺失或被改写",
                   "恢复原约束与关联特征", feature_id=constraint.feature_id, constraint=name)
        # 同时保护基准约束间接依赖的关系式，避免改写中间值绕过断言。
        pending = dependencies(constraint.expression)
        visited = set()
        while pending:
            parameter = pending.pop()
            original = baseline.relations.get(parameter)
            if original is None or parameter in visited:
                continue
            visited.add(parameter)
            current = program.relations.get(parameter)
            if current is None or ast.dump(current) != ast.dump(original):
                report("BASELINE_RELATION_CHANGED", f"基准约束 {name} 依赖的 {parameter} 被改写",
                       "恢复基准约束依赖的关系式", feature_id=constraint.feature_id,
                       constraint=name, parameter=parameter)
            pending.extend(dependencies(original))


def check_relations(program, report):
    graph = {name: [] for name in program.inputs}
    graph.update({name: dependencies(node) for name, node in program.relations.items()})
    feature_ids = {feature.id for feature in program.features.values()}
    for name, constraint in program.constraints.items():
        graph[f"ASSERT {name}"] = dependencies(constraint.expression)
        if constraint.feature_id and constraint.feature_id not in feature_ids:
            report("UNKNOWN_ASSERT_FEATURE", f"约束 {name} 关联了未定义的特征",
                   "恢复约束关联的特征 ID", feature_id=constraint.feature_id, constraint=name)
    for name, refs in graph.items():
        for missing in refs:
            if missing not in graph:
                report("UNKNOWN_PARAMETER", f"{name} 引用了未定义参数 {missing}",
                       "补充 INPUT 或 RELATIONS 定义", parameter=missing, expression_name=name)
    order, cycle = topological_order(graph)
    if cycle:
        report("RELATION_CYCLE", " → ".join(cycle), "移除循环路径上的参数依赖",
               parameters=cycle[:-1])
    for name, value in program.inputs.items():
        if value <= 0:
            report("NONPOSITIVE_INPUT", f"{name} = {value:g}", "将输入尺寸设为正数", parameter=name)
    scenarios = [("NOMINAL", {})]
    for name, value in program.inputs.items():
        if name not in DESIGN_LIMITS and value > 0:
            scenarios.extend([(f"{name} -20%", {name: value * Decimal("0.8")}),
                              (f"{name} +20%", {name: value * Decimal("1.2")})])
    for scenario, changes in scenarios:
        values = {**program.inputs, **changes}
        for name, value in changes.items():
            if not math.isfinite(value) or value <= 0:
                report("INVALID_STRESS_INPUT", f"{name} 的压测值超出正有限数值范围",
                       "将输入尺寸恢复到有效范围", parameter=name, scenario=scenario)
                del values[name]
        for name in order:
            if name not in program.relations or any(ref not in values for ref in graph[name]):
                continue
            try:
                values[name] = arithmetic(program.relations[name], values)
            except (ArithmeticError, ValueError, RecursionError) as error:
                report("RELATION_EVALUATION_ERROR", f"{name}: {error}",
                       "修复压测场景下的算术表达式", parameter=name, scenario=scenario)
        for name, constraint in program.constraints.items():
            if any(ref not in values for ref in graph[f"ASSERT {name}"]):
                continue
            node = constraint.expression
            details = {"feature_id": constraint.feature_id, "constraint": name,
                       "scenario": scenario}
            try:
                left = arithmetic(node.left, values)
                right = arithmetic(node.comparators[0], values)
            except (ArithmeticError, ValueError, RecursionError) as error:
                report("CONSTRAINT_EVALUATION_ERROR", str(error),
                       "修复压测场景下的约束表达式", **details)
                continue
            if not COMPARE[type(node.ops[0])](left, right):
                report("CONSTRAINT_FAILED", f"{constraint.text}（左侧 {left:.12g}，右侧 {right:.12g}）",
                       "调整相关输入尺寸，使该约束在此场景成立", **details)
    return graph


def write_mermaid(path, features, relations, definitions):
    lines = ["flowchart TD"]
    for prefix, title, graph in [("F", "FEATURES", features), ("R", "RELATIONS", relations)]:
        nodes = dict.fromkeys([*graph, *(ref for refs in graph.values() for ref in refs)])
        ids = {name: f"{prefix}{index}" for index, name in enumerate(nodes)}
        lines.append(f"    subgraph {title}")
        for name, node_id in ids.items():
            label = name
            if prefix == "F" and name in definitions:
                feature = definitions[name]
                label = f"{feature.id} {name} ({feature.kind})"
            if name not in graph:
                label += " (unresolved)"
            lines.append(f'        {node_id}["{label}"]')
        for child, refs in graph.items():
            lines.extend(f"        {ids[parent]} --> {ids[child]}" for parent in refs)
        lines.append("    end")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", type=Path)
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--dag-out", type=Path, required=True)
    args = parser.parse_args()
    violations = []

    def report(code, reason, suggestion, feature_id=None, **details):
        violations.append({"code": code, "feature_id": feature_id, "reason": reason,
                           "suggestion": suggestion, **details})

    programs = {}
    for role, path in [("target", args.target), ("baseline", args.baseline)]:
        try:
            programs[role] = parse(path)
            if role == "baseline" and not programs[role].constraints:
                del programs[role]
                raise ValueError("基准文件至少需要一条 ASSERT 约束")
        except (OSError, ValueError, RecursionError) as error:
            report("INVALID_PROGRAM", str(error), "检查文件路径、编码和 Creo-Guard 语法", file_role=role)
    if "target" in programs:
        program = programs["target"]
        features = feature_graph(program, report)
        baseline = programs.get("baseline")
        if baseline is not None:
            check_baseline(program, baseline, report)
        relations = check_relations(program, report)
        try:
            for source in (args.target, args.baseline):
                if (args.dag_out.resolve() == source.resolve()
                        or args.dag_out.exists() and source.exists() and args.dag_out.samefile(source)):
                    raise ValueError("DAG 输出路径与输入文件冲突")
            write_mermaid(args.dag_out, features, relations, program.features)
        except (OSError, ValueError, RuntimeError) as error:
            report("DAG_OUTPUT_ERROR", str(error), "使用可写且独立的 .mmd 输出路径")
    passed = not violations
    print(json.dumps({"status": "PASS" if passed else "FAIL",
                      "reward_score": float(passed), "violations": violations}))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
