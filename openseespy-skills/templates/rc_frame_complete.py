# -*- coding: utf-8 -*-
"""
RC框架结构完整建模与分析模板
============================

基于中国抗震设计规范 (GB 50011-2010)
包含：建模、模态分析、反应谱分析、承载力验算

作者: OpenSeesPy Skills
"""

import openseespy.opensees as ops
import numpy as np
import math

# =============================================================================
# 1. 参数定义
# =============================================================================

# 结构几何参数
NUM_STORIES = 4           # 楼层数
NUM_BAYS_X = 7            # X向跨数
STORY_HEIGHT = 3.1        # 层高 (m)
BAY_WIDTH = 7.43          # 跨度 (m)

# 材料参数
CONCRETE_E = 30.0e9       # 混凝土弹性模量 (Pa), C30
CONCRETE_FC = 14.3e6      # 混凝土抗压强度设计值 (Pa)
CONCRETE_FT = 1.43e6      # 混凝土抗拉强度设计值 (Pa)
STEEL_E = 200.0e9         # 钢筋弹性模量 (Pa)
STEEL_FY = 360.0e6        # 钢筋屈服强度设计值 (Pa), HRB400
GRAVITY = 9.81            # 重力加速度 (m/s²)

# 截面参数 (m)
BEAM_WIDTH = 0.40
BEAM_HEIGHT = 0.80

# 柱截面（各层可不同）
COLUMN_SECTIONS = {
    1: {'width': 0.70, 'height': 0.70},
    2: {'width': 0.65, 'height': 0.65},
    3: {'width': 0.60, 'height': 0.60},
    4: {'width': 0.60, 'height': 0.60},
}

# 配筋参数
BEAM_TOP_BARS = {'quantity': 6, 'diameter': 0.025}    # 6Φ25
BEAM_BOTTOM_BARS = {'quantity': 4, 'diameter': 0.025}  # 4Φ25

COLUMN_BARS = {
    1: {'quantity': 24, 'diameter': 0.025},  # 24Φ25
    2: {'quantity': 20, 'diameter': 0.022},  # 20Φ22
    3: {'quantity': 16, 'diameter': 0.022},  # 16Φ22
    4: {'quantity': 16, 'diameter': 0.022},  # 16Φ22
}

# 荷载参数
EDGE_COLUMN_LOAD = 228.3e3      # 边柱节点荷载 (N)
INTERIOR_COLUMN_LOAD = 456.7e3  # 中柱节点荷载 (N)
EDGE_BEAM_LOAD = 30.74e3        # 边梁均布荷载 (N/m)
INTERIOR_BEAM_LOAD = 61.47e3    # 中梁均布荷载 (N/m)

# 反应谱参数
ALPHA_MAX = 0.16            # 地震影响系数最大值（8度，多遇地震）
TG = 0.35                   # 特征周期 (s)
GAMMA = 0.9                 # 衰减指数
ETA1 = 0.02                 # 阻尼调整系数
ETA2 = 1.0                  # 阻尼调整系数
DAMPING_RATIO = 0.05        # 结构阻尼比

# 荷载组合系数
LOAD_FACTOR_GRAVITY = 1.2
LOAD_FACTOR_SEISMIC = 1.3

# 限值
DRIFT_LIMIT = 1.0 / 550.0   # 层间位移角限值


# =============================================================================
# 2. 模型初始化
# =============================================================================

print("=" * 80)
print("RC框架结构OpenSeesPy建模与分析")
print("=" * 80)

ops.wipe()
ops.model('basic', '-ndm', 2, '-ndf', 3)

# 派生参数
nodes_per_floor = NUM_BAYS_X + 1
total_stories_plus_one = NUM_STORIES + 1

print(f"\n结构参数: {NUM_STORIES}层{NUM_BAYS_X}跨, 层高{STORY_HEIGHT}m, 跨度{BAY_WIDTH}m")


# =============================================================================
# 3. 计算截面特性
# =============================================================================

# 梁截面
beam_area = BEAM_WIDTH * BEAM_HEIGHT
beam_inertia = BEAM_WIDTH * BEAM_HEIGHT**3 / 12

# 柱截面
column_properties = {}
for floor, dims in COLUMN_SECTIONS.items():
    w, h = dims['width'], dims['height']
    column_properties[floor] = {
        'area': w * h,
        'inertia': w * h**3 / 12,
        'width': w,
        'height': h
    }

# 钢筋面积
def calc_steel_area(quantity, diameter):
    return quantity * math.pi * (diameter / 2)**2

beam_steel_top = calc_steel_area(**BEAM_TOP_BARS)
beam_steel_bottom = calc_steel_area(**BEAM_BOTTOM_BARS)

column_steel_areas = {}
for floor, bars in COLUMN_BARS.items():
    column_steel_areas[floor] = calc_steel_area(**bars)


# =============================================================================
# 4. 创建节点
# =============================================================================

print("\n创建节点...")

node_mapping = {}  # {(floor, axis): node_tag}
node_tag = 1

for floor in range(total_stories_plus_one):
    y = floor * STORY_HEIGHT
    for axis in range(nodes_per_floor):
        x = axis * BAY_WIDTH
        ops.node(node_tag, x, y)
        node_mapping[(floor, axis)] = node_tag
        node_tag += 1

total_nodes = node_tag - 1
print(f"节点创建完成: {total_nodes}个")


# =============================================================================
# 5. 边界条件
# =============================================================================

print("\n定义边界条件...")

for axis in range(nodes_per_floor):
    base_node = node_mapping[(0, axis)]
    ops.fix(base_node, 1, 1, 1)  # 固接

print(f"底层{nodes_per_floor}个节点固接")


# =============================================================================
# 6. 几何变换
# =============================================================================

TRANSF_LINEAR = 1
TRANSF_PDELTA = 2

ops.geomTransf('Linear', TRANSF_LINEAR)
ops.geomTransf('PDelta', TRANSF_PDELTA)


# =============================================================================
# 7. 创建单元
# =============================================================================

print("\n创建单元...")

element_mapping = {'columns': {}, 'beams': {}}
ele_tag = 1

# 柱单元
for floor in range(1, NUM_STORIES + 1):
    col_area = column_properties[floor]['area']
    col_inertia = column_properties[floor]['inertia']
    
    for axis in range(nodes_per_floor):
        i_node = node_mapping[(floor - 1, axis)]
        j_node = node_mapping[(floor, axis)]
        
        ops.element('elasticBeamColumn', ele_tag, i_node, j_node,
                   col_area, CONCRETE_E, col_inertia, TRANSF_PDELTA)
        
        element_mapping['columns'][(floor, axis)] = ele_tag
        ele_tag += 1

# 梁单元
for floor in range(1, NUM_STORIES + 1):
    for bay in range(NUM_BAYS_X):
        i_node = node_mapping[(floor, bay)]
        j_node = node_mapping[(floor, bay + 1)]
        
        ops.element('elasticBeamColumn', ele_tag, i_node, j_node,
                   beam_area, CONCRETE_E, beam_inertia, TRANSF_LINEAR)
        
        element_mapping['beams'][(floor, bay)] = ele_tag
        ele_tag += 1

total_elements = ele_tag - 1
print(f"单元创建完成: {total_elements}个 (柱{len(element_mapping['columns'])}, 梁{len(element_mapping['beams'])})")


# =============================================================================
# 8. 定义质量
# =============================================================================

print("\n定义质量...")

total_mass = 0.0

for floor in range(1, NUM_STORIES + 1):
    for axis in range(nodes_per_floor):
        node_tag = node_mapping[(floor, axis)]
        
        # 判断边柱或中柱
        if axis == 0 or axis == NUM_BAYS_X:
            mass = EDGE_COLUMN_LOAD / GRAVITY
        else:
            mass = INTERIOR_COLUMN_LOAD / GRAVITY
        
        ops.mass(node_tag, mass, mass, 0)
        total_mass += mass

print(f"结构总质量: {total_mass:.0f} kg = {total_mass/1000:.0f} ton")


# =============================================================================
# 9. 重力荷载
# =============================================================================

print("\n定义重力荷载...")

ops.timeSeries('Constant', 1)
ops.pattern('Plain', 1, 1)

for floor in range(1, NUM_STORIES + 1):
    for bay in range(NUM_BAYS_X):
        beam_ele = element_mapping['beams'][(floor, bay)]
        
        # 判断边梁或中梁
        if bay == 0 or bay == NUM_BAYS_X - 1:
            load = -EDGE_BEAM_LOAD
        else:
            load = -INTERIOR_BEAM_LOAD
        
        ops.eleLoad('-ele', beam_ele, '-type', '-beamUniform', load)

print("梁均布荷载施加完成")


# =============================================================================
# 10. 重力分析
# =============================================================================

print("\n进行重力分析...")

ops.constraints('Transformation')
ops.numberer('RCM')
ops.system('BandGeneral')
ops.test('NormDispIncr', 1e-6, 100)
ops.algorithm('Newton')
ops.integrator('LoadControl', 1.0)
ops.analysis('Static')

result = ops.analyze(1)

if result == 0:
    print("✓ 重力分析成功")
else:
    print("✗ 重力分析失败")

ops.loadConst('-time', 0.0)


# =============================================================================
# 11. 模态分析
# =============================================================================

print("\n进行模态分析...")

NUM_MODES = 3

ops.constraints('Transformation')
ops.numberer('RCM')
ops.system('BandGeneral')

eigenvalues = ops.eigen(NUM_MODES)

periods = []
frequencies = []

print(f"\n前{NUM_MODES}阶模态:")
print("-" * 60)
print(f"{'模态':<8} {'周期(s)':<15} {'频率(Hz)':<15} {'圆频率(rad/s)':<15}")
print("-" * 60)

for i in range(NUM_MODES):
    omega = math.sqrt(eigenvalues[i])
    period = 2 * math.pi / omega
    freq = 1 / period
    
    periods.append(period)
    frequencies.append(freq)
    
    print(f"{i+1:<8} {period:<15.4f} {freq:<15.4f} {omega:<15.4f}")

print(f"\n基本周期 T1 = {periods[0]:.4f} s")


# =============================================================================
# 12. 计算模态参与系数
# =============================================================================

def get_node_mass(node_tag, dof):
    return ops.nodeMass(node_tag, dof)

participation_factors = []
modal_masses = []

for mode_idx in range(1, NUM_MODES + 1):
    numerator = 0.0
    denominator = 0.0
    
    for floor in range(1, NUM_STORIES + 1):
        for axis in range(nodes_per_floor):
            node_tag = node_mapping[(floor, axis)]
            mass = get_node_mass(node_tag, 1)
            phi = ops.nodeEigenvector(node_tag, mode_idx, 1)
            
            numerator += mass * phi
            denominator += mass * phi**2
    
    gamma = numerator / denominator if denominator != 0 else 0
    modal_mass = numerator * gamma
    
    participation_factors.append(gamma)
    modal_masses.append(modal_mass)

cumulative_mass_ratio = sum(modal_masses) / total_mass * 100
print(f"\n前{NUM_MODES}阶累计质量参与系数: {cumulative_mass_ratio:.2f}%")


# =============================================================================
# 13. 反应谱分析
# =============================================================================

print("\n反应谱分析...")

def calc_alpha(period):
    """计算地震影响系数"""
    if 0 <= period <= 0.1:
        return (0.45 + (ETA2 - 0.45) * period / 0.1) * ALPHA_MAX
    elif 0.1 < period <= TG:
        return ETA2 * ALPHA_MAX
    elif TG < period <= 5 * TG:
        return (TG / period)**GAMMA * ETA2 * ALPHA_MAX
    elif 5 * TG < period <= 6.0:
        alpha = ((ETA2 * 0.2**GAMMA - ETA1) * (6.0 - period) / (6.0 - 5 * TG) + ETA1) * ALPHA_MAX
        return max(alpha, 0)
    else:
        return 0

alpha_coefficients = [calc_alpha(T) for T in periods]

print("\n各模态地震影响系数:")
for i, (T, alpha) in enumerate(zip(periods, alpha_coefficients)):
    print(f"  模态{i+1}: T={T:.4f}s → α={alpha:.6f}")


# =============================================================================
# 14. 层间位移计算
# =============================================================================

print("\n层间位移计算 (SRSS组合)...")

story_drifts = []
drift_ratios = []

for floor in range(1, NUM_STORIES + 1):
    modal_drifts = []
    
    for mode_idx in range(NUM_MODES):
        gamma = participation_factors[mode_idx]
        alpha = alpha_coefficients[mode_idx]
        omega_sq = eigenvalues[mode_idx]
        
        drift_sum = 0
        count = 0
        
        for axis in range(nodes_per_floor):
            node_current = node_mapping[(floor, axis)]
            node_below = node_mapping[(floor - 1, axis)]
            
            phi_current = ops.nodeEigenvector(node_current, mode_idx + 1, 1)
            phi_below = ops.nodeEigenvector(node_below, mode_idx + 1, 1)
            
            drift_sum += abs(phi_current - phi_below)
            count += 1
        
        avg_drift = drift_sum / count
        modal_drift = avg_drift * gamma * alpha * GRAVITY / omega_sq
        modal_drifts.append(modal_drift)
    
    srss_drift = math.sqrt(sum(d**2 for d in modal_drifts))
    drift_ratio = srss_drift / STORY_HEIGHT
    
    story_drifts.append(srss_drift)
    drift_ratios.append(drift_ratio)
    
    print(f"第{floor}层: 位移={srss_drift*1000:.2f}mm, 位移角=1/{int(1/drift_ratio) if drift_ratio > 0 else '∞'}")

max_drift_ratio = max(drift_ratios)
max_drift_story = drift_ratios.index(max_drift_ratio) + 1


# =============================================================================
# 15. 承载力计算
# =============================================================================

print("\n承载力计算...")

# 梁承载力
beam_eff_depth = BEAM_HEIGHT - 0.05
beam_moment_capacity = STEEL_FY * max(beam_steel_top, beam_steel_bottom) * beam_eff_depth * 0.9

# 受剪承载力（假设Φ10@100双肢箍）
stirrup_area = 2 * math.pi * (0.01/2)**2
stirrup_spacing = 0.1
beam_shear_capacity = (0.7 * CONCRETE_FT * BEAM_WIDTH * beam_eff_depth +
                       STEEL_FY * stirrup_area * beam_eff_depth / stirrup_spacing)

print(f"梁受弯承载力: {beam_moment_capacity/1e6:.2f} kN·m")
print(f"梁受剪承载力: {beam_shear_capacity/1e3:.2f} kN")

# 柱承载力
column_capacities = {}
for floor in range(1, NUM_STORIES + 1):
    col = column_properties[floor]
    steel_area = column_steel_areas[floor]
    
    axial_capacity = 0.9 * (CONCRETE_FC * col['area'] + STEEL_FY * steel_area)
    moment_capacity = STEEL_FY * steel_area * (col['height'] - 0.05) * 0.35
    shear_capacity = 0.7 * CONCRETE_FT * col['width'] * (col['height'] - 0.05)
    
    column_capacities[floor] = {
        'axial': axial_capacity,
        'moment': moment_capacity,
        'shear': shear_capacity
    }
    
    print(f"第{floor}层柱: N_u={axial_capacity/1e3:.0f}kN, M_u={moment_capacity/1e6:.2f}kN·m")


# =============================================================================
# 16. 构件验算
# =============================================================================

print("\n构件验算...")

# 梁验算
beam_results = []
for floor in range(1, NUM_STORIES + 1):
    for bay in range(NUM_BAYS_X):
        ele_tag = element_mapping['beams'][(floor, bay)]
        forces = ops.eleForce(ele_tag)
        
        moment_max = max(abs(forces[2]), abs(forces[5]))
        shear_max = max(abs(forces[1]), abs(forces[4]))
        
        moment_design = moment_max * LOAD_FACTOR_GRAVITY
        shear_design = shear_max * LOAD_FACTOR_GRAVITY * 1.3
        
        util_m = moment_design / beam_moment_capacity
        util_v = shear_design / beam_shear_capacity
        utilization = max(util_m, util_v)
        
        beam_results.append({
            'element': ele_tag,
            'floor': floor,
            'bay': bay,
            'utilization': utilization,
            'pass': utilization <= 1.0
        })

# 柱验算
column_results = []
for floor in range(1, NUM_STORIES + 1):
    for axis in range(nodes_per_floor):
        ele_tag = element_mapping['columns'][(floor, axis)]
        forces = ops.eleForce(ele_tag)
        
        axial_max = max(abs(forces[0]), abs(forces[3]))
        moment_max = max(abs(forces[2]), abs(forces[5]))
        shear_max = max(abs(forces[1]), abs(forces[4]))
        
        axial_design = axial_max * LOAD_FACTOR_GRAVITY
        moment_design = moment_max * LOAD_FACTOR_GRAVITY
        shear_design = shear_max * LOAD_FACTOR_GRAVITY * 1.3
        
        caps = column_capacities[floor]
        
        util_n = axial_design / caps['axial']
        util_m = moment_design / caps['moment']
        util_v = shear_design / caps['shear']
        utilization = max(util_n, util_m, util_v)
        
        column_results.append({
            'element': ele_tag,
            'floor': floor,
            'axis': axis,
            'utilization': utilization,
            'pass': utilization <= 1.0
        })


# =============================================================================
# 17. 结果汇总
# =============================================================================

print("\n" + "=" * 80)
print("验算结果汇总")
print("=" * 80)

# 位移验算
print("\n【层间位移验算】")
print(f"最大层间位移角: 第{max_drift_story}层, 1/{int(1/max_drift_ratio)}")
print(f"规范限值: 1/550")
drift_pass = max_drift_ratio <= DRIFT_LIMIT
print(f"验算结论: {'✓ 满足规范要求' if drift_pass else '✗ 超限'}")

# 梁验算
print("\n【梁承载力验算】")
beam_pass = sum(1 for r in beam_results if r['pass'])
beam_fail = len(beam_results) - beam_pass
print(f"总数: {len(beam_results)}根, 满足: {beam_pass}根, 超限: {beam_fail}根")

# 柱验算
print("\n【柱承载力验算】")
col_pass = sum(1 for r in column_results if r['pass'])
col_fail = len(column_results) - col_pass
print(f"总数: {len(column_results)}根, 满足: {col_pass}根, 超限: {col_fail}根")

# 总体评估
print("\n" + "=" * 80)
all_pass = drift_pass and beam_fail == 0 and col_fail == 0
if all_pass:
    print("✓✓✓ 结构设计满足所有规范要求 ✓✓✓")
else:
    print("✗✗✗ 存在问题需要调整 ✗✗✗")
    if not drift_pass:
        print("  - 层间位移角超限")
    if beam_fail > 0:
        print(f"  - {beam_fail}根梁承载力不足")
    if col_fail > 0:
        print(f"  - {col_fail}根柱承载力不足")

print("=" * 80)
