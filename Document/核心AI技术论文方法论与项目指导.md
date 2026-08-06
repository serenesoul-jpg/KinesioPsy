# SomaMind 核心 AI 论文方法论梳理

> 依据 `Document/paper/literature/`、`Document/paper/surveys/` 与本地开源仓库整理  
> 目标：提炼每篇论文的方法论、数据集/代码线索，以及对 SomaMind 的直接指导意义

## 一句话结论

这个项目最靠谱的技术路线不是“大而全的端到端黑盒”，而是：

- 面部线：`OpenFace 3.0` / `Py-Feat`
- 肢体线：`MediaPipe BlazePose` + 平滑 + 运动学特征
- 融合层：先做 `late fusion`，再考虑 `hybrid fusion`
- 标签层：用量表 + 专家标注，配合 heterogeneity 过滤
- 训练层：先用 `XGBoost / Logit / RF`，样本足够后再上时序深度模型

---

## 二、逐篇论文

| 论文 | 核心方法论 | 数据集/样本 | 开源代码/仓库 | 对本项目的指导 |
|---|---|---:|---|---|
| FACES | OpenFace 特征 + SDI 过滤 + 传统ML/深度模型 | 11,427 起始样本，8,281 最终样本 | `Document/paper/repos/FACES-dataset/` | 标签异质性控制、OpenFace 特征、按被试分割 |
| Wearable Internalizing | IMU + Butterworth + complementary filter + LOOCV Logistic Regression | 63 名 3-7 岁儿童 | 作者 GitHub repo `child-mental-health` | 小样本时优先用可解释模型和分阶段任务 |
| ST-MERN | 视觉时序 + pose latent + BiLSTM/TCN + attention/SHAP | EmoReact, 1,102 clips | 数据集链接在文中 | 儿童场景需要时空联合特征和可解释融合 |
| OpenPose ASD | OpenPose skeleton + 5 秒切片 + LSTM/CNN-LSTM | 68 ASD + 68 TD 训练/测试，另有 101 ASD 测试 | 未见本地开源代码 | 适合“骨骼序列 -> 风险分类”主线 |
| MediaPipe Gait ASD | BlazePose + 运动学特征 + Mann-Whitney 选特征 + Logit/RF/XGBoost | 32 ASD + 29 TD | 数据需联系作者 | 与 SomaMind 的肢体分支几乎同构 |
| OpenFace 3.0 | RetinaFace + STAR + multitask AU/gaze/emotion | 300W, WFLW, AffectNet, DISFA, BP4D, MPII Gaze, Gaze360 | `Document/paper/repos/OpenFace-3.0/` | 面部子系统首选参考 |
| Py-Feat | Python 面部分析工具箱，检测/预处理/分析/可视化一体 | 300W, BIWI, DISFA, BP4D, AffectNet 等 | `Document/paper/repos/py-feat/` | 最适合快速原型和工程集成 |
| One Euro Filter | 自适应低通滤波，按速度调 cutoff | 算法论文，无数据集 | 常见开源实现见 PyPI/社区 | 关节序列先平滑，再算速度/加速度 |
| Multimodal Emotion Survey | early / late / hybrid fusion 综述 | 综述型 | 无 | 你的系统更适合先晚期融合 |
| Digital Motor Markers | 综述 DMM，强调标准化/可解释/临床验证 | 综述型 | 无 | 直接提醒你别把模型做成不可解释的演示器 |
| PyBodyTrack | 运动量化库，封装多种 pose estimator 和运动指标 | 示例视频/公开视频 | `Document/paper/repos/PyBodyTrack/` | 可直接借鉴运动指标定义和工程结构 |

### 1) FACES: Faces of the Mind

- **方法论**: 先用 `OpenFace 2.0` 抽取统计特征，再对视频做序列建模；核心创新是 `SDI`，用来衡量同分样本内部的症状异质性。
- **关键做法**:
  - 用 DASS-21 作为标签
  - 用 `OpenFace` 提取大量面部特征
  - 对高异质样本做过滤后再训练
  - 采用 `SVM / RF / MSN / MTDAN` 等模型做分类或回归
- **数据/代码**:
  - 数据来源是青少年面部视频 + DASS-21
  - 本地代码仓库: `Document/paper/repos/FACES-dataset/`
  - 上游仓库: `https://github.com/njnklab/FACES`
- **对 SomaMind 的指导**:
  - 你的 `HealthProfile.summary_scores` 很像它的标签设计
  - 先做“标签清洗/异质性过滤”，再谈模型提分
  - FACES 提醒你：大样本不等于高质量，必须做分层质量控制

### 2) Wearable sensors for internalizing disorders

- **方法论**: 腰部 IMU 在诱发任务中采样，先做 `Butterworth` 低通和 `complementary filter` 融合，再提取 174 个时序特征，最后用 `LOSO` + `Logistic Regression`。
- **关键做法**:
  - 把任务拆成 `Potential Threat / Startle / Response Modulation`
  - 每个阶段单独建模
  - 用 `Davies-Bouldin Index` 做特征选择
  - 用 `AUC / accuracy / sensitivity / specificity` 评估
- **数据/代码**:
  - 63 名 3-7 岁儿童
  - 作者给了 GitHub: `https://github.com/ryan-mcginnis/child-mental-health`
- **对 SomaMind 的指导**:
  - 你的视频任务也应该分阶段，不要把整段视频混成一个池
  - 小样本阶段先用 `Logit`、`RF`、`XGBoost`，别急着上大网络
  - 这篇最像你要做的“任务诱发 + 行为筛查”范式

### 3) ST-MERN: 儿童情绪识别

- **方法论**: 融合视频时序、facial geometry、pose latent attributes，使用 `BiLSTM with attention`、`TCN`、`LSTM` 等时序模型。
- **关键做法**:
  - 数据集是 `EmoReact`
  - 115 帧连续视觉信号
  - 抽取旋转、平移、尺度、pose latent features
  - 引入 `SHAP` 做解释
- **数据/代码**:
  - `EmoReact` 数据集 GitHub: `https://github.com/bnojavan/EmoReact`
  - 本地 PDF 有明确数据集链接，但未见对应实现仓库
- **对 SomaMind 的指导**:
  - 儿童任务不能直接照搬成人情绪模型
  - `pose + face + temporal` 的三路结构很适合你
  - 如果后面要做多模态融合，这篇是方法上最接近的参考

### 4) OpenPose ASD 预测

- **方法论**: 用 `OpenPose` 提取 ADOS 视频中的骨骼点，按 5 秒切片，送入 `LSTM` / `CNN-LSTM` 做 ASD 二分类。
- **关键做法**:
  - 只用非语言、非侵入式的社会互动视频
  - 先做姿态点提取，再做时间序列建模
  - 结果还能和临床症状做相关分析
- **数据/代码**:
  - 68 ASD + 68 TD 训练/测试，另有 101 ASD 测试集
  - 本地未见开源代码仓库
- **对 SomaMind 的指导**:
  - 很适合映射到你的“对抗/训练视频 -> 心理筛查”框架
  - 说明单纯骨架序列就能做出有意义的筛查信号
  - 重要的是时间切片和临床量表对齐，不只是分类准确率

### 5) MediaPipe gait ASD detection

- **方法论**: 单 RGB 摄像头 + `MediaPipe BlazePose`，提取步长、步频、步时、关节角等运动学指标，再用统计检验筛选特征，最后用 `Logit / RF / XGBoost / SVM-RBF` 分类。
- **关键做法**:
  - `Mann-Whitney U` 先筛特征
  - 重点特征是 `step length`、`right elbow angle`、`right shoulder angle`
  - 最终 `Logit` 最好，准确率 0.82，AUC 0.97
- **数据/代码**:
  - 32 ASD + 29 TD
  - 数据需联系作者，未见公开代码
- **对 SomaMind 的指导**:
  - 这几乎就是你的肢体模块模板
  - 先做“可解释运动学特征 + 轻量模型”，比直接端到端更稳
  - 你现在的 `FeatureExtractor` 已经和这条路线对上了

### 6) OpenFace 3.0

- **方法论**: 一个统一的多任务面部分析系统，流程是 `RetinaFace` 检测 -> `STAR` landmarks -> 多任务头输出 `AU / gaze / emotion`。
- **关键做法**:
  - 三阶段训练
  - AU 用图结构建模关系
  - gaze 用角度回归
  - emotion 用类别加权交叉熵
  - 推理面向实时和轻量部署
- **数据/代码**:
  - 本地仓库: `Document/paper/repos/OpenFace-3.0/`
  - 上游仓库: `https://github.com/CMU-MultiComp-Lab/OpenFace-3.0`
  - 训练数据: `300W`, `WFLW`, `AffectNet`, `DISFA`, `BP4D`, `MPII Gaze`, `Gaze360`
- **对 SomaMind 的指导**:
  - 面部线可以直接参照这个任务拆分
  - 如果你要做“面部线 + 骨架线”双分支，OpenFace 3.0 很适合作为面部基座

### 7) Py-Feat

- **方法论**: 面向研究和工程的 Python 工具箱，整合 `face detection / landmarks / AUs / emotion / head pose / gaze`，并提供预处理、分析和可视化。
- **关键做法**:
  - 用统一 API 把多个检测器封装起来
  - 标准 landmark 方案是 68 点
  - 支持不同模型权重自动下载
  - 适合做实验、基准比较和可视化
- **数据/代码**:
  - 本地仓库: `Document/paper/repos/py-feat/`
  - 上游仓库: `https://github.com/cosanlab/py-feat`
  - 训练/评测参考数据: `300W`, `BIWI`, `DISFA`, `BP4D`, `AffectNet`
- **对 SomaMind 的指导**:
  - 如果你想快速把面部线接进系统，Py-Feat 比自己拼零件快
  - 很适合先做原型和基线，不一定一开始就自研模型

### 8) One Euro Filter

- **方法论**: 自适应一阶低通滤波器，速度低时强平滑，速度高时降低延迟。
- **为什么重要**:
  - 动捕关键点抖动会把速度、加速度、jerk 放大
  - 没有平滑，后面的特征会很脏
- **对 SomaMind 的指导**:
  - 你现在做姿态序列特征时，必须先过一遍这种滤波
  - 这一步比很多人想的更关键

### 9) 多模态情感识别综述

- **方法论**: 系统比较 `early fusion / late fusion / hybrid fusion / intermediate fusion`。
- **关键结论**:
  - `early fusion` 简单，但依赖严格同步
  - `late fusion` 更模块化，容错更强
  - `hybrid fusion` 能兼顾交互和独立性，但复杂
- **对 SomaMind 的指导**:
  - 你的系统最适合先做 `late fusion`
  - 因为 face/body 两路可能随时有一条缺失或置信度变低
  - 数据够了以后，再加 hybrid 或中间层交互

### 10) Digital motor markers 综述

- **方法论**: 不是单一模型，而是提醒你要把运动特征做成可标准化、可解释、可跨站点验证的数字运动标记。
- **关键结论**:
  - 标准化比“模型花哨”更重要
  - 纵向数据和常模数据非常关键
  - 临床落地必须考虑公平性、可解释性和隐私
- **对 SomaMind 的指导**:
  - 这是你的工程边界说明书
  - 不要把筛查结果包装成诊断

### 11) PyBodyTrack

- **方法论**: 多算法运动量化库，支持 `MediaPipe / YOLO / OpenPose`，封装 `real-time` 和 `batch` 两种模式，以及多种运动指标。
- **关键做法**:
  - 关注的是“运动量化”而不是单纯姿态检测
  - 输出可用于健康、康复、体育和动作监测
  - 提供 `NMI / RAM / MOL / MOF / MOS` 等指标思路
- **数据/代码**:
  - 本地仓库: `Document/paper/repos/PyBodyTrack/`
  - 上游仓库: `https://github.com/bihut/PyBodyTrack`
- **对 SomaMind 的指导**:
  - 你的 `FeatureExtractor` 可以直接借它的指标设计思路
  - 很适合补足“动作量化”那层，不只是算关键点
---

## 二补：Ultralytics 仓库能参考什么

`https://github.com/ultralytics/ultralytics` 可以作为通用视觉工程参考，但更适合借它的基础能力，而不是把它当成项目主方法。

- **适合参考的部分**:
  - `pose` 任务：做人关键点检测、主体跟踪、动作片段切分的基线
  - 推理/训练/导出流程：适合参考工程组织、配置管理和部署链路
  - `YOLO` 的 backbone-neck-head 组织方式：适合学习视觉检测系统的结构化实现
- **不建议直接替代的部分**:
  - 面部表情、AU、gaze 这类能力，仍然更适合 `OpenFace` / `Py-Feat`
  - 儿童行为筛查的动作量化主链路，仍然更适合 `MediaPipe` / `OpenPose` / `PyBodyTrack`
  - 如果目标是心理/行为风险判断，Ultralytics 更像前端视觉底座，不是最终判别器
- **许可注意**:
  - 该仓库使用 `AGPL-3.0`，如果要直接复用代码或并入产品，许可边界需要单独确认

**官方参考**:
- 仓库: [ultralytics/ultralytics](https://github.com/ultralytics/ultralytics)
- 文档: [Ultralytics Docs](https://docs.ultralytics.com/)
- Pose 任务: [Pose Estimation](https://docs.ultralytics.com/tasks/pose)
---

## 三、对 SomaMind 的直接落地建议

1. 先把肢体主链路做实: `MediaPipe BlazePose -> 1€ Filter -> 运动学特征 -> Logit/XGBoost`
2. 面部线优先接 `Py-Feat` 或 `OpenFace 3.0`
3. 训练时先做被试级划分，别把同一人的片段切进训练和测试
4. 标签先用量表 + 人工复核，必要时加类似 `SDI` 的异质性过滤
5. 融合先上 `late fusion`，保证某一模态失效时还能降级工作
6. 先追求“可解释、稳定、能跑通”，再追求“端到端更强”

---

## 四、补充说明

- `14_Speech_Anxiety_Early_Childhood.pdf` 在本地是扫描/难以抽取文本的版本，且更偏语音通道，和当前项目的动捕主链路关系较弱，所以没有展开。
- 这份整理更偏“工程选型说明”，不是纯文献综述。

