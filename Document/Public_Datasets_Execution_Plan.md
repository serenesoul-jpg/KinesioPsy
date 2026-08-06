# SomaMind 公开数据集使用与映射执行计划

## 1. 使用原则

公开数据集先服务于：

1. 姿态估计和人体跟踪基线
2. 面部特征提取基线
3. 时序窗口、质量评估和融合流程验证
4. 数据转换和实验工程验证

公开数据集暂不直接用于：

- 训练 SomaMind 最终心理筛查映射模型
- 生成青少年心理风险阈值
- 替代 SomaMind 自有量表、专家评分和伦理授权

核心边界是：

> 公开数据回答“模型能不能提取行为/情绪特征”；  
> 自有数据回答“行为特征能否映射到 SomaMind 的心理维度”。

## 2. 数据集分层清单

### A 层：优先使用

| 数据集 | 主要模态 | 训练目标 | 是否直接进入心理训练 |
|---|---|---|---|
| COCO Keypoints / COCO-Pose | 人体图像 + 17 点关键点 | 姿态检测基线、关键点格式转换、OKS 对照 | 否 |
| EmoReact | 4-14 岁儿童短视频 + 情绪标签 | 儿童场景时序、面部/姿态特征和多模态融合验证 | 否 |

COCO-Pose 使用 17 个身体关键点和标准化的姿态评估指标，适合验证人体关键点模型，不包含心理标签。

EmoReact 包含 4-14 岁儿童的 1,102 段短视频、17 类情绪/情感状态，视频长度约为 3-21 秒；数据研究使用需要填写 EULA，不能把它当作无条件开放下载的数据。

### B 层：申请后使用

| 数据集 | 主要模态 | 训练目标 | 使用限制 |
|---|---|---|---|
| PoseTrack | 多人视频 + 关键点 + 人体 ID | 多人跟踪、遮挡恢复、时序连续性 | 先确认数据许可和下载方式 |
| DISFA | 面部视频 + AU 强度标注 | AU 检测、面部质量和时间序列基线 | 需要申请，研究用途优先 |
| BP4D / BP4D+ | 面部视频、AU、部分多模态信号 | 面部 AU 和多模态特征工程对照 | 数据体量大、访问和许可受控 |

PoseTrack 的核心价值是视频中的多人姿态和身份连续性，适合模拟对抗场景中的遮挡和跟踪问题，而不是心理标签训练。

DISFA 公开研究资料显示其包含面部视频和 AU 强度标注，但数据通常需要通过申请获得；因此本项目将其标记为“申请后使用”。

BP4D+ 是大规模多模态面部行为数据库，包含面部、热成像、生理信号和 FACS/AU 等信息，但数据量和访问门槛都较高，放在面部分支第二阶段。

### C 层：方法参考

| 资料 | 使用方式 |
|---|---|
| FACES / Faces of the Mind | 参考标签异质性、SDI 和心理标签质量控制，不直接复制其心理标签 |
| OpenFace 3.0 | 面部 AU、视线、头部姿态提取工具基线 |
| Py-Feat | 面部特征快速原型和格式参考 |
| MediaPipe Pose | 33 点姿态工程基线 |
| Ultralytics Pose/Track | YOLO-Pose、人体检测和跟踪对照；使用代码前确认 AGPL-3.0 |

OpenFace 3.0 定位为面部关键点、AU、视线和情绪识别工具；Py-Feat 是面部表情分析工具箱，二者都属于特征提取工具，不是 SomaMind 心理标签数据集。

## 3. 推荐执行顺序

### P0：公开数据登记和许可检查

先只填写：

- 数据集名称
- 官方来源
- 版本或发布日期
- 下载方式
- 许可类型
- 是否允许研究使用
- 是否允许派生特征保存
- 是否允许商业使用

未完成许可确认的数据只能登记，不能下载或进入实验。

### P1：COCO-Pose 姿态基线

训练/验证目标：

- 验证 17 点关键点格式
- 对照 BlazePose 的关键点命名和坐标格式
- 测试关键点可见度处理
- 测试人体尺度归一化
- 建立姿态检测指标记录

不做：

- 不从 COCO 推导心理特征
- 不把 COCO 的人体动作标签映射为焦虑或冲动

### P2：PoseTrack 时序与多人跟踪

训练/验证目标：

- 多人场景中的主体 ID 维持
- 遮挡前后轨迹连续性
- 多人视频中选择目标主体
- 验证 25 FPS 重采样和窗口切分

输出重点：

- `track_id`
- 每帧关键点
- 可见度
- 遮挡标记
- 跟踪中断长度

### P3：EmoReact 儿童时序基线

训练/验证目标：

- 儿童视频中的面部检测成功率
- 短视频窗口特征
- 面部 + 姿态的 late fusion
- 多标签情绪识别和 SHAP/特征贡献输出

只使用它验证：

- 儿童视频特征工程
- 情绪/行为时序建模
- 多模态融合流程

不把 EmoReact 的 `anxiety` 或 `frustration` 直接当作 SomaMind 的心理量表标签。它们是情感表达标签，定义和测量方式不同。

### P4：DISFA/BP4D+ 面部支路

在申请和许可确认后进行：

- AU 检测
- AU 强度回归
- OpenFace/Py-Feat 输出对照
- 低质量面部帧过滤
- 面部特征时间聚合

### P5：回到 SomaMind 自有数据

公开数据实验完成后，使用 SomaMind 自有数据完成：

- 行为标签校准
- 心理量表对齐
- 专家评分一致性验证
- 被试级交叉验证
- 最终心理映射模型训练

## 4. `data/mvp/public/` 目录结构

```text
data/mvp/public/
  README.md
  datasets.csv
  assets.csv
  annotations.csv
  feature_manifests.csv
  mappings/
    coco_pose.md
    emoreact.md
    posetrack.md
    disfa_bp4d.md
  raw/
  derived/
  quality_reports/
```

### 4.1 datasets.csv

数据集级登记，不记录具体样本：

```csv
dataset_id,dataset_name,version,modality,age_scope,primary_task,access_status,license_status,source_url,usage_scope,notes
PUB_COCO_POSE,COCO Keypoints,2017,image_pose,unknown,pose_estimation,public,verify,https://cocodataset.org/,pose_baseline,not_for_psychology
```

### 4.2 assets.csv

统一图片和视频资产：

```csv
asset_id,dataset_id,public_subject_id,media_type,source_relpath,split,width,height,fps,duration_sec,license_gate,download_status,notes
PUB_COCO_TRAIN_000001,PUB_COCO_POSE,COCO_PERSON_000001,image,raw/coco/train2017/000000000009.jpg,train,640,480,,,public,pending,pose_only
```

公开数据的原始文件不进入 Git。`source_relpath` 只指向本地数据盘。

### 4.3 annotations.csv

公开数据的原始标签统一成通用格式，但保留原始标签命名空间：

```csv
asset_id,label_namespace,label_name,label_value,start_sec,end_sec,annotator,source_annotation,notes
PUB_COCO_TRAIN_000001,coco_keypoint,left_wrist,"x,y,v",,,,official,17_keypoint_annotation
```

### 4.4 feature_manifests.csv

派生特征登记：

```csv
asset_id,extractor,extractor_version,feature_path,feature_schema,quality_report_path,created_at,notes
PUB_COCO_TRAIN_000001,mediapipe_blazepose,0.1.0,derived/pose/PUB_COCO_TRAIN_000001.npy,landmark_stream_v1,quality_reports/PUB_COCO_TRAIN_000001.json,,
```

## 5. 各数据集映射规则

### COCO-Pose

```text
COCO image
  -> assets.csv
  -> annotations.csv: 17 keypoints
  -> derived/pose: normalized keypoints
  -> feature_manifests.csv
```

映射到 SomaMind 时：

- `public_subject_id` 使用伪 ID
- `session_id` 使用 `PUB_COCO_SESSION_<split>`
- `task_type` 使用 `public_pose_benchmark`
- 不填心理量表和专家评分

### EmoReact

```text
EmoReact clip
  -> assets.csv
  -> subjects.csv: only public pseudonymous ID
  -> sessions.csv: one row per clip/session
  -> annotations.csv: 17 affective labels
  -> derived/face_features and derived/pose_features
```

映射规则：

- 保留原始情绪标签命名空间 `emoreact`
- `anxiety`、`frustration` 只能写进 `annotations.csv`
- 不写入 `scale_scores.csv`
- 不写入 `expert_ratings.csv`

### PoseTrack

```text
PoseTrack video
  -> assets.csv
  -> sessions.csv
  -> annotations.csv: keypoints + track_id + visibility
  -> derived/pose_features
```

重点保存：

- `track_id`
- `frame_index`
- 15 点关键点
- 遮挡和跟踪中断信息

### DISFA / BP4D+

```text
face video
  -> assets.csv
  -> annotations.csv: AU presence/intensity
  -> derived/face_features
  -> feature_manifests.csv
```

AU 标签必须保留原始命名空间，不能转换成 `anxiety_level`、`impulse_control` 等心理维度。

## 6. 验收标准

公开数据进入 `data/mvp/public/` 前必须满足：

- [ ] 官方来源已登记
- [ ] 版本已登记
- [ ] 许可状态已登记
- [ ] 下载方式已确认
- [ ] 原始数据不进入 Git
- [ ] 所有资产有 `asset_id`
- [ ] 所有样本有 `dataset_id`
- [ ] 原始 split 已保留
- [ ] 原始标签命名空间已保留
- [ ] 派生特征有提取器和版本
- [ ] 公开标签未写入 SomaMind 心理量表字段

## 7. 第一批执行任务

按以下顺序进行：

1. 登记 COCO-Pose 和 EmoReact
2. 在 `data/mvp/public/` 建立数据集注册表
3. 下载或申请前先完成许可字段
4. 先使用小子集验证解析器
5. 运行 Pose/Face 特征提取
6. 生成 `feature_manifests.csv`
7. 做公开数据基线实验
8. 将结果与 SomaMind 自有数据严格分开

## 8. 官方来源

- COCO：<https://cocodataset.org/>
- COCO Keypoints / Ultralytics 格式说明：<https://docs.ultralytics.com/datasets/pose/coco>
- EmoReact：<https://github.com/bnojavan/EmoReact>
- PoseTrack 资料页：<https://paperswithcode.com/dataset/posetrack>
- DISFA 公开访问说明：<https://pmc.ncbi.nlm.nih.gov/articles/PMC11101037/>
- BP4D+ 数据说明：<https://cove.thecvf.com/datasets/523>
- MediaPipe：<https://github.com/google-ai-edge/mediapipe>
- OpenFace 3.0：<https://github.com/CMU-MultiComp-Lab/OpenFace-3.0>
- Py-Feat：<https://github.com/cosanlab/py-feat>

