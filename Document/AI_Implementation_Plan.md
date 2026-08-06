# SomaMind 论文精华综合技术实现计划

## 1. 总体策略

基于当前项目已有的「姿态提取 -> 特征工程 -> 心理映射」骨架，采用三阶段路线：

1. 先完成可解释的姿态基线
2. 再接入面部特征与量表，使用 late fusion
3. 最后在数据量和标签质量足够后引入时序深度模型

不建议一开始训练端到端黑盒模型。当前阶段应优先解决数据质量、标签质量、坐标标准化、被试级数据划分和人工复核机制。

## 2. 目标技术架构

```mermaid
flowchart LR
    A[视频上传] --> B[视频质量检测]
    B --> C[人体检测与跟踪]
    C --> D[姿态提取]
    D --> E[One Euro 滤波与坐标归一化]
    E --> F[动作阶段/时间窗口切分]
    F --> G[运动学特征]
    B --> H[面部特征]
    I[心理量表与专家标注] --> J[监督训练]
    G --> K[姿态模型]
    H --> L[面部模型]
    K --> M[Late Fusion]
    L --> M
    M --> N[心理维度得分]
    N --> O[置信度、解释与人工复核]
    O --> P[健康档案与趋势分析]
```

## 3. 论文方法到工程模块的映射

| 论文或仓库成果 | 工程落地 |
|---|---|
| One Euro Filter | 姿态序列平滑，减少速度、加速度和 jerk 噪声 |
| MediaPipe gait ASD | BlazePose + 运动学特征 + 统计特征筛选 |
| OpenPose ASD | 固定时间窗口和骨骼序列分类基线 |
| Wearable Internalizing | 按任务阶段建模，小样本优先使用 Logistic/XGBoost |
| FACES | 标签异质性检测、质量控制和被试级划分 |
| OpenFace 3.0 / Py-Feat | AU、头部姿态、视线和面部表情特征 |
| ST-MERN | 面部、姿态和时间信息联合建模，后期加入 TCN/BiLSTM |
| 多模态综述 | 初期采用 late fusion，允许某一模态缺失 |
| Digital Motor Markers | 特征标准化、可解释性、纵向比较和公平性 |
| PyBodyTrack | 动作量化指标与运动特征工程封装 |
| Ultralytics | 人体检测、跟踪和 YOLO-Pose 对照基线；生产使用前确认 AGPL-3.0 许可边界 |

## 4. 阶段性实施计划

### Phase 0：统一数据协议

目标是让每个中间结果可追踪、可复现、可用于训练。

- 为每帧增加检测置信度、可见度和质量标记
- 记录模型名称、模型版本、帧率、分辨率和有效帧比例
- 增加 `subject_id`、任务类型、动作阶段和时间窗口
- 统一坐标系：以髋部或人体中心为原点，按身高或躯干长度归一化
- 设计数据结构：

```text
subject
  session
    video
    task_phase
    pose_features
    face_features
    scale_labels
    expert_labels
```

### Phase 1：完成姿态基线

重点模块：

- `ai_engine/somamind_ai/pose/mediapipe_blazepose.py`
- `ai_engine/somamind_ai/features/feature_extractor.py`

实施内容：

1. 实现真正的 One Euro Filter
2. 过滤低可见度关键点
3. 对缺失帧进行插值或显式标记
4. 加入髋部中心化和人体尺度归一化
5. 增加关节角度、相对距离、重心、稳定性和 jerk 特征
6. 使用 3 至 5 秒滑动窗口，后续对照 5 秒窗口进行比较
7. 将当前占位的犹豫指数改为可标定公式

第一版输出：

- 运动速度与加速度
- 关节角度和动作幅度
- 停顿时间与出手延迟
- 轨迹抖动
- 空当暴露
- 失误恢复时间

### Phase 2：任务阶段与事件标注

参考 Wearable Internalizing 的阶段化方法，将对抗动作拆为：

1. 准备阶段
2. 对抗/交互阶段
3. 出手或闪避阶段
4. 失误恢复阶段
5. 结束阶段

第一版使用人工标注，后续再训练自动事件检测器。这样可以避免把整段视频压缩成一个平均值。

### Phase 3：标签与传统模型基线

标签来源：

- 心理量表得分
- 教练或心理专家行为标注
- 任务表现指标
- 多次评测的纵向变化

训练方法：

- Logistic Regression、Random Forest、XGBoost
- 每个心理维度分别训练一个模型
- 使用 `GroupKFold` 或 `Leave-One-Subject-Out`
- 同一被试的片段不得跨训练集和测试集
- 对标签矛盾或异质性过高的样本设置人工复核
- 使用 SHAP 输出特征贡献

优先替换：

- `ai_engine/somamind_ai/mapping/psychological_mapper.py`
- `backend/app/worker/tasks.py`

其中 Worker 当前仍然调用模拟推理。

### Phase 4：加入面部分析分支

建议建立独立的面部支路：

```text
Face Detection
  -> AU
  -> Head Pose
  -> Gaze
  -> 表情概率
  -> 面部质量评分
```

工程选择：

- 快速原型：Py-Feat
- 稳定研究基线：OpenFace 3.0

按时间窗口统计均值、峰值、方差、变化速度、持续时间，并与动作阶段对齐。

### Phase 5：采用 Late Fusion

```text
姿态特征 -> 姿态模型 -> 姿态得分 + 置信度
面部特征 -> 面部模型 -> 面部得分 + 置信度
量表结果 -> 量表分数
                    |
            质量加权 Late Fusion
                    |
              综合评估结果
```

融合时考虑：

- 模态质量
- 模型置信度
- 遮挡情况
- 面部检测成功率
- 姿态有效帧比例
- 单一模态缺失时的降级策略

数据量足够后，再比较 TCN、BiLSTM + Attention 和 ST-MERN 类时空模型。

### Phase 6：接入现有后端

将 `backend/app/worker/tasks.py` 中的模拟流程替换为：

```text
视频读取
  -> 质量检测
  -> 姿态/面部特征提取
  -> 分阶段建模
  -> 心理维度预测
  -> 置信度与解释
  -> HealthProfile 入库
  -> 删除原始视频
```

建议持久化：

- `summary_scores`
- `motion_features_summary`
- 各模态置信度
- `needs_manual_review`
- 模型版本
- 数据质量评分
- 特征解释摘要
- 评测阶段信息

WebSocket 进度可细化为：

```text
video_quality_checked
pose_extraction
pose_features_extracted
face_features_extracted
model_prediction
fusion
report_generation
completed
```

### Phase 7：验证与上线

模型层：

- AUC、PR-AUC
- MAE、RMSE
- 灵敏度、特异度
- 校准曲线和置信度可靠性
- 被试级交叉验证
- 不同年龄、性别、设备和光照条件下的表现

工程层：

- 遮挡、快速运动和多人场景压力测试
- CPU/GPU 推理速度
- 任务失败重试
- 原始视频删除策略
- 模型版本回溯

## 5. 三版交付路线

### V1：可解释姿态基线

```text
BlazePose
-> One Euro Filter
-> 坐标归一化
-> 运动学特征
-> XGBoost/Logistic
-> 心理得分与人工复核标记
```

目标：替换当前模拟推理，让真实视频跑通。

### V2：面部与姿态晚期融合

```text
姿态支路 + 面部支路 + 量表
-> Late Fusion
-> 综合档案与趋势分析
```

目标：形成真正的多模态评估系统。

### V3：时序深度模型

```text
姿态序列 + 面部序列
-> TCN/BiLSTM/Attention
-> 多任务预测
-> SHAP/注意力解释
```

目标：捕捉“犹豫 -> 出手 -> 失误 -> 恢复”等完整行为链。

## 6. 验收原则

1. 先解决数据质量和标签质量，再增加模型复杂度。
2. 所有数据划分必须以被试为单位。
3. 外部数据集用于预训练或方法验证，最终模型必须用 SomaMind 自有数据校准。
4. 所有心理得分必须附带置信度和人工复核状态。
5. 系统定位为筛查和辅助评估，不作为单独诊断依据。
6. Ultralytics 仅作为检测、跟踪和 Pose 对照方案，生产集成前确认许可证。
7. 首批实现优先级：
   - One Euro Filter
   - 坐标归一化与窗口化特征
   - 用真实 Pipeline 替换 Worker 模拟推理
