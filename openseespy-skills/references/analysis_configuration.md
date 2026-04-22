# OpenSeesPy 分析配置参考

## 一、分析组件概述

OpenSees分析由以下组件构成：

```
Analysis
├── ConstraintHandler (约束处理)
├── DOFNumberer (自由度编号)
├── SystemOfEqn (方程求解器)
├── ConvergenceTest (收敛准则)
├── SolutionAlgorithm (求解算法)
├── Integrator (积分方案)
└── AnalysisType (分析类型)
```

---

## 二、约束处理器 (constraints)

```python
# Plain: 简单处理 (推荐大多数情况)
ops.constraints('Plain')

# Transformation: 变换法 (处理MP约束)
ops.constraints('Transformation')

# Lagrange: 拉格朗日乘子法
ops.constraints('Lagrange', multiplier=1.0)

# Penalty: 罚函数法
ops.constraints('Penalty', alphaSP=1e12, alphaMP=1e12)
```

**选择指南**：
| 类型 | 适用场景 | 优缺点 |
|------|----------|--------|
| Plain | 无MP约束或简单MP约束 | 计算快，兼容性好 |
| Transformation | 复杂MP约束 | 灵活，可能不稳定 |
| Lagrange | 接触问题 | 精确，增加方程规模 |
| Penalty | 近似约束 | 可能过约束 |

---

## 三、自由度编号器 (numberer)

```python
# Plain: 顺序编号
ops.numberer('Plain')

# RCM: 反向Cuthill-McKee (推荐)
ops.numberer('RCM')

# AMD: 近似最小度
ops.numberer('AMD')
```

**选择指南**：
- `RCM`：带宽优化，大多数情况推荐
- `AMD`：稀疏矩阵优化，大模型推荐
- `Plain`：简单模型或调试

---

## 四、方程求解器 (system)

```python
# BandGeneral: 带状一般矩阵 (推荐)
ops.system('BandGeneral')

# BandSPD: 带状对称正定矩阵
ops.system('BandSPD')

# ProfileSPD: 变带宽对称正定
ops.system('ProfileSPD')

# SparseGeneral: 稀疏一般矩阵
ops.system('SparseGeneral')

# SparseSPD: 稀疏对称正定
ops.system('SparseSPD')

# FullGeneral: 满矩阵 (调试用)
ops.system('FullGeneral')

# UmfPack: UMFPACK求解器
ops.system('UmfPack')

# Mumps: MUMPS并行求解器
ops.system('Mumps')
```

**选择指南**：
| 类型 | 适用模型规模 | 特点 |
|------|--------------|------|
| BandGeneral | 中小型 | 通用，稳定 |
| BandSPD | 中小型对称 | 比BandGeneral快 |
| UmfPack | 中大型 | 稀疏优化 |
| Mumps | 大型 | 并行计算 |

---

## 五、收敛准则 (test)

```python
# NormDispIncr: 位移增量范数 (推荐)
ops.test('NormDispIncr', tol, maxIter, printFlag=0, normType=2)

# 参数:
#   tol: 收敛容差 (1e-6 ~ 1e-4)
#   maxIter: 最大迭代次数
#   printFlag: 输出标志 (0=不输出, 1=输出)
#   normType: 范数类型 (2=欧几里得范数)

# NormUnbalance: 不平衡力范数
ops.test('NormUnbalance', tol, maxIter, printFlag)

# EnergyIncr: 能量增量
ops.test('EnergyIncr', tol, maxIter, printFlag)

# RelativeNormDispIncr: 相对位移增量范数
ops.test('RelativeNormDispIncr', tol, maxIter, printFlag)

# RelativeTotalNormDispIncr: 相对总位移增量范数
ops.test('RelativeTotalNormDispIncr', tol, maxIter, printFlag)

# FixedNumIter: 固定迭代次数
ops.test('FixedNumIter', maxIter, printFlag)
```

**选择指南**：
| 类型 | 适用场景 | 容差建议 |
|------|----------|----------|
| NormDispIncr | 通用，静力分析 | 1e-6 ~ 1e-8 |
| NormUnbalance | 力控制分析 | 1e-4 ~ 1e-6 |
| EnergyIncr | 能量收敛 | 1e-8 ~ 1e-10 |
| FixedNumIter | 调试、线性分析 | N/A |

---

## 六、求解算法 (algorithm)

```python
# Newton: 牛顿法 (推荐)
ops.algorithm('Newton')

# NewtonLineSearch: 线搜索牛顿法
ops.algorithm('NewtonLineSearch')

# ModifiedNewton: 修正牛顿法
ops.algorithm('ModifiedNewton')

# KrylovNewton: Krylov牛顿法 (收敛困难时)
ops.algorithm('KrylovNewton')

# Broyden: Broyden拟牛顿法
ops.algorithm('Broyden')

# BFGS: BFGS拟牛顿法
ops.algorithm('BFGS')

# SecantNewton: 割线牛顿法
ops.algorithm('SecantNewton')

# Linear: 线性算法
ops.algorithm('Linear')
```

**选择指南**：
| 算法 | 特点 | 适用场景 |
|------|------|----------|
| Newton | 切线刚度，收敛快 | 一般非线性 |
| ModifiedNewton | 初始刚度，稳定 | 收敛困难时 |
| KrylovNewton | Krylov子空间 | Newton失败时 |
| Broyden | 秩1更新 | 适度非线性 |
| BFGS | 秩2更新 | 适度非线性 |
| Linear | 无迭代 | 线性问题 |

---

## 七、积分方案 (integrator)

### 7.1 静力分析积分

```python
# LoadControl: 荷载控制
ops.integrator('LoadControl', dLambda, numIter=1, 
               minLambda=None, maxLambda=None)

# 参数:
#   dLambda: 荷载增量
#   numIter: 每步迭代次数
#   minLambda, maxLambda: 自适应步长限制

# DisplacementControl: 位移控制
ops.integrator('DisplacementControl', node, dof, incr, 
               numIter=1, minIncr=None, maxIncr=None)

# 参数:
#   node: 控制节点
#   dof: 控制自由度
#   incr: 位移增量

# MinUnbalDispNorm: 最小不平衡位移范数
ops.integrator('MinUnbalDispNorm', dLambda1, Jd=1)

# ArcLength: 弧长法
ops.integrator('ArcLength', s, alpha=1.0)
```

### 7.2 动力分析积分

```python
# Newmark: Newmark-β法 (推荐)
ops.integrator('Newmark', gamma, beta)

# 参数:
#   gamma = 0.5, beta = 0.25: 平均加速度法 (无条件稳定)
#   gamma = 0.5, beta = 0: 中心差分法 (条件稳定)

# HHT: HHT-α法
ops.integrator('HHT', alpha, gamma=0.5, beta=0.25)

# 参数:
#   alpha: 耗散参数 (-1/3 ~ 0)
#   alpha = 0: 退化为Newmark
#   alpha = -1/3: 最大数值耗散

# GeneralizedAlpha: 广义α法
ops.integrator('GeneralizedAlpha', alphaM, alphaF, 
               gamma=0.5, beta=0.25)

# Houbolt: Houbolt法
ops.integrator('Houbolt')

# Park: Park法
ops.integrator('Park')
```

**动力积分选择**：
| 方法 | 稳定性 | 数值耗散 | 适用场景 |
|------|--------|----------|----------|
| Newmark(0.5, 0.25) | 无条件稳定 | 无 | 一般动力分析 |
| Newmark(0.5, 0) | 条件稳定 | 无 | 显式分析 |
| HHT | 无条件稳定 | 可控 | 高频抑制 |
| GeneralizedAlpha | 无条件稳定 | 可控 | 高精度需求 |

---

## 八、分析类型 (analysis)

```python
# Static: 静力分析
ops.analysis('Static')

# Transient: 瞬态分析
ops.analysis('Transient')

# VariableTransient: 变步长瞬态分析
ops.analysis('VariableTransient')
```

---

## 九、常用配置模板

### 9.1 静力分析

```python
def setup_static_analysis():
    """标准静力分析配置"""
    ops.constraints('Plain')
    ops.numberer('RCM')
    ops.system('BandGeneral')
    ops.test('NormDispIncr', 1e-6, 100)
    ops.algorithm('Newton')
    ops.integrator('LoadControl', 1.0)
    ops.analysis('Static')

def setup_pushover_analysis(control_node, control_dof, target_disp, n_steps=100):
    """Pushover分析配置"""
    ops.constraints('Plain')
    ops.numberer('RCM')
    ops.system('BandGeneral')
    ops.test('NormDispIncr', 1e-6, 100)
    ops.algorithm('Newton')
    ops.integrator('DisplacementControl', control_node, control_dof, 
                   target_disp / n_steps)
    ops.analysis('Static')
```

### 9.2 动力分析

```python
def setup_dynamic_analysis(dt=0.01):
    """标准动力分析配置"""
    ops.constraints('Plain')
    ops.numberer('RCM')
    ops.system('BandGeneral')
    ops.test('NormDispIncr', 1e-4, 50)
    ops.algorithm('Newton')
    ops.integrator('Newmark', 0.5, 0.25)
    ops.analysis('Transient')

def setup_dynamic_analysis_with_damping(zeta, omega1, omega2):
    """带阻尼的动力分析"""
    # Rayleigh阻尼
    alpha = 2 * zeta * omega1 * omega2 / (omega1 + omega2)
    beta = 2 * zeta / (omega1 + omega2)
    ops.rayleigh(alpha, beta, 0, 0)
    
    # 分析配置
    setup_dynamic_analysis()
```

### 9.3 大变形分析

```python
def setup_large_deformation():
    """大变形分析配置"""
    ops.constraints('Plain')
    ops.numberer('RCM')
    ops.system('SparseGeneral')
    ops.test('RelativeNormDispIncr', 1e-6, 100)
    ops.algorithm('Newton')
    ops.integrator('DisplacementControl', 1, 1, 0.001)
    ops.analysis('Static')
```

### 9.4 收敛困难时的配置

```python
def setup_robust_analysis():
    """鲁棒分析配置 (收敛困难时)"""
    ops.constraints('Transformation')
    ops.numberer('RCM')
    ops.system('SparseGeneral')
    ops.test('NormDispIncr', 1e-4, 200)  # 放宽容差，增加迭代
    ops.algorithm('KrylovNewton')  # 更稳定的算法
    ops.integrator('DisplacementControl', 1, 1, 0.001)  # 小步长
    ops.analysis('Static')
```

---

## 十、分析执行

```python
# 单步分析
result = ops.analyze(numSteps)

# 返回值:
#   0: 成功
#   非0: 失败

# 带时间步的瞬态分析
result = ops.analyze(numSteps, dt)

# 重置分析
ops.reset()

# 擦除模型
ops.wipe()

# 获取当前时间
current_time = ops.getTime()

# 提交状态
ops.commit()

# 回滚到上次提交
ops.revertToStart()
ops.revertToLastCommit()
```

---

## 十一、模态分析

```python
# 特征值分析
eigenvalues = ops.eigen(numModes)

# 返回: 特征值列表 (圆频率的平方)

# 计算频率和周期
import numpy as np
omega = np.sqrt(eigenvalues)
frequencies = omega / (2 * np.pi)
periods = 1 / frequencies

# 模态属性
ops.modalProperties('-return')

# 响应谱分析
ops.responseSpectrumAnalysis(modeTags, dir, accel)
```

---

## 十二、调试技巧

### 12.1 收敛诊断

```python
# 打印收敛信息
ops.test('NormDispIncr', 1e-6, 100, 1)  # printFlag=1

# 检查模型
ops.printModel()
ops.printModel('-JSON')

# 获取节点响应
disp = ops.nodeDisp(nodeTag, dof)
vel = ops.nodeVel(nodeTag, dof)
accel = ops.nodeAccel(nodeTag, dof)

# 获取单元响应
force = ops.eleForce(eleTag)
deform = ops.eleDResponse(eleTag)
```

### 12.2 错误处理

```python
def safe_analyze(num_steps):
    """安全的分析执行"""
    for i in range(num_steps):
        result = ops.analyze(1)
        if result != 0:
            print(f"分析在第{i+1}步失败")
            
            # 尝试恢复策略
            ops.test('NormDispIncr', 1e-4, 100)  # 放宽容差
            result = ops.analyze(1)
            
            if result != 0:
                ops.algorithm('KrylovNewton')  # 切换算法
                result = ops.analyze(1)
            
            if result != 0:
                print("无法恢复，分析终止")
                return False
    
    return True
```
