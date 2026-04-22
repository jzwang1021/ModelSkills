# OpenSeesPy 材料与单元参考手册

## 一、单轴材料 (uniaxialMaterial)

### 1.1 弹性材料

```python
ops.uniaxialMaterial('Elastic', matTag, E, eta=0, eneg=E)

# 参数:
#   matTag: 材料标签
#   E: 弹性模量
#   eta: 粘滞阻尼系数 (可选)
#   eneg: 负向弹性模量 (可选)

# 示例
ops.uniaxialMaterial('Elastic', 1, 200e9)  # 钢材
```

### 1.2 钢材 (Steel01, Steel02)

```python
# Steel01: 双线性模型
ops.uniaxialMaterial('Steel01', matTag, fy, E, b, 
                     a1=0, a2=1, a3=0, a4=1)

# 参数:
#   fy: 屈服强度
#   E: 初始弹性模量
#   b: 硬化率 (0.01-0.02)
#   a1-a4: 等效屈服面参数

# 示例: HRB400钢筋
ops.uniaxialMaterial('Steel01', 1, 400e6, 200e9, 0.01)

# Steel02: Menegotto-Pinto模型 (更精确)
ops.uniaxialMaterial('Steel02', matTag, fy, E, b, 
                     R0=15, cR1=0.925, cR2=0.15)

# R0, cR1, cR2: 过渡曲线参数
```

### 1.3 混凝土 (Concrete01, Concrete02)

```python
# Concrete01: 无抗拉强度
ops.uniaxialMaterial('Concrete01', matTag, fc, epsc, fcu, epsu)

# 参数:
#   fc: 抗压强度 (负值)
#   epsc: 峰值应变 (负值)
#   fcu: 极限强度 (负值)
#   epsu: 极限应变 (负值)

# 示例: C40混凝土
ops.uniaxialMaterial('Concrete01', 1, -40e6, -0.002, -8e6, -0.006)

# Concrete02: 带抗拉强度
ops.uniaxialMaterial('Concrete02', matTag, fc, epsc, fcu, epsu,
                     ft=0, Ets=0)

# 参数:
#   ft: 抗拉强度
#   Ets: 抗拉软化刚度
```

### 1.4 其他常用材料

```python
# Hysteretic: 通用滞回材料
ops.uniaxialMaterial('Hysteretic', matTag, s1p, e1p, s2p, e2p,
                     s1n, e1n, s2n, e2n, 
                     pinchX=0, pinchY=1, damage1=0, damage2=0, beta=0)

# ElasticPP: 理想弹塑性
ops.uniaxialMaterial('ElasticPP', matTag, E, eyp, eyn=eyp)

# RambergOsgoodSteel
ops.uniaxialMaterial('RambergOsgoodSteel', matTag, fy, E, a, n)
```

---

## 二、多维材料 (nDMaterial)

### 2.1 弹性材料

```python
# 弹性各向同性材料
ops.nDMaterial('ElasticIsotropic', matTag, E, nu, rho=0)

# 参数:
#   E: 弹性模量
#   nu: 泊松比
#   rho: 密度

# 示例
ops.nDMaterial('ElasticIsotropic', 1, 200e9, 0.3)
```

### 2.2 混凝土

```python
# ConcreteS: 简单混凝土模型
ops.nDMaterial('ConcreteS', matTag, fc, ft, Ec, nu, ...)

# PlaneStressUserMaterial: 平面应力用户材料
ops.nDMaterial('PlaneStressUserMaterial', matTag, ...)
```

---

## 三、纤维截面 (section Fiber)

### 3.1 定义步骤

```python
# 1. 定义材料
ops.uniaxialMaterial('Concrete01', 1, -40e6, -0.002, -8e6, -0.006)
ops.uniaxialMaterial('Steel01', 2, 400e6, 200e9, 0.01)

# 2. 创建纤维截面
ops.section('Fiber', secTag)

# 3. 定义纤维
# - patch: 连续纤维区域
# - layer: 钢筋层
# - fiber: 单根纤维
```

### 3.2 Patch定义

```python
# 矩形patch
ops.patch('rect', matTag, numSubdivY, numSubdivZ,
          yI, zI, yJ, zJ)

# 参数:
#   matTag: 材料标签
#   numSubdivY, numSubdivZ: Y和Z方向纤维数
#   yI, zI: 起点坐标
#   yJ, zJ: 终点坐标

# 示例: 500x500截面核心区混凝土
ops.patch('rect', 1, 20, 20, -0.21, -0.21, 0.21, 0.21)

# 圆形patch
ops.patch('circ', matTag, numSubdivTheta, numSubdivR,
          yCenter, zCenter, intRad, extRad, startAng, endAng)
```

### 3.3 Layer定义

```python
# 直线钢筋层
ops.layer('straight', matTag, numFiber, areaFiber,
          yI, zI, yJ, zJ)

# 参数:
#   numFiber: 钢筋数
#   areaFiber: 单根钢筋面积
#   yI, zI, yJ, zJ: 起止坐标

# 示例: 底部钢筋
ops.layer('straight', 2, 3, 0.0005, 0.21, -0.21, 0.21, 0.21)

# 圆形钢筋层
ops.layer('circ', matTag, numFiber, areaFiber,
          yCenter, zCenter, radius, startAng, endAng)
```

### 3.4 完整截面示例

```python
def create_rc_rect_section(secTag, H, B, cover, As, n_bars, fc, fy, E):
    """创建矩形RC截面
    
    参数:
        secTag: 截面标签
        H, B: 截面高和宽
        cover: 保护层厚度
        As: 单根钢筋面积
        n_bars: 顶/底钢筋数
        fc: 混凝土强度 (负值)
        fy: 钢筋屈服强度
        E: 钢筋弹性模量
    """
    # 材料
    ops.uniaxialMaterial('Concrete01', 1, fc, -0.002, 0.2*fc, -0.006)
    ops.uniaxialMaterial('Steel01', 2, fy, E, 0.01)
    
    # 截面
    ops.section('Fiber', secTag)
    
    # 核心混凝土
    ops.patch('rect', 1, 20, 20,
              -H/2+cover, -B/2+cover, H/2-cover, B/2-cover)
    
    # 保护层混凝土
    # 顶部
    ops.patch('rect', 1, 2, 20,
              H/2-cover, -B/2, H/2, B/2)
    # 底部
    ops.patch('rect', 1, 2, 20,
              -H/2, -B/2, -H/2+cover, B/2)
    # 左侧
    ops.patch('rect', 1, 20, 2,
              -H/2+cover, -B/2, H/2-cover, -B/2+cover)
    # 右侧
    ops.patch('rect', 1, 20, 2,
              -H/2+cover, B/2-cover, H/2-cover, B/2)
    
    # 钢筋
    # 底部
    ops.layer('straight', 2, n_bars, As,
              H/2-cover, -B/2+cover, H/2-cover, B/2-cover)
    # 顶部
    ops.layer('straight', 2, n_bars, As,
              -H/2+cover, -B/2+cover, -H/2+cover, B/2-cover)
    
    return secTag

# 示例
create_rc_rect_section(1, 0.5, 0.5, 0.04, 0.0005, 3, 
                       -40e6, 400e6, 200e9)
```

---

## 四、单元类型

### 4.1 桁架单元

```python
# Truss: 桁架单元
ops.element('Truss', eleTag, iNode, jNode, A, matTag)

# CorotTruss: 共旋桁架 (大变形)
ops.element('CorotTruss', eleTag, iNode, jNode, A, matTag)
```

### 4.2 梁单元

```python
# elasticBeamColumn: 弹性梁柱
ops.element('elasticBeamColumn', eleTag, iNode, jNode, 
            A, E, I, transfTag)

# 参数 (2D):
#   A: 截面面积
#   E: 弹性模量
#   I: 惯性矩
#   transfTag: 几何变换标签

# 3D版本
ops.element('elasticBeamColumn', eleTag, iNode, jNode,
            A, E, G, J, Iy, Iz, transfTag)

# dispBeamColumn: 基于位移的非线性梁柱
ops.element('dispBeamColumn', eleTag, iNode, jNode,
            nIP, secTag, transfTag)

# 参数:
#   nIP: 积分点数
#   secTag: 截面标签

# forceBeamColumn: 基于力的非线性梁柱
ops.element('forceBeamColumn', eleTag, iNode, jNode,
            nIP, secTag, transfTag)
```

### 4.3 零长度单元

```python
# zeroLength: 零长度单元 (弹簧、铰)
ops.element('zeroLength', eleTag, iNode, jNode,
            '-mat', matTag1, matTag2, ...,
            '-dir', dir1, dir2, ...)

# 参数:
#   dir: 方向 (1-ux, 2-uy, 3-uz, 4-rx, 5-ry, 6-rz)

# 示例: 转动弹簧 (塑性铰)
ops.uniaxialMaterial('Elastic', 1, 1e8)  # 弹簧刚度
ops.element('zeroLength', 1, 1, 2, '-mat', 1, '-dir', 6)

# zeroLengthSection: 零长度截面 (塑性铰)
ops.element('zeroLengthSection', eleTag, iNode, jNode, secTag,
            '-dir', dir, '-doRayleigh', flag)
```

### 4.4 壳单元

```python
# ShellMITC4: 四节点壳单元
ops.element('ShellMITC4', eleTag, node1, node2, node3, node4,
            secTag)

# ShellDKGQ: 离散Kirchhoff四边形壳
ops.element('ShellDKGQ', eleTag, node1, node2, node3, node4,
            secTag)
```

### 4.5 实体单元

```python
# 四节点四边形平面单元
ops.element('quad', eleTag, node1, node2, node3, node4,
            thick, matTag, 'PlaneStress'/'PlaneStrain')

# 八节点砖块单元
ops.element('bbarBrick', eleTag, node1, ..., node8, matTag)
```

---

## 五、几何变换 (geomTransf)

```python
# Linear: 线性变换 (小变形)
ops.geomTransf('Linear', transfTag, jx=0, jy=0, jz=0)

# PDelta: P-Delta变换 (二阶效应)
ops.geomTransf('PDelta', transfTag, jx=0, jy=0, jz=0)

# Corotational: 共旋坐标 (大转动)
ops.geomTransf('Corotational', transfTag, jx=0, jy=0, jz=0)

# 参数:
#   jx, jy, jz: 局部z轴方向向量 (3D)
```

---

## 六、积分方案 (beamIntegration)

```python
# Lobatto积分
ops.beamIntegration('Lobatto', tag, secTag, nIP)

# Legendre积分
ops.beamIntegration('Legendre', tag, secTag, nIP)

# Radau积分
ops.beamIntegration('Radau', tag, secTag, nIP)

# NewtonCotes积分
ops.beamIntegration('NewtonCotes', tag, secTag, nIP)

# HingeRadau: 带塑性铰
ops.beamIntegration('HingeRadau', tag, secTag1, lpI, secTag2, lpJ, secTagE)
```

---

## 七、边界条件

### 7.1 单点约束 (SP_Constraint)

```python
# fix: 固定自由度
ops.fix(nodeTag, ux, uy, rz)

# 参数: 1=固定, 0=自由
ops.fix(1, 1, 1, 1)   # 2D固定端
ops.fix(1, 1, 1, 0)   # 2D铰支
ops.fix(1, 0, 1, 0)   # 2D滚动支座

# 3D
ops.fix(1, 1, 1, 1, 1, 1, 1)  # 3D固定端
```

### 7.2 多点约束 (MP_Constraint)

```python
# equalDOF: 等自由度约束
ops.equalDOF(masterNode, slaveNode, dof1, dof2, ...)

# 参数:
#   dof: 自由度编号 (1-ux, 2-uy, ...)

# 示例: 刚性楼板
ops.equalDOF(10, 11, 1, 2)  # 11跟随10的ux, uy

# rigidLink: 刚性连接
ops.rigidLink('-beam', masterNode, slaveNode)
ops.rigidLink('-bar', masterNode, slaveNode)

# rigidDiaphragm: 刚性楼板
ops.rigidDiaphragm(perpDirn, masterNode, slaveNode1, slaveNode2, ...)
```

---

## 八、荷载定义

### 8.1 时间序列

```python
# Linear: 线性时间序列
ops.timeSeries('Linear', tag, '-factor', factor)

# Constant: 常量
ops.timeSeries('Constant', tag, '-factor', factor)

# Path: 路径
ops.timeSeries('Path', tag, '-dt', dt, '-values', *values)
ops.timeSeries('Path', tag, '-filePath', filename, '-dt', dt)

# Triangle: 三角波
ops.timeSeries('Triangle', tag, tStart, tEnd, period, '-factor', factor)

# Sine: 正弦波
ops.timeSeries('Sine', tag, tStart, tEnd, period, '-factor', factor)
```

### 8.2 荷载模式

```python
# Plain: 简单模式
ops.pattern('Plain', patternTag, timeSeriesTag)

# UniformExcitation: 一致激励
ops.pattern('UniformExcitation', patternTag, dir, '-accel', tsTag)

# MultipleSupport: 多点激励
ops.pattern('MultipleSupport', patternTag)
ops.groundMotion(gmTag, gmType, ...)
ops.imposedMotion(nodeTag, dof, gmTag)
```

### 8.3 荷载施加

```python
# 节点荷载
ops.load(nodeTag, Fx, Fy, Mz, '-pattern', patternTag)

# 单元荷载
ops.eleLoad('-ele', eleTag, '-type', '-beamUniform', wy, wz)
ops.eleLoad('-ele', eleTag, '-type', '-beamPoint', P, xL)

# 重力荷载
for node in nodes:
    m = ops.nodeMass(node, 1)
    ops.load(node, 0, -m * 9.81, 0)
```

---

## 九、阻尼模型

```python
# Rayleigh阻尼
ops.rayleigh(alpha, beta, alphaM, betaK)

# 公式: C = alpha*M + beta*K + alphaM*M + betaK*K

# 模态阻尼
ops.modalDamping(zeta1, zeta2, ...)

# 示例
ops.modalDamping(0.05)  # 第一阶5%
ops.modalDamping(0.05, 0.05, 0.03)  # 前三阶
```
