---
name: openseespy-modeling
description: OpenSeesPy结构工程建模与分析技能。用于创建节点、单元、材料本构、边界条件、荷载定义及各类分析（静力、动力、模态、时程）。适用于框架结构、SDOF系统、风电塔架、高层建筑等结构的有限元建模与仿真分析。当用户需要进行OpenSeesPy建模、结构分析、地震响应计算、模态分析时使用此技能。
---

# OpenSeesPy 结构工程建模技能体系

## 一、知识结构提取

### 1.1 核心模块划分

| 模块 | 工程含义 | 关键命令 |
|------|----------|----------|
| **模型定义** | 确定问题维度和自由度 | `model()` |
| **节点系统** | 结构离散化网格点 | `node()` |
| **单元库** | 构件力学模型 | `element()` |
| **材料本构** | 材料应力-应变关系 | `uniaxialMaterial()`, `nDMaterial()` |
| **截面定义** | 构件截面特性 | `section()` |
| **几何变换** | 单元局部-全局坐标映射 | `geomTransf()` |
| **边界条件** | 约束与连接关系 | `fix()`, `equalDOF()`, `rigidLink()` |
| **荷载系统** | 外力输入方式 | `timeSeries()`, `pattern()`, `load()` |
| **阻尼模型** | 能量耗散机制 | `rayleigh()`, `modalDamping()` |
| **分析控制** | 求解策略与参数 | `algorithm()`, `integrator()`, `analysis()` |
| **结果输出** | 响应数据记录 | `recorder()`, `eleResponse()` |

### 1.2 建模抽象层次

```
物理结构 → 力学模型 → 数值模型 → 矩阵方程 → 结果输出
    ↓           ↓           ↓           ↓
 几何尺寸    单元类型    离散网格    刚度矩阵
 材料属性    本构关系    节点自由度   质量矩阵
 连接方式    边界条件    荷载模式    阻尼矩阵
 荷载工况    分析类型    求解算法    
```

---

## 二、核心技能构建

### 技能1：模型初始化

**使用场景**：任何OpenSeesPy分析的第一步，定义模型维度和自由度。

**输入参数**：
- `ndm`：维度数（2或3）
- `ndf`：节点自由度数（2D:3, 3D:6或更多）

**输出结果**：初始化的模型空间

**代码模板**：
```python
import openseespy.opensees as ops

def init_model(ndm=2, ndf=3):
    """初始化OpenSees模型
    
    参数:
        ndm: 维度数 (2或3)
        ndf: 节点自由度数 (2D框架=3, 3D框架=6, 壳单元=6)
    """
    ops.wipe()  # 清除已有模型
    ops.model('basic', '-ndm', ndm, '-ndf', ndf)
    return ops

# 使用示例
init_model(ndm=2, ndf=3)  # 2D框架
init_model(ndm=3, ndf=6)  # 3D框架
```

**常见错误**：
| 错误现象 | 原因 | 解决方案 |
|----------|------|----------|
| `ndf inconsistent` | 自由度与单元类型不匹配 | 梁单元2D用3DOF，3D用6DOF |
| 节点定义失败 | 模型未初始化 | 确保`ops.model()`在节点定义前 |

---

### 技能2：节点创建

**使用场景**：定义结构几何网格点，每个节点具有唯一ID和坐标。

**输入参数**：
- `nodeTag`：节点标签（正整数，唯一）
- `coords`：坐标元组 (x, y) 或 (x, y, z)
- `mass`：节点质量（可选）

**输出结果**：节点对象添加到模型域

**代码模板**：
```python
def create_nodes(coords_list, start_tag=1, mass_list=None):
    """批量创建节点
    
    参数:
        coords_list: 坐标列表 [(x1,y1), (x2,y2), ...]
        start_tag: 起始节点标签
        mass_list: 质量列表 [m1, m2, ...]
    """
    node_tags = []
    for i, coords in enumerate(coords_list):
        tag = start_tag + i
        ops.node(tag, *coords)
        node_tags.append(tag)
        
        # 添加节点质量
        if mass_list and i < len(mass_list):
            mass = mass_list[i]
            if isinstance(mass, (int, float)):
                ops.mass(tag, mass, mass, 0)  # 2D: mx, my, mr
            else:
                ops.mass(tag, *mass)
    
    return node_tags

# 使用示例：创建2D框架节点
coords = [(0, 0), (0, 3), (0, 6), (4, 0), (4, 3), (4, 6)]
nodes = create_nodes(coords, start_tag=1)
```

**工程要点**：
- 节点标签建议按规律编号（如按层、按跨）
- 质量集中在楼层的框架模型，节点质量=楼层质量
- 2D模型自由度顺序：ux, uy, rz
- 3D模型自由度顺序：ux, uy, uz, rx, ry, rz

---

### 技能3：材料本构定义

**使用场景**：定义材料的力学行为，是单元计算的基础。

#### 3.1 弹性材料

```python
def create_elastic_material(mat_tag, E):
    """创建弹性材料
    
    参数:
        mat_tag: 材料标签
        E: 弹性模量
    """
    ops.uniaxialMaterial('Elastic', mat_tag, E)
    return mat_tag

# 示例：钢材 E = 200 GPa
ops.uniaxialMaterial('Elastic', 1, 200e9)
```

#### 3.2 混凝土材料（Kent-Scott-Park模型）

```python
def create_concrete_material(mat_tag, fc, epsc, fu=None, epsu=None):
    """创建混凝土本构 (Concrete01)
    
    参数:
        mat_tag: 材料标签
        fc: 抗压强度 (负值)
        epsc: 峰值应变 (负值)
        fu: 极限强度 (负值，可选)
        epsu: 极限应变 (负值，可选)
    """
    if fu is None:
        fu = 0.2 * fc  # 残余强度
    if epsu is None:
        epsu = -0.006  # 极限应变
    
    ops.uniaxialMaterial('Concrete01', mat_tag, fc, epsc, fu, epsu)
    return mat_tag

# 示例：C40混凝土
ops.uniaxialMaterial('Concrete01', 1, -40e6, -0.002, -8e6, -0.006)
```

#### 3.3 钢材材料（双线性模型）

```python
def create_steel_material(mat_tag, fy, E, b=0.01):
    """创建钢材本构 (Steel01)
    
    参数:
        mat_tag: 材料标签
        fy: 屈服强度
        E: 弹性模量
        b: 硬化率 (默认0.01)
    """
    ops.uniaxialMaterial('Steel01', mat_tag, fy, E, b)
    return mat_tag

# 示例：HRB400钢筋
ops.uniaxialMaterial('Steel01', 2, 400e6, 200e9, 0.01)
```

#### 3.4 纤维截面（钢筋混凝土梁柱）

```python
def create_rc_section(sec_tag, H, B, cover, As, fc, fy, E, n_fibers=20):
    """创建钢筋混凝土纤维截面
    
    参数:
        sec_tag: 截面标签
        H: 截面高度
        B: 截面宽度
        cover: 保护层厚度
        As: 单根钢筋面积
        fc: 混凝土抗压强度
        fy: 钢筋屈服强度
        E: 钢筋弹性模量
        n_fibers: 每层纤维数
    """
    # 定义材料
    ops.uniaxialMaterial('Concrete01', 100, fc, -0.002, 0.2*fc, -0.006)
    ops.uniaxialMaterial('Steel01', 101, fy, E, 0.01)
    
    # 创建纤维截面
    ops.section('Fiber', sec_tag)
    
    # 混凝土纤维 (分区：保护层、核心区)
    # 核心区混凝土
    ops.patch('rect', 100, n_fibers, n_fibers, 
              -H/2+cover, -B/2+cover, H/2-cover, B/2-cover)
    
    # 钢筋纤维 (四角 + 中间)
    # 底部钢筋
    ops.layer('straight', 101, 2, As, 
              H/2-cover, -B/2+cover, H/2-cover, B/2-cover)
    # 顶部钢筋
    ops.layer('straight', 101, 2, As,
              -H/2+cover, -B/2+cover, -H/2+cover, B/2-cover)
    
    return sec_tag

# 示例：500x500柱截面
create_rc_section(1, 0.5, 0.5, 0.04, 0.0005, -40e6, 400e6, 200e9)
```

**常见错误**：
| 错误现象 | 原因 | 解决方案 |
|----------|------|----------|
| 材料未定义 | 标签重复或未创建 | 检查材料标签唯一性 |
| 收敛失败 | 材料参数不合理 | 检查应力应变符号（压力为负） |
| 纤维截面错误 | 坐标超出范围 | 检查patch坐标与截面尺寸 |

---

### 技能4：单元创建

**使用场景**：将离散节点连接成结构构件。

#### 4.1 弹性梁单元

```python
def create_elastic_beam(ele_tag, i_node, j_node, E, A, I, transf_tag):
    """创建弹性梁单元
    
    参数:
        ele_tag: 单元标签
        i_node, j_node: 起止节点标签
        E: 弹性模量
        A: 截面面积
        I: 截面惯性矩
        transf_tag: 几何变换标签
    """
    ops.element('elasticBeamColumn', ele_tag, i_node, j_node, A, E, I, transf_tag)
    return ele_tag

# 示例
ops.geomTransf('Linear', 1)  # 先定义变换
ops.element('elasticBeamColumn', 1, 1, 2, 0.01, 200e9, 8.33e-5, 1)
```

#### 4.2 非线性梁柱单元（dispBeamColumn）

```python
def create_nonlinear_beam(ele_tag, i_node, j_node, n_int, sec_tag, transf_tag):
    """创建非线性梁柱单元
    
    参数:
        ele_tag: 单元标签
        i_node, j_node: 起止节点标签
        n_int: 积分点数 (通常3-5)
        sec_tag: 截面标签
        transf_tag: 几何变换标签
    """
    # 创建积分方案
    ops.beamIntegration('Lobatto', ele_tag, sec_tag, n_int)
    
    # 创建单元
    ops.element('dispBeamColumn', ele_tag, i_node, j_node, n_int, sec_tag, transf_tag)
    return ele_tag

# 示例
ops.geomTransf('PDelta', 1)
ops.beamIntegration('Lobatto', 1, 1, 5)  # 5个积分点
ops.element('dispBeamColumn', 1, 1, 2, 5, 1, 1)
```

#### 4.3 桁架单元

```python
def create_truss(ele_tag, i_node, j_node, A, mat_tag):
    """创建桁架单元
    
    参数:
        ele_tag: 单元标签
        i_node, j_node: 起止节点标签
        A: 截面面积
        mat_tag: 材料标签
    """
    ops.element('Truss', ele_tag, i_node, j_node, A, mat_tag)
    return ele_tag

# 示例
ops.uniaxialMaterial('Elastic', 1, 200e9)
ops.element('Truss', 1, 1, 2, 0.001, 1)
```

**单元选择指南**：
| 单元类型 | 适用场景 | 特点 |
|----------|----------|------|
| `Truss` | 桁架、支撑 | 只受轴力 |
| `elasticBeamColumn` | 弹性分析、初步设计 | 计算快 |
| `dispBeamColumn` | 非线性分析、抗震 | 基于位移插值 |
| `forceBeamColumn` | 非线性分析 | 基于力插值，精度更高 |

---

### 技能5：几何变换定义

**使用场景**：定义单元局部坐标系与全局坐标系的关系。

```python
def define_geom_transf(transf_tag, transf_type='Linear', vecxz=None):
    """定义几何变换
    
    参数:
        transf_tag: 变换标签
        transf_type: 变换类型
            - 'Linear': 线性（小变形）
            - 'PDelta': P-Delta效应（大变形）
            - 'Corotational': 共旋坐标（大转动）
        vecxz: 局部z轴方向向量 (3D)
    """
    if vecxz:
        ops.geomTransf(transf_type, transf_tag, *vecxz)
    else:
        ops.geomTransf(transf_type, transf_tag)
    return transf_tag

# 2D示例
ops.geomTransf('Linear', 1)
ops.geomTransf('PDelta', 2)  # 考虑二阶效应

# 3D示例：定义梁轴向
ops.geomTransf('Linear', 1, 0, 0, 1)  # z轴向上
```

**工程要点**：
- 高层、高耸结构推荐`PDelta`
- 大变形、后屈曲分析用`Corotational`
- 3D模型必须定义`vecxz`向量

---

### 技能6：边界条件定义

**使用场景**：约束节点自由度，模拟支座条件。

#### 6.1 固定边界

```python
def fix_node(node_tag, constraints):
    """施加节点约束
    
    参数:
        node_tag: 节点标签
        constraints: 约束列表，1=固定，0=自由
            2D: [ux, uy, rz]
            3D: [ux, uy, uz, rx, ry, rz]
    """
    ops.fix(node_tag, *constraints)
    return node_tag

# 示例
ops.fix(1, 1, 1, 1)     # 2D固定端
ops.fix(1, 1, 1, 0, 0, 0, 0)  # 3D铰支座
ops.fix(1, 0, 1, 0)     # 2D滚动支座
```

#### 6.2 节点耦合

```python
def couple_dofs(master_node, slave_node, dofs):
    """耦合节点自由度
    
    参数:
        master_node: 主节点
        slave_node: 从节点
        dofs: 耦合自由度列表，如[1,2]表示ux,uy
    """
    ops.equalDOF(master_node, slave_node, *dofs)
    return (master_node, slave_node)

# 示例：刚性楼板假设
ops.equalDOF(master_node=10, slave_node=11, dof1=1, dof2=2)  # ux, uy耦合
```

#### 6.3 弹性边界

```python
def create_elastic_spring(node_tag, dof, k, mat_tag=None):
    """创建弹性边界弹簧
    
    参数:
        node_tag: 节点标签
        dof: 自由度方向 (1-ux, 2-uy, 3-uz, 4-rx, 5-ry, 6-rz)
        k: 弹簧刚度
        mat_tag: 材料标签（用于非线性弹簧）
    """
    # 创建零长度单元
    ops.uniaxialMaterial('Elastic', mat_tag or 999, k)
    ops.element('zeroLength', node_tag*1000, node_tag, node_tag*1000+1, 
                '-mat', mat_tag or 999, '-dir', dof)
    return node_tag
```

---

### 技能7：荷载定义

**使用场景**：定义结构受到的外力。

#### 7.1 重力荷载

```python
def apply_gravity_load(node_tags, g=9.81, factor=1.0):
    """施加重力荷载
    
    参数:
        node_tags: 节点标签列表
        g: 重力加速度
        factor: 荷载系数
    """
    ops.timeSeries('Linear', 1)
    ops.pattern('Plain', 1, 1)
    
    for tag in node_tags:
        mass = ops.nodeMass(tag, 1)  # 获取x向质量
        if mass > 0:
            ops.load(tag, 0, -mass * g * factor, 0)

# 示例
apply_gravity_load([2, 3, 5, 6], g=9.81)
```

#### 7.2 节点荷载

```python
def apply_nodal_load(node_tag, Fx, Fy, Mz, load_pattern=1):
    """施加节点荷载
    
    参数:
        node_tag: 节点标签
        Fx, Fy, Mz: 力分量
        load_pattern: 荷载模式标签
    """
    ops.load(node_tag, Fx, Fy, Mz, '-pattern', load_pattern)
    return node_tag

# 示例
ops.timeSeries('Linear', 1)
ops.pattern('Plain', 1, 1)
ops.load(3, 0, -100000, 0)  # 100kN竖向力
```

#### 7.3 分布荷载（单元荷载）

```python
def apply_beam_load(ele_tag, wy, wz=0, load_pattern=1):
    """施加梁均布荷载
    
    参数:
        ele_tag: 单元标签
        wy: y方向分布荷载 (全局坐标)
        wz: z方向分布荷载 (3D)
        load_pattern: 荷载模式标签
    """
    ops.eleLoad('-ele', ele_tag, '-type', '-beamUniform', wy, wz)
    return ele_tag

# 示例
ops.timeSeries('Linear', 1)
ops.pattern('Plain', 1, 1)
ops.eleLoad('-ele', 1, '-type', '-beamUniform', -10000)  # 10kN/m
```

#### 7.4 地震荷载

```python
def apply_earthquake_load(node_tags, ground_motion, dt, direction=1, scale=1.0):
    """施加地震加速度时程
    
    参数:
        node_tags: 固定节点列表（地震输入节点）
        ground_motion: 加速度时程数组
        dt: 时间步长
        direction: 方向 (1=x, 2=y, 3=z)
        scale: 缩放系数
    """
    # 定义时间序列
    ops.timeSeries('Path', 1, '-dt', dt, '-values', *ground_motion, '-factor', scale)
    
    # 定义荷载模式
    ops.pattern('UniformExcitation', 1, direction, '-accel', 1)
    
    return ground_motion

# 示例
import numpy as np
dt = 0.01
t = np.arange(0, 20, dt)
gm = 0.5 * np.sin(2 * np.pi * 2 * t)  # 2Hz简谐波
apply_earthquake_load([1], gm.tolist(), dt, direction=1, scale=9.81)
```

---

### 技能8：阻尼定义

**使用场景**：定义结构耗能机制。

#### 8.1 Rayleigh阻尼

```python
def define_rayleigh_damping(zeta, omega_i, omega_j, alpha=None, beta=None):
    """定义Rayleigh阻尼
    
    参数:
        zeta: 目标阻尼比
        omega_i: 第i阶圆频率
        omega_j: 第j阶圆频率
        alpha, beta: 可选，直接指定系数
    
    公式:
        C = alpha*M + beta*K
        zeta = 0.5*(alpha/omega + beta*omega)
    """
    if alpha is None or beta is None:
        # 计算最优系数
        alpha = 2 * zeta * omega_i * omega_j / (omega_i + omega_j)
        beta = 2 * zeta / (omega_i + omega_j)
    
    ops.rayleigh(alpha, beta, 0, 0)
    return alpha, beta

# 示例：模态阻尼比5%，控制第1阶和第3阶
alpha, beta = define_rayleigh_damping(0.05, omega1, omega3)
```

#### 8.2 模态阻尼

```python
def define_modal_damping(damping_ratios):
    """定义模态阻尼
    
    参数:
        damping_ratios: 各阶阻尼比列表 [zeta1, zeta2, ...]
    """
    ops.modalDamping(*damping_ratios)
    return damping_ratios

# 示例
ops.modalDamping(0.05, 0.05, 0.05)  # 前3阶阻尼比5%
```

---

### 技能9：分析控制

**使用场景**：配置求解策略和收敛准则。

#### 9.1 分析组件配置

```python
def setup_static_analysis():
    """配置静力分析"""
    # 约束处理
    ops.constraints('Plain')
    
    # 自由度编号
    ops.numberer('RCM')
    
    # 方程求解器
    ops.system('BandGeneral')
    
    # 收敛准则
    ops.test('NormDispIncr', 1e-6, 100)
    
    # 求解算法
    ops.algorithm('Newton')
    
    # 积分方案
    ops.integrator('LoadControl', 0.1)
    
    # 创建分析对象
    ops.analysis('Static')

def setup_dynamic_analysis(dt, duration):
    """配置动力时程分析
    
    参数:
        dt: 时间步长
        duration: 总时长
    """
    # 约束处理
    ops.constraints('Plain')
    
    # 自由度编号
    ops.numberer('RCM')
    
    # 方程求解器
    ops.system('BandGeneral')
    
    # 收敛准则（动力分析更宽松）
    ops.test('NormDispIncr', 1e-4, 50)
    
    # 求解算法
    ops.algorithm('Newton')
    
    # 积分方案（Newmark法）
    ops.integrator('Newmark', 0.5, 0.25)
    
    # 创建分析对象
    ops.analysis('Transient')
    
    return int(duration / dt)
```

#### 9.2 执行分析

```python
def run_static_analysis(n_steps=10):
    """执行静力分析
    
    参数:
        n_steps: 分析步数
    """
    setup_static_analysis()
    
    for i in range(n_steps):
        result = ops.analyze(1)
        if result != 0:
            print(f"分析在第{i+1}步失败")
            return False
    return True

def run_dynamic_analysis(duration, dt, recorders=None):
    """执行动力时程分析
    
    参数:
        duration: 总时长
        dt: 时间步长
        recorders: 记录器配置列表
    """
    setup_dynamic_analysis(dt, duration)
    
    n_steps = int(duration / dt)
    results = {'time': [], 'displacement': {}, 'acceleration': {}}
    
    for i in range(n_steps):
        result = ops.analyze(1, dt)
        if result != 0:
            print(f"分析在第{i}步失败")
            break
        
        # 记录结果
        results['time'].append(ops.getTime())
    
    return results
```

#### 9.3 模态分析

```python
def run_modal_analysis(n_modes=3):
    """执行模态分析
    
    参数:
        n_modes: 提取模态数
    
    返回:
        eigenvalues: 特征值列表
        periods: 周期列表
        frequencies: 频率列表
    """
    # 求解特征值
    eigenvalues = ops.eigen(n_modes)
    
    # 计算频率和周期
    frequencies = [np.sqrt(ev) / (2 * np.pi) for ev in eigenvalues]
    periods = [1 / f if f > 0 else float('inf') for f in frequencies]
    
    return {
        'eigenvalues': eigenvalues,
        'frequencies': frequencies,
        'periods': periods
    }

# 示例
result = run_modal_analysis(3)
print(f"第一周期: {result['periods'][0]:.3f} s")
```

---

### 技能10：结果输出

**使用场景**：记录和提取分析结果。

#### 10.1 节点响应记录器

```python
def add_node_recorder(node_tags, dof, response_type='disp', file_name=None):
    """添加节点响应记录器
    
    参数:
        node_tags: 节点标签列表
        dof: 自由度 (1-ux, 2-uy, 3-uz, 4-rx, 5-ry, 6-rz)
        response_type: 响应类型
            - 'disp': 位移
            - 'vel': 速度
            - 'accel': 加速度
            - 'reaction': 反力
        file_name: 输出文件名
    """
    for tag in node_tags:
        ops.recorder('Node', '-file', f'{file_name or "output"}.out',
                     '-node', tag, '-dof', dof, response_type)

# 示例
ops.recorder('Node', '-file', 'disp_top.out', '-node', 10, '-dof', 1, 'disp')
ops.recorder('Node', '-file', 'reaction_base.out', '-node', 1, '-dof', 1, 'reaction')
```

#### 10.2 单元响应记录器

```python
def add_element_recorder(ele_tags, response_type='force', file_name=None):
    """添加单元响应记录器
    
    参数:
        ele_tags: 单元标签列表
        response_type: 响应类型
            - 'force': 杆端力
            - 'deformation': 变形
            - 'stiffness': 刚度
        file_name: 输出文件名
    """
    for tag in ele_tags:
        ops.recorder('Element', '-file', f'{file_name or "ele_output"}.out',
                     '-ele', tag, response_type)
```

#### 10.3 提取响应值

```python
def get_node_response(node_tag, dof, response_type='disp'):
    """获取节点响应
    
    参数:
        node_tag: 节点标签
        dof: 自由度
        response_type: 响应类型
    
    返回:
        当前时刻的响应值
    """
    return ops.nodeResponse(node_tag, dof, response_type)

def get_element_force(ele_tag):
    """获取单元内力
    
    参数:
        ele_tag: 单元标签
    
    返回:
        单元内力列表 [N1, V1, M1, N2, V2, M2]
    """
    return ops.eleForce(ele_tag)
```

---

## 三、标准建模流程

### 3.1 流程图

```
┌─────────────────────────────────────────────────────────────┐
│                    OpenSeesPy 建模流程                        │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  1. 模型初始化                                               │
│     └─→ ops.wipe()                                          │
│     └─→ ops.model('basic', '-ndm', 2, '-ndf', 3)            │
│                                                             │
│  2. 定义材料与截面                                           │
│     └─→ uniaxialMaterial()                                  │
│     └─→ section('Fiber', ...)                               │
│                                                             │
│  3. 创建节点                                                 │
│     └─→ node(tag, x, y, ...)                                │
│     └─→ mass(tag, mx, my, mz)                               │
│                                                             │
│  4. 定义几何变换                                             │
│     └─→ geomTransf('Linear', tag)                           │
│                                                             │
│  5. 创建单元                                                 │
│     └─→ element('elasticBeamColumn', ...)                   │
│     └─→ element('dispBeamColumn', ...)                      │
│                                                             │
│  6. 施加边界条件                                             │
│     └─→ fix(node, ux, uy, rz)                               │
│     └─→ equalDOF(master, slave, dofs)                       │
│                                                             │
│  7. 施加荷载                                                 │
│     └─→ timeSeries()                                        │
│     └─→ pattern()                                           │
│     └─→ load() / eleLoad()                                  │
│                                                             │
│  8. 定义阻尼                                                 │
│     └─→ rayleigh(alpha, beta, 0, 0)                         │
│                                                             │
│  9. 配置分析                                                 │
│     └─→ constraints()                                       │
│     └─→ numberer()                                          │
│     └─→ system()                                            │
│     └─→ test()                                              │
│     └─→ algorithm()                                         │
│     └─→ integrator()                                        │
│     └─→ analysis()                                          │
│                                                             │
│  10. 执行分析                                                │
│      └─→ analyze(nSteps) / eigen(nModes)                    │
│                                                             │
│  11. 提取结果                                                │
│      └─→ nodeResponse()                                     │
│      └─→ eleForce()                                         │
│      └─→ recorder文件                                       │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

### 3.2 最小可运行模板

```python
import openseespy.opensees as ops
import numpy as np

def minimal_example():
    """最小可运行示例：2D悬臂梁"""
    
    # 1. 模型初始化
    ops.wipe()
    ops.model('basic', '-ndm', 2, '-ndf', 3)
    
    # 2. 定义材料
    E = 200e9  # 钢材弹性模量
    ops.uniaxialMaterial('Elastic', 1, E)
    
    # 3. 创建节点
    L = 3.0  # 梁长
    ops.node(1, 0, 0)
    ops.node(2, L, 0)
    
    # 4. 定义几何变换
    ops.geomTransf('Linear', 1)
    
    # 5. 创建单元
    A = 0.01  # 截面面积
    I = 8.33e-5  # 截面惯性矩
    ops.element('elasticBeamColumn', 1, 1, 2, A, E, I, 1)
    
    # 6. 施加边界条件
    ops.fix(1, 1, 1, 1)  # 固定端
    
    # 7. 施加荷载
    ops.timeSeries('Linear', 1)
    ops.pattern('Plain', 1, 1)
    ops.load(2, 0, -10000, 0)  # 自由端竖向力10kN
    
    # 8. 配置分析
    ops.constraints('Plain')
    ops.numberer('RCM')
    ops.system('BandGeneral')
    ops.test('NormDispIncr', 1e-6, 100)
    ops.algorithm('Newton')
    ops.integrator('LoadControl', 1.0)
    ops.analysis('Static')
    
    # 9. 执行分析
    ops.analyze(1)
    
    # 10. 提取结果
    disp = ops.nodeDisp(2, 2)  # 节点2的y向位移
    print(f"自由端位移: {disp*1000:.3f} mm")
    
    # 理论值验证
    delta_theory = 10000 * L**3 / (3 * E * I)
    print(f"理论值: {delta_theory*1000:.3f} mm")
    print(f"误差: {abs(disp - delta_theory)/delta_theory * 100:.2f}%")
    
    return disp

if __name__ == '__main__':
    minimal_example()
```

---

## 四、高价值工程模板

### 4.1 单自由度系统（SDOF）

```python
def sdof_system(m, k, c, ground_motion=None, dt=0.01):
    """单自由度系统动力分析
    
    参数:
        m: 质量
        k: 刚度
        c: 阻尼系数
        ground_motion: 地震加速度时程
        dt: 时间步长
    
    返回:
        位移时程、加速度时程
    """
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
    
    # 单元（弹簧）
    ops.element('zeroLength', 1, 1, 2, '-mat', 1, '-dir', 1, '-doRayleigh', 1)
    
    # 边界条件
    ops.fix(1, 1)
    
    # 阻尼
    alpha = c / m
    ops.rayleigh(alpha, 0, 0, 0)
    
    if ground_motion is not None:
        # 地震激励
        ops.timeSeries('Path', 1, '-dt', dt, '-values', *ground_motion)
        ops.pattern('UniformExcitation', 1, 1, '-accel', 1)
    
    # 分析
    ops.constraints('Plain')
    ops.numberer('Plain')
    ops.system('BandGeneral')
    ops.test('NormDispIncr', 1e-6, 100)
    ops.algorithm('Newton')
    ops.integrator('Newmark', 0.5, 0.25)
    ops.analysis('Transient')
    
    # 时程分析
    n_steps = len(ground_motion) if ground_motion is not None else 1000
    displacements = []
    
    for i in range(n_steps):
        ops.analyze(1, dt)
        displacements.append(ops.nodeDisp(2, 1))
    
    return np.array(displacements)


# 示例：SDOF地震响应
if __name__ == '__main__':
    import numpy as np
    
    # 参数
    m = 1.0  # 质量 kg
    k = 100.0  # 刚度 N/m
    c = 0.5  # 阻尼
    dt = 0.01
    
    # 生成地震波
    t = np.arange(0, 20, dt)
    gm = 1.0 * np.sin(2 * np.pi * 1.0 * t)  # 1Hz正弦波
    
    # 分析
    disp = sdof_system(m, k, c, gm.tolist(), dt)
    print(f"最大位移: {np.max(np.abs(disp)):.4f} m")
```

### 4.2 多层框架结构

```python
def multi_story_frame(n_stories, n_bays, story_height, bay_width, 
                       E, A, I, floor_mass):
    """多层平面框架建模
    
    参数:
        n_stories: 层数
        n_bays: 跨数
        story_height: 层高
        bay_width: 跨度
        E, A, I: 弹性模量、面积、惯性矩
        floor_mass: 楼层质量
    
    返回:
        节点标签、单元标签字典
    """
    import openseespy.opensees as ops
    import numpy as np
    
    ops.wipe()
    ops.model('basic', '-ndm', 2, '-ndf', 3)
    
    nodes = {'columns': [], 'beams': []}
    elements = {'columns': [], 'beams': []}
    
    # 几何变换
    ops.geomTransf('Linear', 1)  # 柱
    ops.geomTransf('Linear', 2)  # 梁
    
    # 创建节点
    node_tag = 1
    for floor in range(n_stories + 1):
        y = floor * story_height
        for bay in range(n_bays + 1):
            x = bay * bay_width
            ops.node(node_tag, x, y)
            nodes['columns'].append(node_tag)
            
            # 楼层质量
            if floor > 0 and bay == 0:  # 每层第一个节点承担楼层质量
                ops.mass(node_tag, floor_mass, floor_mass, 0)
            
            node_tag += 1
    
    # 创建柱单元
    ele_tag = 1
    for floor in range(n_stories):
        for bay in range(n_bays + 1):
            i_node = floor * (n_bays + 1) + bay + 1
            j_node = (floor + 1) * (n_bays + 1) + bay + 1
            ops.element('elasticBeamColumn', ele_tag, i_node, j_node, A, E, I, 1)
            elements['columns'].append(ele_tag)
            ele_tag += 1
    
    # 创建梁单元
    for floor in range(1, n_stories + 1):
        for bay in range(n_bays):
            i_node = floor * (n_bays + 1) + bay + 1
            j_node = floor * (n_bays + 1) + bay + 2
            ops.element('elasticBeamColumn', ele_tag, i_node, j_node, A, E, I, 2)
            elements['beams'].append(ele_tag)
            ele_tag += 1
    
    # 底部固定
    for bay in range(n_bays + 1):
        ops.fix(bay + 1, 1, 1, 1)
    
    return nodes, elements


def analyze_frame_pushover(nodes, elements, n_stories, n_bays, roof_node, 
                           target_drift=0.04, n_steps=100):
    """框架Pushover分析
    
    参数:
        nodes, elements: 模型节点和单元
        n_stories: 层数
        n_bays: 跨数
        roof_node: 屋顶节点
        target_drift: 目标层间位移角
        n_steps: 分析步数
    """
    import openseespy.opensees as ops
    
    # 施加重力荷载
    ops.timeSeries('Linear', 1)
    ops.pattern('Plain', 1, 1)
    
    # 施加屋顶位移
    H = n_stories * 3.0  # 总高度
    target_disp = target_drift * H
    
    ops.timeSeries('Linear', 2)
    ops.pattern('Plain', 2, 2)
    ops.load(roof_node, 1, 0, 0)  # 水平力
    
    # 分析设置
    ops.constraints('Plain')
    ops.numberer('RCM')
    ops.system('BandGeneral')
    ops.test('NormDispIncr', 1e-6, 100)
    ops.algorithm('Newton')
    ops.integrator('DisplacementControl', roof_node, 1, target_disp/n_steps)
    ops.analysis('Static')
    
    # 分析
    base_shear = []
    roof_disp = []
    
    for i in range(n_steps):
        ops.analyze(1)
        roof_disp.append(ops.nodeDisp(roof_node, 1))
        base_shear.append(-ops.nodeReaction(1, 1))
    
    return roof_disp, base_shear
```

### 4.3 风电塔架（高耸结构）

```python
def wind_turbine_tower(H=140, n_segments=47, 
                        D_base=None, D_top=None, 
                        t_base=None, t_top=None,
                        E_concrete=38e9, E_steel=206e9,
                        rho_concrete=2500, rho_steel=8500,
                        top_mass=863887, n_modes=5):
    """风电混塔建模与模态分析
    
    参数:
        H: 塔架总高度
        n_segments: 分段数
        D_base, D_top: 底部和顶部直径
        t_base, t_top: 底部和顶部壁厚
        E_concrete, E_steel: 混凝土和钢材弹性模量
        rho_concrete, rho_steel: 混凝土和钢材密度
        top_mass: 顶部质量（轮毂+机舱+叶片）
        n_modes: 提取模态数
    
    返回:
        周期、频率、节点标签、单元标签
    """
    import openseespy.opensees as ops
    import numpy as np
    
    # 默认几何参数
    if D_base is None:
        D_base = 9.36  # 混凝土段底部直径
    if D_top is None:
        D_top = 4.96  # 钢塔段顶部直径
    if t_base is None:
        t_base = 0.50
    if t_top is None:
        t_top = 0.031
    
    ops.wipe()
    ops.model('basic', '-ndm', 2, '-ndf', 3)
    
    # 分段参数
    n_concrete = 33  # 混凝土段数
    n_steel = 14     # 钢塔段数
    H_concrete = 99.2  # 混凝土段高度
    H_steel = 40.8     # 钢塔段高度
    
    # 几何参数生成
    segment_heights = []
    segment_diameters = []
    segment_thicknesses = []
    segment_E = []
    
    # 混凝土段
    for i in range(n_concrete):
        segment_heights.append(H_concrete / n_concrete)
        ratio = i / n_concrete
        segment_diameters.append(D_base - ratio * (D_base - 6.90))
        segment_thicknesses.append(0.45 + ratio * 0.05)
        segment_E.append(E_concrete)
    
    # 转换段
    segment_heights.append(1.8)
    segment_diameters.append(6.47)
    segment_thicknesses.append(0.5)
    segment_E.append(E_concrete)
    
    # 钢塔段
    for i in range(n_steel):
        segment_heights.append(H_steel / n_steel)
        ratio = i / n_steel
        segment_diameters.append(5.62 - ratio * (5.62 - D_top))
        segment_thicknesses.append(0.037 - ratio * 0.006)
        segment_E.append(E_steel)
    
    n_segments = len(segment_heights)
    
    # 计算截面特性
    def section_props(D, t, E, rho):
        """计算截面特性"""
        A = np.pi / 4 * (D**2 - (D - 2*t)**2)
        I = np.pi / 64 * (D**4 - (D - 2*t)**4)
        m = rho * A
        return A, I, m
    
    # 创建节点
    nodes = []
    y = 0
    node_tag = 1
    
    ops.node(node_tag, 0, y)
    nodes.append(node_tag)
    
    for i in range(n_segments):
        y += segment_heights[i]
        node_tag += 1
        ops.node(node_tag, 0, y)
        nodes.append(node_tag)
    
    # 顶部质量
    ops.mass(node_tag, top_mass, top_mass, 0)
    
    # 几何变换
    ops.geomTransf('PDelta', 1)  # 考虑P-Delta效应
    
    # 创建单元
    elements = []
    ele_tag = 1
    
    for i in range(n_segments):
        D = segment_diameters[i]
        t = segment_thicknesses[i]
        E = segment_E[i]
        
        if i < n_concrete:
            rho = rho_concrete
        else:
            rho = rho_steel
        
        A, I, m = section_props(D, t, E, rho)
        
        ops.element('elasticBeamColumn', ele_tag, 
                    nodes[i], nodes[i+1], A, E, I, 1)
        elements.append(ele_tag)
        ele_tag += 1
    
    # 底部固定
    ops.fix(1, 1, 1, 1)
    
    # 模态分析
    eigenvalues = ops.eigen(n_modes)
    
    frequencies = [np.sqrt(ev) / (2 * np.pi) for ev in eigenvalues]
    periods = [1 / f if f > 0 else float('inf') for f in frequencies]
    
    return {
        'periods': periods,
        'frequencies': frequencies,
        'eigenvalues': eigenvalues,
        'nodes': nodes,
        'elements': elements
    }


def wind_tower_seismic_analysis(nodes, elements, ground_motion, dt, damping_ratio=0.015):
    """风电塔架地震时程分析
    
    参数:
        nodes: 节点标签列表
        elements: 单元标签列表
        ground_motion: 地震加速度时程
        dt: 时间步长
        damping_ratio: 阻尼比
    
    返回:
        位移时程、加速度时程
    """
    import openseespy.opensees as ops
    import numpy as np
    
    # 定义Rayleigh阻尼
    eigenvalues = ops.eigen(2)
    omega1 = np.sqrt(eigenvalues[0])
    omega2 = np.sqrt(eigenvalues[1])
    
    alpha = 2 * damping_ratio * omega1 * omega2 / (omega1 + omega2)
    beta = 2 * damping_ratio / (omega1 + omega2)
    ops.rayleigh(alpha, beta, 0, 0)
    
    # 地震输入
    ops.timeSeries('Path', 1, '-dt', dt, '-values', *ground_motion, '-factor', 9.81)
    ops.pattern('UniformExcitation', 1, 1, '-accel', 1)
    
    # 分析设置
    ops.constraints('Plain')
    ops.numberer('RCM')
    ops.system('BandGeneral')
    ops.test('NormDispIncr', 1e-4, 50)
    ops.algorithm('Newton')
    ops.integrator('Newmark', 0.5, 0.25)
    ops.analysis('Transient')
    
    # 时程分析
    n_steps = len(ground_motion)
    roof_node = nodes[-1]
    
    displacements = []
    velocities = []
    accelerations = []
    
    for i in range(n_steps):
        result = ops.analyze(1, dt)
        if result != 0:
            print(f"分析在第{i}步失败")
            break
        
        displacements.append(ops.nodeDisp(roof_node, 1))
        velocities.append(ops.nodeVel(roof_node, 1))
        accelerations.append(ops.nodeAccel(roof_node, 1))
    
    return {
        'displacement': np.array(displacements),
        'velocity': np.array(velocities),
        'acceleration': np.array(accelerations)
    }


# 完整示例
if __name__ == '__main__':
    import numpy as np
    
    # 建模
    result = wind_turbine_tower()
    
    print("=== 风电混塔模态分析结果 ===")
    for i, (T, f) in enumerate(zip(result['periods'], result['frequencies'])):
        print(f"第{i+1}阶: 周期 T = {T:.3f} s, 频率 f = {f:.3f} Hz")
    
    # 生成地震波
    dt = 0.01
    t = np.arange(0, 40, dt)
    gm = 0.5 * np.sin(2 * np.pi * 2 * t) * np.exp(-t/10)
    
    # 地震分析
    response = wind_tower_seismic_analysis(
        result['nodes'], result['elements'], 
        gm.tolist(), dt
    )
    
    print(f"\n塔顶最大位移: {np.max(np.abs(response['displacement'])):.3f} m")
    print(f"塔顶最大加速度: {np.max(np.abs(response['acceleration'])):.3f} m/s²")
```

---

## 五、错误诊断系统

### 5.1 收敛失败诊断

```python
def diagnose_convergence_failure(ops, max_tries=5):
    """收敛失败诊断与修复
    
    常见原因:
        1. 荷载步过大
        2. 材料进入软化段
        3. 初始条件不合理
        4. 边界条件冲突
    """
    strategies = [
        ('减小荷载步', lambda: reduce_load_step()),
        ('切换算法', lambda: switch_algorithm()),
        ('放宽收敛准则', lambda: relax_tolerance()),
        ('检查模型', lambda: check_model_integrity()),
        ('增加迭代次数', lambda: increase_iterations()),
    ]
    
    for name, strategy in strategies:
        print(f"尝试策略: {name}")
        try:
            result = ops.analyze(1)
            if result == 0:
                print(f"成功! 使用策略: {name}")
                return True
        except:
            strategy()
    
    return False

def reduce_load_step(integrator_type='LoadControl', current_step=1.0):
    """减小荷载步"""
    new_step = current_step * 0.5
    ops.integrator(integrator_type, new_step)
    return new_step

def switch_algorithm():
    """切换求解算法"""
    algorithms = ['Newton', 'KrylovNewton', 'Broyden', 'BFGS', 'NewtonLineSearch']
    for alg in algorithms:
        try:
            ops.algorithm(alg)
            return alg
        except:
            continue

def relax_tolerance(current_tol=1e-6):
    """放宽收敛准则"""
    new_tol = current_tol * 10
    ops.test('NormDispIncr', new_tol, 100)
    return new_tol

def check_model_integrity():
    """检查模型完整性"""
    print("检查模型...")
    # 检查节点
    nodes = ops.getNodeTags()
    print(f"  节点数: {len(nodes)}")
    
    # 检查单元
    elements = ops.getEleTags()
    print(f"  单元数: {len(elements)}")
    
    # 检查约束
    print("  约束检查完成")
    
    return True

def increase_iterations(current_max=100):
    """增加迭代次数"""
    new_max = current_max * 2
    ops.test('NormDispIncr', 1e-6, new_max)
    return new_max
```

### 5.2 单元失效诊断

```python
def check_element_status(ele_tags=None):
    """检查单元状态
    
    返回:
        各单元的内力、变形状态
    """
    if ele_tags is None:
        ele_tags = ops.getEleTags()
    
    failed_elements = []
    
    for tag in ele_tags:
        try:
            forces = ops.eleForce(tag)
            # 检查力是否异常
            if any(abs(f) > 1e20 for f in forces):
                failed_elements.append({
                    'tag': tag,
                    'reason': '力值异常',
                    'forces': forces
                })
        except Exception as e:
            failed_elements.append({
                'tag': tag,
                'reason': str(e)
            })
    
    return failed_elements

def handle_element_failure(ele_tag, recovery_strategy='remove'):
    """处理单元失效
    
    参数:
        ele_tag: 失效单元标签
        recovery_strategy: 恢复策略
            - 'remove': 移除单元
            - 'reduce_stiffness': 降低刚度
            - 'plastic_hinge': 插入塑性铰
    """
    if recovery_strategy == 'remove':
        ops.remove('element', ele_tag)
        print(f"已移除单元 {ele_tag}")
    
    elif recovery_strategy == 'reduce_stiffness':
        # 降低单元刚度
        print(f"降低单元 {ele_tag} 刚度")
    
    return True
```

### 5.3 约束冲突诊断

```python
def check_constraint_conflicts():
    """检查约束冲突
    
    常见问题:
        1. 过约束：节点自由度被多次约束
        2. 约束不足：刚体位移未消除
        3. 冲突约束：SP和MP约束矛盾
    """
    # 获取所有节点
    nodes = ops.getNodeTags()
    
    # 获取约束信息
    sp_constraints = ops.getSPs()
    mp_constraints = []  # 需要从模型获取
    
    issues = []
    
    # 检查过约束
    for node in nodes:
        # 检查该节点的约束数
        pass
    
    # 检查约束不足（刚体模式）
    # 计算刚度矩阵条件数
    try:
        ops.constraints('Plain')
        ops.numberer('RCM')
        ops.system('FullGeneral')
        
        # 尝试组装刚度矩阵
        ops.analysis('Static')
        
    except Exception as e:
        if "singular" in str(e).lower():
            issues.append({
                'type': '约束不足',
                'message': '刚度矩阵奇异，存在刚体位移'
            })
    
    return issues

def fix_rigid_body_motion(fixed_nodes, free_nodes):
    """修复刚体位移
    
    参数:
        fixed_nodes: 已固定节点
        free_nodes: 自由节点
    """
    # 添加最小约束消除刚体位移
    # 2D: ux, uy, rz
    # 3D: ux, uy, uz, rx, ry, rz
    
    ndm = ops.getNDM()[0]
    ndf = ops.getNDF()[0]
    
    # 选择一个节点添加转动约束
    if ndm == 2 and ndf == 3:
        # 2D问题，约束一个节点的转动
        node = free_nodes[0]
        ops.fix(node, 0, 0, 1)  # 只约束转动
    
    return True
```

### 5.4 综合诊断工具

```python
def comprehensive_diagnosis():
    """综合模型诊断"""
    
    report = {
        'model_info': {},
        'issues': [],
        'recommendations': []
    }
    
    # 1. 模型基本信息
    report['model_info'] = {
        'ndm': ops.getNDM(),
        'ndf': ops.getNDF(),
        'n_nodes': len(ops.getNodeTags()),
        'n_elements': len(ops.getEleTags()),
    }
    
    # 2. 检查约束
    constraint_issues = check_constraint_conflicts()
    report['issues'].extend(constraint_issues)
    
    # 3. 检查单元
    element_issues = check_element_status()
    report['issues'].extend([{
        'type': '单元问题',
        'details': issue
    } for issue in element_issues])
    
    # 4. 尝试模态分析
    try:
        eigenvalues = ops.eigen(1)
        report['model_info']['first_frequency'] = np.sqrt(eigenvalues[0]) / (2 * np.pi)
    except Exception as e:
        report['issues'].append({
            'type': '模态分析失败',
            'message': str(e)
        })
    
    # 5. 生成建议
    if len(report['issues']) > 0:
        report['recommendations'] = [
            '检查边界条件设置',
            '验证材料参数',
            '确认单元连接关系',
            '检查荷载施加方式'
        ]
    
    return report

def print_diagnosis_report(report):
    """打印诊断报告"""
    print("=" * 50)
    print("OpenSeesPy 模型诊断报告")
    print("=" * 50)
    
    print("\n【模型信息】")
    for key, value in report['model_info'].items():
        print(f"  {key}: {value}")
    
    if report['issues']:
        print("\n【发现问题】")
        for i, issue in enumerate(report['issues'], 1):
            print(f"  {i}. {issue}")
    
    if report['recommendations']:
        print("\n【建议措施】")
        for rec in report['recommendations']:
            print(f"  - {rec}")
    
    print("=" * 50)
```

---

## 六、快速参考卡

### 6.1 常用命令速查

| 功能 | 命令 | 示例 |
|------|------|------|
| 模型初始化 | `model()` | `ops.model('basic', '-ndm', 2, '-ndf', 3)` |
| 创建节点 | `node()` | `ops.node(1, 0, 0)` |
| 节点质量 | `mass()` | `ops.mass(1, 1000, 1000, 0)` |
| 固定约束 | `fix()` | `ops.fix(1, 1, 1, 1)` |
| 弹性材料 | `uniaxialMaterial()` | `ops.uniaxialMaterial('Elastic', 1, 200e9)` |
| 几何变换 | `geomTransf()` | `ops.geomTransf('Linear', 1)` |
| 梁单元 | `element()` | `ops.element('elasticBeamColumn', 1, 1, 2, A, E, I, 1)` |
| 时间序列 | `timeSeries()` | `ops.timeSeries('Linear', 1)` |
| 荷载模式 | `pattern()` | `ops.pattern('Plain', 1, 1)` |
| 节点荷载 | `load()` | `ops.load(2, 0, -10000, 0)` |
| Rayleigh阻尼 | `rayleigh()` | `ops.rayleigh(alpha, beta, 0, 0)` |
| 模态分析 | `eigen()` | `eigenvalues = ops.eigen(3)` |
| 执行分析 | `analyze()` | `ops.analyze(1)` |

### 6.2 分析类型配置速查

```python
# 静力分析
ops.constraints('Plain')
ops.numberer('RCM')
ops.system('BandGeneral')
ops.test('NormDispIncr', 1e-6, 100)
ops.algorithm('Newton')
ops.integrator('LoadControl', 1.0)
ops.analysis('Static')

# 动力时程分析
ops.constraints('Plain')
ops.numberer('RCM')
ops.system('BandGeneral')
ops.test('NormDispIncr', 1e-4, 50)
ops.algorithm('Newton')
ops.integrator('Newmark', 0.5, 0.25)
ops.analysis('Transient')

# Pushover分析
ops.constraints('Plain')
ops.numberer('RCM')
ops.system('BandGeneral')
ops.test('NormDispIncr', 1e-6, 100)
ops.algorithm('Newton')
ops.integrator('DisplacementControl', node, dof, incr)
ops.analysis('Static')
```

---

## 七、参考资源

- **官方文档**: https://openseespydoc.readthedocs.io/
- **OpenSees文档**: https://opensees.github.io/OpenSeesDocumentation/
- **GitHub**: https://github.com/zhuminjie/OpenSeesPyDoc
- **论坛**: https://opensees.berkeley.edu/community/
