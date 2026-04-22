"""
OpenSeesPy 快速启动模板
======================

包含常用分析类型的完整可运行代码模板。

模板列表:
1. simple_beam.py - 简支梁静力分析
2. cantilever_beam.py - 悬臂梁静力分析
3. sdof_system.py - 单自由度系统动力分析
4. mdof_frame.py - 多自由度框架模态分析
5. pushover_analysis.py - Pushover分析
6. time_history.py - 地震时程分析
7. wind_tower.py - 风电塔架建模
"""

# ============================================================
# 模板1：简支梁静力分析
# ============================================================

def template_simple_beam():
    """简支梁跨中集中力分析"""
    import openseespy.opensees as ops
    
    ops.wipe()
    ops.model('basic', '-ndm', 2, '-ndf', 3)
    
    # 参数
    L = 6.0       # 跨度 6m
    E = 200e9     # 钢材
    A = 0.01      # 面积
    I = 8.33e-5   # 惯性矩
    P = 100000    # 集中力 100kN
    
    # 节点
    ops.node(1, 0, 0)
    ops.node(2, L/2, 0)  # 跨中
    ops.node(3, L, 0)
    
    # 单元
    ops.geomTransf('Linear', 1)
    ops.element('elasticBeamColumn', 1, 1, 2, A, E, I, 1)
    ops.element('elasticBeamColumn', 2, 2, 3, A, E, I, 1)
    
    # 边界
    ops.fix(1, 1, 1, 0)  # 铰支
    ops.fix(3, 0, 1, 0)  # 滚动支座
    
    # 荷载
    ops.timeSeries('Linear', 1)
    ops.pattern('Plain', 1, 1)
    ops.load(2, 0, -P, 0)
    
    # 分析
    ops.constraints('Plain')
    ops.numberer('RCM')
    ops.system('BandGeneral')
    ops.test('NormDispIncr', 1e-6, 100)
    ops.algorithm('Newton')
    ops.integrator('LoadControl', 1.0)
    ops.analysis('Static')
    ops.analyze(1)
    
    # 结果
    disp = ops.nodeDisp(2, 2)
    delta_theory = P * L**3 / (48 * E * I)
    
    print(f"跨中位移: {disp*1000:.3f} mm")
    print(f"理论值: {delta_theory*1000:.3f} mm")
    
    return disp


# ============================================================
# 模板2：悬臂梁静力分析
# ============================================================

def template_cantilever_beam():
    """悬臂梁自由端集中力分析"""
    import openseespy.opensees as ops
    
    ops.wipe()
    ops.model('basic', '-ndm', 2, '-ndf', 3)
    
    # 参数
    L = 3.0
    E = 200e9
    A = 0.01
    I = 8.33e-5
    P = 10000
    
    # 节点
    ops.node(1, 0, 0)
    ops.node(2, L, 0)
    
    # 单元
    ops.geomTransf('Linear', 1)
    ops.element('elasticBeamColumn', 1, 1, 2, A, E, I, 1)
    
    # 边界
    ops.fix(1, 1, 1, 1)
    
    # 荷载
    ops.timeSeries('Linear', 1)
    ops.pattern('Plain', 1, 1)
    ops.load(2, 0, -P, 0)
    
    # 分析
    ops.constraints('Plain')
    ops.numberer('RCM')
    ops.system('BandGeneral')
    ops.test('NormDispIncr', 1e-6, 100)
    ops.algorithm('Newton')
    ops.integrator('LoadControl', 1.0)
    ops.analysis('Static')
    ops.analyze(1)
    
    # 结果
    disp = ops.nodeDisp(2, 2)
    delta_theory = P * L**3 / (3 * E * I)
    
    print(f"自由端位移: {disp*1000:.3f} mm")
    print(f"理论值: {delta_theory*1000:.3f} mm")
    
    return disp


# ============================================================
# 模板3：单自由度系统
# ============================================================

def template_sdof(m=1.0, k=100.0, zeta=0.05):
    """单自由度系统自由振动"""
    import openseespy.opensees as ops
    import numpy as np
    
    ops.wipe()
    ops.model('basic', '-ndm', 1, '-ndf', 1)
    
    # 节点
    ops.node(1, 0)
    ops.node(2, 0)
    ops.mass(2, m)
    
    # 材料
    ops.uniaxialMaterial('Elastic', 1, k)
    
    # 单元
    ops.element('zeroLength', 1, 1, 2, '-mat', 1, '-dir', 1, '-doRayleigh', 1)
    
    # 边界
    ops.fix(1, 1)
    
    # 阻尼
    omega = np.sqrt(k / m)
    alpha = 2 * zeta * omega
    ops.rayleigh(alpha, 0, 0, 0)
    
    # 初始条件
    ops.setNodeDisp(2, 1, 0.1, '-commit')  # 初始位移
    
    # 分析
    ops.constraints('Plain')
    ops.numberer('Plain')
    ops.system('BandGeneral')
    ops.test('NormDispIncr', 1e-8, 100)
    ops.algorithm('Newton')
    ops.integrator('Newmark', 0.5, 0.25)
    ops.analysis('Transient')
    
    # 时程
    dt = 0.01
    n_steps = 500
    t = []
    disp = []
    
    for i in range(n_steps):
        ops.analyze(1, dt)
        t.append(i * dt)
        disp.append(ops.nodeDisp(2, 1))
    
    # 理论周期
    T_theory = 2 * np.pi / omega
    
    print(f"理论周期: {T_theory:.3f} s")
    print(f"理论频率: {1/T_theory:.3f} Hz")
    
    return np.array(t), np.array(disp)


# ============================================================
# 模板4：多层框架模态分析
# ============================================================

def template_mdof_frame(n_stories=5, n_bays=2):
    """多层框架模态分析"""
    import openseespy.opensees as ops
    import numpy as np
    
    ops.wipe()
    ops.model('basic', '-ndm', 2, '-ndf', 3)
    
    # 参数
    story_height = 3.0
    bay_width = 4.0
    E = 200e9
    A_col = 0.02
    I_col = 3.33e-4
    A_beam = 0.015
    I_beam = 2.5e-4
    floor_mass = 10000  # kg
    
    # 几何变换
    ops.geomTransf('Linear', 1)
    
    # 节点
    node_tag = 1
    for floor in range(n_stories + 1):
        y = floor * story_height
        for bay in range(n_bays + 1):
            x = bay * bay_width
            ops.node(node_tag, x, y)
            
            if floor > 0 and bay == 0:
                ops.mass(node_tag, floor_mass, floor_mass, 0)
            
            node_tag += 1
    
    # 柱单元
    ele_tag = 1
    for floor in range(n_stories):
        for bay in range(n_bays + 1):
            i_node = floor * (n_bays + 1) + bay + 1
            j_node = (floor + 1) * (n_bays + 1) + bay + 1
            ops.element('elasticBeamColumn', ele_tag, i_node, j_node, 
                       A_col, E, I_col, 1)
            ele_tag += 1
    
    # 梁单元
    for floor in range(1, n_stories + 1):
        for bay in range(n_bays):
            i_node = floor * (n_bays + 1) + bay + 1
            j_node = floor * (n_bays + 1) + bay + 2
            ops.element('elasticBeamColumn', ele_tag, i_node, j_node,
                       A_beam, E, I_beam, 1)
            ele_tag += 1
    
    # 边界
    for bay in range(n_bays + 1):
        ops.fix(bay + 1, 1, 1, 1)
    
    # 模态分析
    eigenvalues = ops.eigen(3)
    frequencies = [np.sqrt(ev) / (2 * np.pi) for ev in eigenvalues]
    periods = [1/f for f in frequencies]
    
    print("=== 模态分析结果 ===")
    for i, (T, f) in enumerate(zip(periods, frequencies)):
        print(f"第{i+1}阶: T = {T:.3f} s, f = {f:.3f} Hz")
    
    return periods, frequencies


# ============================================================
# 模板5：Pushover分析
# ============================================================

def template_pushover():
    """简单框架Pushover分析"""
    import openseespy.opensees as ops
    import numpy as np
    
    ops.wipe()
    ops.model('basic', '-ndm', 2, '-ndf', 3)
    
    # 单层单跨框架
    H = 3.0
    L = 4.0
    E = 200e9
    A = 0.01
    I = 8.33e-5
    
    # 节点
    ops.node(1, 0, 0)
    ops.node(2, L, 0)
    ops.node(3, 0, H)
    ops.node(4, L, H)
    ops.mass(3, 5000, 5000, 0)
    ops.mass(4, 5000, 5000, 0)
    
    # 单元
    ops.geomTransf('PDelta', 1)
    ops.element('elasticBeamColumn', 1, 1, 3, A, E, I, 1)
    ops.element('elasticBeamColumn', 2, 2, 4, A, E, I, 1)
    ops.element('elasticBeamColumn', 3, 3, 4, A, E, I, 1)
    
    # 边界
    ops.fix(1, 1, 1, 1)
    ops.fix(2, 1, 1, 1)
    
    # 重力荷载
    ops.timeSeries('Linear', 1)
    ops.pattern('Plain', 1, 1)
    ops.load(3, 0, -50000, 0)
    ops.load(4, 0, -50000, 0)
    
    # 重力分析
    ops.constraints('Plain')
    ops.numberer('RCM')
    ops.system('BandGeneral')
    ops.test('NormDispIncr', 1e-6, 100)
    ops.algorithm('Newton')
    ops.integrator('LoadControl', 1.0)
    ops.analysis('Static')
    ops.analyze(1)
    
    # Pushover
    ops.timeSeries('Linear', 2)
    ops.pattern('Plain', 2, 2)
    ops.load(3, 1, 0, 0)
    ops.load(4, 1, 0, 0)
    
    target_drift = 0.04
    target_disp = target_drift * H
    
    ops.integrator('DisplacementControl', 3, 1, target_disp/100)
    
    roof_disp = []
    base_shear = []
    
    for i in range(100):
        result = ops.analyze(1)
        if result != 0:
            print(f"分析在第{i}步失败")
            break
        roof_disp.append(ops.nodeDisp(3, 1))
        base_shear.append(-ops.nodeReaction(1, 1) - ops.nodeReaction(2, 1))
    
    print(f"最大基底剪力: {max(base_shear)/1000:.1f} kN")
    print(f"最大顶点位移: {max(roof_disp)*1000:.1f} mm")
    
    return roof_disp, base_shear


# ============================================================
# 模板6：地震时程分析
# ============================================================

def template_time_history(ground_motion, dt):
    """SDOF地震时程分析"""
    import openseespy.opensees as ops
    import numpy as np
    
    ops.wipe()
    ops.model('basic', '-ndm', 1, '-ndf', 1)
    
    # 参数
    m = 1.0
    k = 100.0
    zeta = 0.05
    
    # 模型
    ops.node(1, 0)
    ops.node(2, 0)
    ops.mass(2, m)
    
    ops.uniaxialMaterial('Elastic', 1, k)
    ops.element('zeroLength', 1, 1, 2, '-mat', 1, '-dir', 1, '-doRayleigh', 1)
    
    ops.fix(1, 1)
    
    # 阻尼
    omega = np.sqrt(k / m)
    alpha = 2 * zeta * omega
    ops.rayleigh(alpha, 0, 0, 0)
    
    # 地震输入
    ops.timeSeries('Path', 1, '-dt', dt, '-values', *ground_motion, '-factor', 1.0)
    ops.pattern('UniformExcitation', 1, 1, '-accel', 1)
    
    # 分析
    ops.constraints('Plain')
    ops.numberer('Plain')
    ops.system('BandGeneral')
    ops.test('NormDispIncr', 1e-6, 100)
    ops.algorithm('Newton')
    ops.integrator('Newmark', 0.5, 0.25)
    ops.analysis('Transient')
    
    # 时程
    n_steps = len(ground_motion)
    disp = []
    
    for i in range(n_steps):
        ops.analyze(1, dt)
        disp.append(ops.nodeDisp(2, 1))
    
    return np.array(disp)


# ============================================================
# 模板7：风电塔架
# ============================================================

def template_wind_tower():
    """风电塔架建模与模态分析"""
    import openseespy.opensees as ops
    import numpy as np
    
    ops.wipe()
    ops.model('basic', '-ndm', 2, '-ndf', 3)
    
    # 参数
    H = 140.0  # 总高度
    n_segments = 47
    D_base = 9.36
    D_top = 4.96
    E = 200e9
    rho = 8500
    top_mass = 863887
    
    # 几何变换
    ops.geomTransf('PDelta', 1)
    
    # 创建节点
    nodes = []
    segment_h = H / n_segments
    
    for i in range(n_segments + 1):
        y = i * segment_h
        ops.node(i+1, 0, y)
        nodes.append(i+1)
    
    # 顶部质量
    ops.mass(nodes[-1], top_mass, top_mass, 0)
    
    # 创建单元
    for i in range(n_segments):
        ratio = i / n_segments
        D = D_base - ratio * (D_base - D_top)
        t = 0.05 - ratio * 0.02
        
        A = np.pi * D * t
        I = np.pi * D**3 * t / 8
        
        ops.element('elasticBeamColumn', i+1, nodes[i], nodes[i+1], 
                   A, E, I, 1)
    
    # 边界
    ops.fix(1, 1, 1, 1)
    
    # 模态分析
    eigenvalues = ops.eigen(5)
    frequencies = [np.sqrt(ev) / (2 * np.pi) for ev in eigenvalues]
    periods = [1/f for f in frequencies]
    
    print("=== 风电塔架模态结果 ===")
    for i, (T, f) in enumerate(zip(periods, frequencies)):
        print(f"第{i+1}阶: T = {T:.3f} s, f = {f:.4f} Hz")
    
    return periods, frequencies


# ============================================================
# 主程序
# ============================================================

if __name__ == '__main__':
    print("=" * 60)
    print("OpenSeesPy 快速模板测试")
    print("=" * 60)
    
    print("\n1. 简支梁分析")
    template_simple_beam()
    
    print("\n2. 悬臂梁分析")
    template_cantilever_beam()
    
    print("\n3. SDOF系统")
    template_sdof()
    
    print("\n4. 多层框架模态")
    template_mdof_frame()
    
    print("\n5. Pushover分析")
    template_pushover()
    
    print("\n7. 风电塔架")
    template_wind_tower()
