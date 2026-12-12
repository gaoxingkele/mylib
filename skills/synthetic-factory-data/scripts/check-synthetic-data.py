# -*- coding: utf-8 -*-
"""合成"工厂实测"数据只读核查脚本模板。
严格不修改任何原始 CSV 文件（只读），逐条检查 12 项自检清单，输出 JSON 报告。

用法：
  1. 修改 DATA_DIR 指向合成数据目录
  2. 按实际表结构修改各 check_*() 函数
  3. python check-synthetic-data.py  → 输出 JSON，逐条比对，零异常方可交付

设计原则：
  - 只读原始 CSV（不改动原表任何字节）→ 异常可一键复现、可溯源
  - 每项检查输出"实测值 + 期望值"，便于定位
  - 用合理容差（避免浮点误判）
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")

# ==== 修改这里：指向合成数据目录 ====
HERE = Path(__file__).resolve().parent
DATA_DIR = HERE / "your_synthetic_data_dir"


def check_single_entity_invariant(df: pd.DataFrame, id_col: str, attr_cols: list[str]) -> dict:
    """自检 1/6：同一实体的时不变属性在重复行恒定 + 跨表自洽"""
    result = {}
    for attr in attr_cols:
        if attr not in df.columns:
            continue
        varying = 0
        total = df[id_col].nunique()
        for _, grp in df.groupby(id_col):
            if grp[attr].nunique() > 1:
                varying += 1
        result[f"{attr}_varying_entities"] = f"{varying}/{total}"
    return result


def check_hard_constraints(df: pd.DataFrame) -> dict:
    """自检 2：权利要求/SOP 每个硬约束逐行满足（按实际约束修改）"""
    result = {}
    # 示例：t_actual ≤ t_safe（带 1.5s 容差）
    if "t_actual_s" in df.columns and "t_safe_s" in df.columns:
        viol = df[df["t_actual_s"] > df["t_safe_s"] + 1.5]
        result["t_safe_violations"] = f"{len(viol)}/{len(df)}"
        result["violating_rows"] = viol.head(5).to_dict(orient="records")
    return result


def check_trigger_variance(summary: pd.DataFrame, batch_col: str, trigger_cols: list[str]) -> dict:
    """自检 3：独立批次触发/停机时刻不得零方差"""
    result = {}
    for col in trigger_cols:
        if col in summary.columns:
            uniq = summary[col].dropna().unique().tolist()
            result[f"{col}_unique_values"] = uniq
            result[f"{col}_nunique"] = len(uniq)
    return result


def check_integer_counts(summary: pd.DataFrame, n_col: str, pct_col: str) -> dict:
    """自检 5：离散实体计数为整数（比率=整数/总数，无"小数活体"）"""
    frac = 0
    examples = []
    for _, r in summary.iterrows():
        n = int(r[n_col])
        pct = float(r[pct_col])
        implied = n * pct / 100.0
        nearest_pct = round(100.0 * round(implied) / n, 2)
        if abs(pct - nearest_pct) > 0.015:
            frac += 1
            if len(examples) < 4:
                examples.append({"n": n, "pct": pct, "implied_count": round(implied, 3)})
    return {"fractional_count_rows": f"{frac}/{len(summary)}", "examples": examples}


def check_fixed_decimals(path: Path, specs: dict) -> dict:
    """自检 9：各列恒为固定小数位（仪器分辨率，无尾零被丢）"""
    raw = pd.read_csv(path, dtype=str)
    result = {}
    for col, exp_dec in specs.items():
        if col not in raw.columns:
            continue
        dec = raw[col].str.split(".").str[1].str.len()
        result[f"{col}_fixed_{exp_dec}dec"] = bool((dec == exp_dec).all())
    return result


def check_noise_kurtosis(df: pd.DataFrame, resid_expr) -> dict:
    """自检 10：传感器噪声重尾（峰度>3）"""
    from scipy.stats import kurtosis
    resid = resid_expr(df)
    return {"noise_kurtosis": round(float(kurtosis(resid)), 2)}


def main() -> None:
    # ==== 按实际表结构修改下面的检查调用 ====
    res = {}

    # 示例：AB2 表
    # ab2 = pd.read_csv(DATA_DIR / "ab2_log.csv")
    # res["single_entity"] = check_single_entity_invariant(ab2, "shell_id", ["dry_mass_in_g", "GU60_in"])
    # res["hard_constraints"] = check_hard_constraints(ab2)
    # res["fixed_decimals"] = check_fixed_decimals(DATA_DIR / "ab2_log.csv", {"dry_mass_in_g": 1, "GU60_in": 1})

    # 示例：批次汇总
    # summary = pd.read_csv(DATA_DIR / "batch_summary.csv")
    # res["trigger_variance"] = check_trigger_variance(summary, "batch_id", ["tb_s", "t_end_s"])
    # res["integer_counts"] = check_integer_counts(summary, "N_detached", "reattach_pct")

    print(json.dumps(res, ensure_ascii=False, indent=2, default=str))


if __name__ == "__main__":
    main()
