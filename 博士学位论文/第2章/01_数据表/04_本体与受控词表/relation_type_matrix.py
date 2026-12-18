# -*- coding: utf-8 -*-
"""relation_type_matrix.py — 关系谓词–端点类型义域矩阵（唯一定义源）。

由 validate_relations_v82.py / dryrun_validate_full_v82.py / spotcheck_dryrun_v82.py 共用，
避免多份矩阵漂移。

放宽依据（2026-12-16 全量干跑抽查）：
- MEASURED_BY_METRIC：成本、压强阈值等指标在 P1 里常标为 IND（tgt=IND 曾误杀 827 条），故加 IND
- EVALUATES_STRATEGY / TESTS_STRATEGY：评估/测试对象可以是设施、系统、模型、情景区，
  不只是 STR，故放宽为多类型
- MITIGATES_PHASE：本体 32 键无"韧性阶段"节点类型（resilience_phase 只是 P3 属性键），
  该谓词当前不存在合法论元，故整体不校验（放行），留待本体扩展后再启用
"""

# (允许的 source 类型集合 | None=不限, 允许的 target 类型集合 | None=不限)
MATRIX = {
    "MODELS_FACILITY":     ({"MTH"}, {"FAC", "SYS"}),
    "AFFECTS_FACILITY":    ({"DIS", "THY", "FAC", "IMP", "SRC", "CAS"}, {"FAC"}),
    "TARGETS_FACILITY":    ({"DIS", "THY", "CAS"}, {"FAC"}),
    "SUPPLIES_OR_AFFECTS": ({"FAC", "SYS", "SRC", "IND"}, {"FAC", "SYS", "IND"}),
    "MITIGATES_PHASE":     (None, None),
    "OBSERVES_CASCADE":    ({"CAS", "MTH"}, {"CAS", "DIS", "FAC", "SYS"}),
    "USES_BENCHMARK":      ({"MTH", "CAS"}, None),
    "HAS_SOURCE_NODE":     ({"CAS", "DIS", "FAC", "SYS"}, {"FAC", "SYS", "DIS", "SRC"}),
    "HAS_TARGET_NODE":     ({"CAS", "DIS", "FAC", "SYS"}, {"FAC", "SYS", "DIS"}),
    "MEASURED_BY_METRIC":  ({"SYS", "FAC", "STR", "MTH", "IND"}, {"MTH", "IMP", "IND"}),
    "DERIVED_FROM":        (None, {"SRC", "MTH", "CAS", "SYS", "FAC", "IND"}),
    "GROUNDED_IN_THEORY":  ({"MTH", "STR", "SYS"}, {"THY", "MTH", "IMP"}),
    "PROPAGATES_TO":       ({"FAC", "SYS", "DIS"}, {"FAC", "SYS", "DIS"}),
    "CAUSES_FAILURE_MODE": ({"DIS", "THY", "FAC", "SYS"}, {"DIS", "FAC"}),
    "MODEL_COUPLED_WITH":  ({"MTH"}, {"MTH"}),
    "IMPLEMENTS_MODEL":    ({"MTH", "SYS", "CAS"}, {"MTH"}),
    "APPLIES_MODEL":       ({"MTH", "CAS", "SYS"}, {"MTH"}),
    "USES_MODEL_APP":      ({"CAS", "MTH", "SYS"}, {"MTH", "CAS"}),
    "EVALUATES_STRATEGY":  ({"CAS", "MTH"}, {"STR", "FAC", "SYS", "MTH", "IND"}),
    "TESTS_STRATEGY":      ({"CAS", "MTH"}, {"STR", "FAC", "SYS", "MTH", "DIS", "CAS"}),
    "LOCATED_IN_REGION":   (None, None),
    "TRIGGERED_BY":        (None, None),
}
