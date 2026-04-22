# RC框架结构建模与分析（中国规范版）

本文档基于实际工程建模代码总结，提供符合中国抗震设计规范的RC框架完整建模流程。

---

## 一、建模流程概览

```
1. 模型初始化 → 2. 参数定义 → 3. 节点创建 → 4. 边界条件
       ↓              ↓              ↓              ↓
5. 材料定义 → 6. 几何变换 → 7. 单元创建 → 8. 质量定义
       ↓              ↓              ↓              ↓
9. 重力荷载 → 10. 重力分析 → 11. 模态分析 → 12. 反应谱分析
       ↓              ↓              ↓              ↓
13. 承载力计算 → 14. 构件验算 → 15. 结果汇总
```

---

## 二、参数定义模块

### 2.1 结构几何参数

```python
# 结构几何参数
num_stories = 4      # 楼层数
num_bays_x = 7       # X向跨数
story_height = 3.1   # 层高 (m)
bay_width = 7.43     # 跨度 (m)

# 计算派生参数
nodes_per_floor = num_bays_x + 1  # 每层节点数
total_nodes = (num_stories + 1) * nodes_per_floor  # 总节点数
```

### 2.2 材料参数（中国规范）

```python
# 混凝土参数 (C30)
concrete_elastic_modulus = 30.0e9   # 弹性模量 (Pa)
concrete_poisson = 0.2              # 泊松比
concrete_fc = 14.3e6                # 轴心抗压强度设计值 (Pa)
concrete_ft = 1.43e6                # 轴心抗拉强度设计值 (Pa)
concrete_density = 2500             # 密度 (kg/m³)

# 钢筋参数 (HRB400)
steel_elastic_modulus = 200.0e9     # 弹性模量 (Pa)
steel_yield_strength = 360.0e6      # 屈服强度设计值 (Pa)
```

### 2.3 截面参数

```python
# 梁截面参数
beam_section_width = 0.4    # 梁宽 (m)
beam_section_height = 0.8   # 梁高 (m)

# 计算截面特性
beam_cross_area = beam_section_width * beam_section_height
beam_moment_inertia = beam_section_width * beam_section_height**3 / 12.0

# 柱截面参数（各层可不同）
column_section_data = {
    1: {'width': 0.70, 'height': 0.70},  # 第1层 700×700mm
    2: {'width': 0.65, 'height': 0.65},  # 第2层 650×650mm
    3: {'width': 0.60, 'height': 0.60},  # 第3层 600×600mm
    4: {'width': 0.60, 'height': 0.60},  # 第4层 600×600mm
}
```

### 2.4 荷载参数

```python
# 重力荷载代表值
gravity_acceleration = 9.81  # 重力加速度 (m/s²)

# 节点荷载（根据负荷面积计算）
edge_column_gravity_load = 228.3e3     # 边柱节点荷载 (N)
interior_column_gravity_load = 456.7e3  # 中柱节点荷载 (N)

# 转换为质量
edge_column_mass = edge_column_gravity_load / gravity_acceleration
interior_column_mass = interior_column_gravity_load / gravity_acceleration

# 梁均布荷载
edge_beam_uniform_load = 30.74e3      # 边梁 (N/m)
interior_beam_uniform_load = 61.47e3  # 中梁 (N/m)
```

---

## 三、反应谱分析模块

### 3.1 反应谱参数定义

```python
# 地震反应谱参数（GB 50011-2010）
alpha_maximum = 0.16         # 地震影响系数最大值（8度，多遇地震）
characteristic_period_Tg = 0.35  # 特征周期 (s)，II类场地，第一组
decay_exponent_gamma = 0.9   # 衰减指数
damping_factor_eta1 = 0.02   # 阻尼调整系数
damping_factor_eta2 = 1.0    # 阻尼调整系数
structural_damping_ratio = 0.05  # 结构阻尼比
```

### 3.2 反应谱系数计算函数

```python
import math

def calculate_response_spectrum_coefficient(period_T, alpha_max, Tg, gamma, eta1, eta2):
    """计算地震影响系数 α(T)
    
    根据 GB 50011-2010 反应谱曲线
    
    参数:
        period_T: 结构自振周期 (s)
        alpha_max: 地震影响系数最大值
        Tg: 特征周期 (s)
        gamma: 衰减指数
        eta1: 阻尼调整系数1
        eta2: 阻尼调整系数2
    
    返回:
        alpha: 地震影响系数
    """
    # 0 ≤ T ≤ 0.1s: 直线上升段
    if 0 <= period_T <= 0.1:
        alpha = (0.45 + (eta2 - 0.45) * period_T / 0.1) * alpha_max
    
    # 0.1 < T ≤ Tg: 水平段
    elif 0.1 < period_T <= Tg:
        alpha = eta2 * alpha_max
    
    # Tg < T ≤ 5Tg: 曲线下降段
    elif Tg < period_T <= 5 * Tg:
        alpha = (Tg / period_T) ** gamma * eta2 * alpha_max
    
    # 5Tg < T ≤ 6.0s: 直线下降段
    elif 5 * Tg < period_T <= 6.0:
        alpha = ((eta2 * 0.2 ** gamma - eta1) * (6.0 - period_T) / 
                 (6.0 - 5 * Tg) + eta1) * alpha_max
        alpha = max(alpha, 0.0)
    
    else:
        alpha = 0.0
    
    return alpha
```

### 3.3 模态参与系数计算

```python
def calculate_modal_participation_factors(node_mapping, node_mass_func, 
                                          num_modes, total_mass):
    """计算模态参与系数和模态质量
    
    参数:
        node_mapping: 节点映射字典
        node_mass_func: 获取节点质量的函数
        num_modes: 模态数
        total_mass: 结构总质量
    
    返回:
        participation_factors: 参与系数列表
        modal_masses: 模态质量列表
        mass_ratios: 质量参与系数列表
    """
    participation_factors = []
    modal_masses = []
    mass_ratios = []
    
    for mode_idx in range(1, num_modes + 1):
        numerator = 0.0   # Σ(m_i * φ_i)
        denominator = 0.0  # Σ(m_i * φ_i²)
        
        for node_tag in node_mapping.values():
            # 获取节点质量
            mass = node_mass_func(node_tag, 1)  # x向质量
            
            # 获取模态位移
            phi = ops.nodeEigenvector(node_tag, mode_idx, 1)
            
            numerator += mass * phi
            denominator += mass * phi ** 2
        
        # 参与系数 Γ = Σ(mφ) / Σ(mφ²)
        gamma = numerator / denominator if denominator != 0 else 0.0
        
        # 模态质量 M* = (Σ(mφ))² / Σ(mφ²) = Γ * Σ(mφ)
        modal_mass = numerator * gamma
        
        # 质量参与系数
        mass_ratio = modal_mass / total_mass
        
        participation_factors.append(gamma)
        modal_masses.append(modal_mass)
        mass_ratios.append(mass_ratio)
    
    return participation_factors, modal_masses, mass_ratios
```

### 3.4 层间位移计算（SRSS组合）

```python
def calculate_story_drift_srss(node_mapping, story_height, participation_factors,
                                alpha_coefficients, eigenvalues, num_modes):
    """使用SRSS方法计算层间位移
    
    参数:
        node_mapping: 节点映射 {(floor, axis): node_tag}
        story_height: 层高
        participation_factors: 模态参与系数
        alpha_coefficients: 各模态地震影响系数
        eigenvalues: 特征值列表
        num_modes: 模态数
    
    返回:
        story_drifts: 各层层间位移列表
        drift_ratios: 各层层间位移角列表
    """
    num_stories = max([f for f, a in node_mapping.keys()])
    story_drifts = []
    drift_ratios = []
    
    for floor in range(1, num_stories + 1):
        modal_drifts = []
        
        for mode_idx in range(num_modes):
            gamma = participation_factors[mode_idx]
            alpha = alpha_coefficients[mode_idx]
            omega_sq = eigenvalues[mode_idx]
            
            # 获取该层和下一层的模态位移
            drift_contribution = 0.0
            node_count = 0
            
            for (fl, ax), node_tag in node_mapping.items():
                if fl == floor:
                    # 当前层模态位移
                    phi_current = ops.nodeEigenvector(node_tag, mode_idx + 1, 1)
                    # 下层模态位移
                    phi_below = ops.nodeEigenvector(
                        node_mapping[(floor - 1, ax)], mode_idx + 1, 1)
                    
                    drift_contribution += abs(phi_current - phi_below)
                    node_count += 1
            
            # 平均层间模态位移
            avg_drift = drift_contribution / node_count if node_count > 0 else 0
            
            # 该模态的实际层间位移贡献
            # δ = Γ * φ * α * g / ω²
            modal_drift = avg_drift * gamma * alpha * 9.81 / omega_sq
            modal_drifts.append(modal_drift)
        
        # SRSS组合
        srss_drift = math.sqrt(sum([d ** 2 for d in modal_drifts]))
        
        story_drifts.append(srss_drift)
        drift_ratios.append(srss_drift / story_height)
    
    return story_drifts, drift_ratios
```

---

## 四、承载力计算模块

### 4.1 梁承载力计算

```python
import math

def calculate_beam_capacity(beam_width, beam_height, steel_area_top, 
                            steel_area_bottom, steel_fy, concrete_fc, 
                            stirrup_area=None, stirrup_spacing=None):
    """计算梁承载力
    
    参数:
        beam_width: 梁宽 (m)
        beam_height: 梁高 (m)
        steel_area_top: 顶部钢筋面积 (m²)
        steel_area_bottom: 底部钢筋面积 (m²)
        steel_fy: 钢筋屈服强度 (Pa)
        concrete_fc: 混凝土抗压强度设计值 (Pa)
        stirrup_area: 箍筋面积 (m²)
        stirrup_spacing: 箍筋间距 (m)
    
    返回:
        dict: 包含正负弯矩承载力和受剪承载力
    """
    # 有效高度（假设保护层50mm）
    effective_depth = beam_height - 0.05
    cover = 0.05
    
    # 受弯承载力（简化公式）
    # M_u = f_y * A_s * (h_0 - x/2), 其中 x ≈ f_y * A_s / (f_c * b)
    
    # 正弯矩承载力（底部受拉）
    x_positive = steel_fy * steel_area_bottom / (concrete_fc * beam_width)
    x_positive = min(x_positive, 0.55 * effective_depth)  # 限制受压区高度
    moment_capacity_positive = steel_fy * steel_area_bottom * (
        effective_depth - x_positive / 2)
    
    # 负弯矩承载力（顶部受拉）
    x_negative = steel_fy * steel_area_top / (concrete_fc * beam_width)
    x_negative = min(x_negative, 0.55 * effective_depth)
    moment_capacity_negative = steel_fy * steel_area_top * (
        effective_depth - x_negative / 2)
    
    # 受剪承载力
    if stirrup_area and stirrup_spacing:
        # V_u = 0.7*f_t*b*h_0 + f_yv*A_sv/s*h_0
        concrete_ft = concrete_fc / 14.3 * 1.43e6  # 估算抗拉强度
        stirrup_fy = steel_fy
        
        shear_capacity = (0.7 * concrete_ft * beam_width * effective_depth +
                         stirrup_fy * stirrup_area * effective_depth / stirrup_spacing)
    else:
        # 仅混凝土抗剪
        concrete_ft = concrete_fc / 14.3 * 1.43e6
        shear_capacity = 0.7 * concrete_ft * beam_width * effective_depth
    
    return {
        'moment_positive': moment_capacity_positive,
        'moment_negative': moment_capacity_negative,
        'shear': shear_capacity,
        'effective_depth': effective_depth
    }
```

### 4.2 柱承载力计算

```python
def calculate_column_capacity(column_width, column_height, steel_area,
                              steel_fy, concrete_fc, axial_force=0):
    """计算柱承载力
    
    参数:
        column_width: 柱宽 (m)
        column_height: 柱高 (m)
        steel_area: 纵筋总面积 (m²)
        steel_fy: 钢筋屈服强度 (Pa)
        concrete_fc: 混凝土抗压强度设计值 (Pa)
        axial_force: 轴力设计值 (N)，用于计算压弯承载力
    
    返回:
        dict: 包含轴压、受弯、受剪承载力
    """
    column_area = column_width * column_height
    effective_depth = column_height - 0.05
    
    # 轴压承载力
    # N_u = 0.9 * (f_c * A_c + f_y' * A_s')
    axial_capacity = 0.9 * (concrete_fc * column_area + steel_fy * steel_area)
    
    # 轴压比
    axial_ratio = axial_force / axial_capacity if axial_capacity > 0 else 0
    
    # 受弯承载力（简化，忽略轴力影响）
    # 实际应使用 N-M 相关曲线
    moment_capacity = steel_fy * steel_area * effective_depth * 0.35
    
    # 受剪承载力
    concrete_ft = concrete_fc / 14.3 * 1.43e6
    shear_capacity = 0.7 * concrete_ft * column_width * effective_depth
    
    return {
        'axial': axial_capacity,
        'moment': moment_capacity,
        'shear': shear_capacity,
        'axial_ratio': axial_ratio,
        'effective_depth': effective_depth
    }
```

---

## 五、构件验算模块

### 5.1 内力提取与组合

```python
def extract_element_forces(element_tag, load_factor_gravity=1.2, 
                          load_factor_seismic=1.3):
    """提取单元内力并进行荷载组合
    
    参数:
        element_tag: 单元标签
        load_factor_gravity: 重力荷载分项系数
        load_factor_seismic: 地震作用分项系数
    
    返回:
        dict: 组合后的内力设计值
    """
    # elasticBeamColumn内力顺序: [N1, V1, M1, N2, V2, M2]
    forces = ops.eleForce(element_tag)
    
    # I端和J端内力
    axial_i = abs(forces[0])
    shear_i = abs(forces[1])
    moment_i = abs(forces[2])
    
    axial_j = abs(forces[3])
    shear_j = abs(forces[4])
    moment_j = abs(forces[5])
    
    # 最大内力
    axial_max = max(axial_i, axial_j)
    shear_max = max(shear_i, shear_j)
    moment_max = max(moment_i, moment_j)
    
    # 荷载组合: 1.2G + 1.3E
    # 对于重力分析后的内力，乘以重力分项系数
    axial_design = axial_max * load_factor_gravity
    moment_design = moment_max * load_factor_gravity
    shear_design = shear_max * load_factor_gravity * 1.3  # 强剪弱弯
    
    return {
        'axial': axial_design,
        'shear': shear_design,
        'moment': moment_design,
        'axial_i': axial_i,
        'shear_i': shear_i,
        'moment_i': moment_i,
        'axial_j': axial_j,
        'shear_j': shear_j,
        'moment_j': moment_j
    }
```

### 5.2 验算结果判定

```python
def verify_element(element_tag, element_forces, capacity, element_type='beam'):
    """构件承载力验算
    
    参数:
        element_tag: 单元标签
        element_forces: 内力设计值
        capacity: 承载力字典
        element_type: 'beam' 或 'column'
    
    返回:
        dict: 验算结果
    """
    if element_type == 'beam':
        # 梁验算
        moment_design = element_forces['moment']
        shear_design = element_forces['shear']
        
        moment_capacity = max(capacity['moment_positive'], 
                             capacity['moment_negative'])
        shear_capacity = capacity['shear']
        
        moment_ratio = moment_design / moment_capacity
        shear_ratio = shear_design / shear_capacity
        
        utilization = max(moment_ratio, shear_ratio)
        
    else:
        # 柱验算
        axial_design = element_forces['axial']
        moment_design = element_forces['moment']
        shear_design = element_forces['shear']
        
        axial_ratio = axial_design / capacity['axial']
        moment_ratio = moment_design / capacity['moment']
        shear_ratio = shear_design / capacity['shear']
        
        utilization = max(axial_ratio, moment_ratio, shear_ratio)
    
    # 判定
    is_acceptable = utilization <= 1.0
    status = "✓合格" if is_acceptable else "✗超限"
    
    return {
        'element_tag': element_tag,
        'utilization': utilization,
        'is_acceptable': is_acceptable,
        'status': status,
        'moment_ratio': moment_ratio if element_type == 'beam' else moment_ratio,
        'shear_ratio': shear_ratio
    }
```

---

## 六、完整验算汇总

### 6.1 层间位移验算

```python
def verify_story_drift(drift_ratios, drift_limit=1/550):
    """层间位移角验算
    
    参数:
        drift_ratios: 各层层间位移角列表
        drift_limit: 限值，默认1/550
    
    返回:
        dict: 验算结果
    """
    max_drift = max(drift_ratios)
    max_story = drift_ratios.index(max_drift) + 1
    
    is_acceptable = max_drift <= drift_limit
    
    return {
        'max_drift_ratio': max_drift,
        'max_drift_story': max_story,
        'drift_limit': drift_limit,
        'is_acceptable': is_acceptable,
        'status': "✓ 满足" if is_acceptable else "✗ 超限"
    }
```

### 6.2 结果汇总输出

```python
def generate_summary_report(drift_result, beam_results, column_results):
    """生成验算汇总报告"""
    
    print("=" * 80)
    print("结构验算汇总报告")
    print("=" * 80)
    
    # 位移验算
    print("\n【层间位移验算】")
    print(f"最大层间位移角: 第{drift_result['max_drift_story']}层, "
          f"1/{int(1/drift_result['max_drift_ratio'])}")
    print(f"规范限值: 1/{int(1/drift_result['drift_limit'])}")
    print(f"验算结论: {drift_result['status']}")
    
    # 梁验算
    print("\n【梁承载力验算】")
    total_beams = len(beam_results)
    passed_beams = sum(1 for r in beam_results if r['is_acceptable'])
    failed_beams = total_beams - passed_beams
    
    print(f"梁单元总数: {total_beams}")
    print(f"满足要求: {passed_beams}根 ({passed_beams/total_beams*100:.1f}%)")
    print(f"承载力不足: {failed_beams}根")
    
    if failed_beams > 0:
        print("\n超限梁单元:")
        for r in beam_results:
            if not r['is_acceptable']:
                print(f"  单元{r['element_tag']}: 利用率={r['utilization']:.3f}")
    
    # 柱验算
    print("\n【柱承载力验算】")
    total_columns = len(column_results)
    passed_columns = sum(1 for r in column_results if r['is_acceptable'])
    failed_columns = total_columns - passed_columns
    
    print(f"柱单元总数: {total_columns}")
    print(f"满足要求: {passed_columns}根 ({passed_columns/total_columns*100:.1f}%)")
    print(f"承载力不足: {failed_columns}根")
    
    if failed_columns > 0:
        print("\n超限柱单元:")
        for r in column_results:
            if not r['is_acceptable']:
                print(f"  单元{r['element_tag']}: 利用率={r['utilization']:.3f}")
    
    # 总体评估
    print("\n" + "=" * 80)
    print("【总体评估】")
    
    all_pass = (drift_result['is_acceptable'] and 
                failed_beams == 0 and 
                failed_columns == 0)
    
    if all_pass:
        print("✓✓✓ 结构设计满足所有规范要求 ✓✓✓")
    else:
        print("✗✗✗ 结构设计存在以下问题 ✗✗✗")
        if not drift_result['is_acceptable']:
            print("  [1] 层间位移角超限")
        if failed_beams > 0:
            print(f"  [2] {failed_beams}根梁承载力不足")
        if failed_columns > 0:
            print(f"  [3] {failed_columns}根柱承载力不足")
    
    print("=" * 80)
```

---

## 七、常见问题与解决方案

### 7.1 模态分析收敛问题

**问题**: 特征值分析失败或结果异常

**解决方案**:
```python
# 确保分析前设置求解器
ops.constraints('Plain')
ops.numberer('RCM')
ops.system('BandGeneral')

# 检查质量矩阵
for node in node_list:
    mass = ops.nodeMass(node, 1)
    if mass <= 0:
        print(f"警告: 节点{node}质量为零")

# 使用足够多的模态
eigenvalues = ops.eigen(min(3, len(node_list) // 2))
```

### 7.2 层间位移计算精度

**问题**: SRSS组合结果偏小

**解决方案**:
```python
# 1. 使用更多模态参与组合
num_modes = 6  # 至少取前6阶

# 2. 检查累计质量参与系数
cumulative_mass = sum(modal_masses[:num_modes]) / total_mass
if cumulative_mass < 0.9:
    print(f"警告: 前{num_modes}阶质量参与系数仅{cumulative_mass*100:.1f}%")
    
# 3. 考虑使用CQC组合（考虑模态相关性）
```

### 7.3 承载力验算中的单位问题

**常见错误**: 单位不统一导致结果错误

**解决方案**:
```python
# 统一使用国际单位 (N, m, Pa)
# 1 kN = 1000 N
# 1 kN/m² = 1000 Pa
# 1 MPa = 1e6 Pa

# 常用转换
kN_to_N = 1000.0
MPa_to_Pa = 1.0e6
mm_to_m = 0.001

# 输出时转换回工程单位
force_kN = force_N / kN_to_N
stress_MPa = stress_Pa / MPa_to_Pa
displacement_mm = displacement_m / mm_to_m
```

---

## 八、代码模板文件

完整的RC框架建模模板已保存至：
- `templates/rc_frame_complete.py` - 完整RC框架建模分析
- `templates/response_spectrum_analysis.py` - 反应谱分析模板
- `templates/capacity_verification.py` - 承载力验算模板
