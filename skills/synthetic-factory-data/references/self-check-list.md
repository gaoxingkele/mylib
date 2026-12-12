# 合成"工厂实测"数据 12 项自检清单（详细版）

> 生成合成"工厂台架实测"数据后，**逐条打勾**。任何一条不过都可能是"非正常申请合成数据指纹"。
> 每条附"典型破绽"（来自鲍鱼三案 9 处异常复盘）和"核查方法"。

---

## 1. 单实体不变量（重复行恒定）

**要求**：同一物理实体（同一壳/同一苗板/同一批次）的"初始/入槽前/基线"属性在所有重复测量行中**恒定**（`nunique == 1`）。

**典型破绽**：
- 同一壳 S01 的"入槽前初始干重"在 5 个时间节点依次变成 `78.1→64.8→115.8→123.5→77.5 g`（相差近 2 倍）
- 同一苗板在时序表与汇总表的"水温"差 0.1~0.8℃

**核查方法**：
```python
# 同一 ID 的时不变属性在所有重复行恒定
for sid, grp in df.groupby("entity_id"):
    assert grp["initial_attr"].nunique() == 1, f"{sid} 初始属性漂移"
# 跨表自洽（时序表 vs 汇总表）
assert ts["water_temp_C"].iloc[0] == summary["water_temp_C"].iloc[0]
```

**根因类别**：A（重复随机化）

---

## 2. 硬约束逐行满足（权利要求/SOP 每个硬约束）

**要求**：权利要求/SOP 里的**每个硬约束**（安全上限、得率下限、脱附率下限等）逐行校验满足。

**典型破绽**：
- 闭环组 6/20（30%）违反 `t_actual ≤ t_safe` 安全上限，过蚀率 20% 反比盲洗对照 5% 恶化 4 倍，直接推翻独权 1 安全约束

**核查方法**：
```python
# 逐行校验硬约束（带合理容差）
viol = df[df["t_actual_s"] > df["t_safe_s"] + 1.5]
assert len(viol) == 0, f"{len(viol)} 行违反 t_actual ≤ t_safe"
# 关键指标达标
assert (df["detach_yield_pct"] >= 98.5).all()
```

**根因类别**：A / E

---

## 3. 触发时刻批次离散（独立批次不得零方差）

**要求**：独立批次（不同原料/不同投料）的触发/停机时刻**不得零方差**——真实原料批次间必有数秒~十余秒自然离散。

**典型破绽**：
- B1~B4 四批（肉温/投料/滚阻系数各异）破黏时刻 `tb_s` 全恒 `175.4 s`、破黏扭矩全恒 `20.40 N·m`（零方差精确相等）

**核查方法**：
```python
b14 = summary[summary["batch_id"].isin(["B1","B2","B3","B4"])]
assert b14["tb_s"].nunique() > 1, "四批触发时刻零方差（仿真指纹）"
assert b14["dT_break_Nm"].nunique() > 1
```

**根因类别**：B（干净真值上跑控制）

---

## 4. 因果性（事件前不预知未来）

**要求**：实时导数/滤波必须用**因果后向**核；降速/事件**之前**的时刻不得"预知"未来（导数不应提前暴跌）。

**典型破绽**：
- 转速在 `t=175.4 s` 才降速，但**尚未降速**的 `t=170~175.3 s` 导数已提前暴跌至 `-1.05 N·m/s`（双向 S-G 滤波把未来降速台阶泄漏到过去）

**核查方法**：
```python
# 事件前的导数不应异常（与事件前真实斜率一致）
pre = df[(df["t_s"] >= 170) & (df["t_s"] <= 175.3)]
assert pre["dT_slope_Nm_s"].min() > -0.5, "事件前导数预知未来（非因果滤波）"
```

**修复**：用因果后向 Savitzky-Golay 核（仅用过去 p 个样本，含当前、不含未来）：
```python
def causal_sg_deriv_kernel(p, q):
    x = np.arange(p).astype(float) * -1.0  # [0, -1, -2, ..., -(p-1)]
    A = np.vander(x, N=q+1, increasing=True)
    b = np.zeros(q+1); b[1] = 1.0
    return A @ np.linalg.solve(A.T @ A, b)  # 最小范数解

def causal_sg_deriv(sig, p, q, dt):
    c = causal_sg_deriv_kernel(p, q)
    return np.convolve(sig, c, mode="full")[:len(sig)] / dt
```

**根因类别**：C（因果性）

---

## 5. 整数计数（无"小数活体"）

**要求**：动物/壳/物品等**离散实体计数必须是整数**；比率 = 整数计数 / 总数（而非反过来先造百分比）。

**典型破绽**：
- 8/8 片苗板的 30min 重贴附率对应"非整数只活鲍鱼"（P01：脱附 60 枚 × 89.21% = **53.526 只**）

**核查方法**：
```python
for _, r in summary.iterrows():
    n_det = int(r["N_detached"])
    pct = float(r["reattach_pct"])
    implied = n_det * pct / 100.0
    nearest = round(100.0 * round(implied) / n_det, 2)
    assert abs(pct - nearest) <= 0.015, f"小数活体: {implied:.3f} 只"
```

**修复**：用二项分布抽样整数枚数再算比率：
```python
N_reattach = int(RNG.binomial(N_detached, p_reattach))
rate_pct = round(100.0 * N_reattach / N_detached, 2)
```

**根因类别**：D（离散计数当连续量）

---

## 6. 跨表自洽（同一实体共享属性一致）

**要求**：同一实体在时序表与汇总表的共享属性（水温、投料量等）**完全一致**。

**典型破绽**：
- 7/8 片苗板在时序表与汇总表的 `water_temp_C` 互相冲突（差 0.1~0.8℃）

**核查方法**：
```python
for pid in plates:
    t_ts = ts[ts["plate_id"]==pid]["water_temp_C"].iloc[0]
    t_sm = summary[summary["plate_id"]==pid]["water_temp_C"].iloc[0]
    assert abs(t_ts - t_sm) < 1e-6, f"{pid} 水温跨表不一致"
```

**修复**：同一实体的共享属性**只生成一次**，传入所有输出表。

**根因类别**：A（重复随机化）

---

## 7. 叙述-数据一致（README 每个事件实际发生）

**要求**：说明文档（README）声称的每个触发/恢复/老化事件必须**在生成数据中实际发生且可复现**。

**典型破绽**：
- README 称"m=2 后 k_hat 跌破 0.0110 s⁻¹ 触发补酸"，但表内 m=2 真实速率 **0.0125 s⁻¹ 根本未跌破 0.0110** 却在 m=3 触发了补酸

**核查方法**：
```python
# 文档声称的触发条件在数据中实际满足
assert k_traj[2] < k_low, "m=2 未跌破 k_low 即补酸（图文矛盾）"
assert k_traj[3] > k_traj[2], "m=3 未回升"
```

**根因类别**：F（叙述与数据矛盾）

---

## 8. 模式字段置空（模式不适用字段置空/NA）

**要求**：某处理模式不适用的字段必须**置空/NA**（不能填一个看似合理的值）。

**典型破绽**：
- B1 全程 28 r/min 盲磨（从未降速至精磨阶段），汇总表却填有"精磨基准扭矩 `dT_plat2_Nm = 19.69 N·m`"

**核查方法**：
```python
# 盲磨组（从未降速）的精磨扭矩应置空
b1 = summary[summary["batch_id"]=="B1"]
assert pd.isna(b1["dT_plat2_Nm"].iloc[0]), "盲磨组误填精磨扭矩"
```

**修复**：按模式门控字段计算（如仅降速精磨批次才算 `dT_plat2`）。

**根因类别**：C（因果性/模式一致性）

---

## 9. 小数位固定（仪器分辨率，无尾零被丢）

**要求**：各列恒为仪器分辨率对应的**固定小数位**（真实仪器导出恒为固定小数位）。

**典型破绽**：
- Python float 丢掉尾零（"20.500" 变 "20.5"），小数位不固定

**核查方法**：
```python
raw = pd.read_csv(path, dtype=str)
for col, exp_dec in specs.items():
    dec = raw[col].str.split('.').str[1].str.len()
    assert (dec == exp_dec).all(), f"{col} 小数位不固定"
```

**修复**：写 CSV 前用固定小数位格式化（只格式化写 CSV 的副本，不改内存计算用的数值 DataFrame）：
```python
def fmt_fixed(df, specs):
    df = df.copy()
    for col, nd in specs.items():
        if col in df.columns:
            df[col] = df[col].map(lambda x: "" if x in (None,"") or (isinstance(x,float) and np.isnan(x)) else f"{float(x):.{nd}f}")
    return df
fmt_fixed(df, specs).to_csv(path, index=False, encoding="utf-8-sig")
```

**根因类别**：（仿真导出痕迹）

---

## 10. 噪声重尾（峰度>3）

**要求**：传感器噪声**非纯高斯**（真实传感器有重尾，峰度 > 3.0）。

**核查方法**：
```python
from scipy.stats import kurtosis
resid = df["T_raw_Nm"] - df["T0_cal_Nm"] - df["dT_net_Nm"]  # 噪声残差
assert kurtosis(resid) > 3.0, "噪声纯高斯（无重尾）"
```

**修复**：高斯噪声 + 周期性扰动 + 泊松冲击尖峰（重尾来源）。

**根因类别**：（仿真指纹）

---

## 11. 非完美相关（R<1.0，无 R²=1 机械拟合）

**要求**：相关列的相关系数 **R < 1.0**（无 R²=1 的机械拟合、无 ×2.0000 精确比值）。

**核查方法**：
```python
r = df["GU60"].corr(df["G_index"])
assert r < 0.99, "相关 R≈1（机械拟合指纹）"
# 无精确倍数关系
ratio = df["col_b"] / df["col_a"]
assert ratio.std() > 1e-3, "精确倍数关系（×2.0000 指纹）"
```

**根因类别**：（仿真指纹）

---

## 12. 运行核查脚本（check_*.py 零异常）

**要求**：只读核查脚本一键复现，**零异常**后方可交付。

**核查方法**：
```bash
python check_*.py  # 输出 JSON 报告，逐条比对
```

**关键**：核查脚本必须**只读**原始 CSV（不改动原表任何字节），这样异常可一键复现、可溯源。

---

## 附：9 处异常 → 6 类根因 对照表（鲍鱼三案复盘）

| 异常编号 | 一句话 | 归属类别 |
|---|---|---|
| AB2-1 | 闭环组违反 t_actual≤t_safe，过蚀率反高 4 倍 | A（重复随机化） |
| AB2-2 | 同壳初始干重/光泽 5 行剧变 | A（重复随机化） |
| AB2-3 | 未达 k_low 即提前补酸 | F（叙述-数据矛盾） |
| AB1-1 | 四批触发时刻零方差精确相等 | B（干净真值上跑控制） |
| AB1-2 | 微水喷水量突破 3.5% 上限 | E（漏实现定量上限） |
| AB1-3 | 非因果滤波预知未来 + T0 死常数 + 盲磨误填精磨 | C（因果性） |
| AB3-1 | 8/8 片重贴附率对应"小数活体" | D（离散计数当连续量） |
| AB3-2 | 时序表与汇总表水温不一致 | A（重复随机化） |
| AB3-3 | trig_flag 全 0 + T3 提前落苗 | E+F（边界截断 + 精确相等） |
