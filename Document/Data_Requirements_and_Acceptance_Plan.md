# SomaMind 数据准备、边界与验收标准计划

## 1. 计划目的

数据是 SomaMind 实验能否成立的核心。当前项目不能只依赖算法模型，需要先建立可复现、可审计、可解释的数据体系。

本计划回答三个问题：

1. 现在已有的视频数据能做什么
2. 后续实验必须补齐哪些数据
3. 每类数据进入训练、验证和论文实验前需要满足什么验收标准

## 2. 当前已有样本的定位

当前用户提供样本：

```text
D:/Users/liuch/Downloads/091fce74bf121e4033f08e6afc7c15fa.mp4
```

本地可确认信息：

- 文件类型：MP4 视频
- 文件大小：约 4.94 MB
- 时长：约 17 秒
- 比特率：约 252 kbps
- 修改时间：2026-08-05 22:05

该样本适合用于：

- 验证视频上传与任务流转
- 验证姿态提取能否跑通
- 验证关键点质量评估
- 验证 One Euro Filter、坐标归一化和特征提取代码
- 作为演示或烟雾测试样本

该样本不适合用于：

- 训练心理映射模型
- 评估模型泛化能力
- 形成论文实验结论
- 作为青少年心理风险判断依据

原因是该视频时长较短、样本量为单例，且缺少被试元数据、任务阶段标注、行为标注和心理标签。

## 3. 数据边界

### 3.1 可以联网补充的数据

外部公开视频和公开数据集可用于以下目的：

- 验证姿态估计算法是否正常
- 预训练或对比 Pose / Face 特征提取器
- 测试遮挡、多人、低清晰度、运动模糊等鲁棒性
- 学习数据组织和标注格式
- 做算法基准，不做心理结论

可参考来源：

| 数据/工具来源 | 可用方向 | 使用边界 |
|---|---|---|
| COCO-Pose | 人体关键点模型预训练和检测基线 | 只用于 Pose，不含心理标签 |
| MediaPipe Pose | 33 点姿态输出、移动端/边缘端基线 | 只作为姿态估计工具 |
| Ultralytics YOLO-Pose / Track | 人体检测、跟踪、YOLO-Pose 对照实验 | 直接复用代码前确认 AGPL-3.0 |
| EmoReact | 儿童情绪视频、面部/姿态时序研究参考 | 可做情绪识别参考，不等同心理筛查标签 |
| Py-Feat | AU、表情、gaze、head pose 特征提取 | 适合面部支路原型 |
| OpenFace 3.0 | 面部行为、多任务面部分析参考 | 适合研究基线 |

### 3.2 不应联网补充的数据

以下数据不建议通过互联网随意抓取：

- 未成年人公开视频
- 学校、比赛、训练馆中的可识别个人视频
- 无授权的人脸视频
- 社交媒体、短视频平台中的儿童或青少年视频
- 无法确认许可的数据集
- 无心理标签却被强行赋予心理结论的数据

对于本项目，公开视频不能替代 SomaMind 自有采集数据。最终心理模型必须使用经过授权、标注和伦理审查的数据校准。

## 4. 最小可用数据包

建议采用以下目录结构：

```text
dataset/
  README.md
  subjects.csv
  sessions.csv
  videos/
    raw/
    accepted/
    rejected/
  annotations/
    phase_annotations.csv
    behavior_annotations.csv
  labels/
    scale_scores.csv
    expert_ratings.csv
  derived/
    pose_landmarks/
    face_features/
    motion_features/
  splits/
    train_subjects.csv
    val_subjects.csv
    test_subjects.csv
```

### 4.1 subjects.csv

```csv
subject_id,age,gender,grade,institution_id,experience_level,dominant_hand,consent_status
S001,12,F,初一,ORG001,beginner,right,guardian_signed
```

必填字段：

- `subject_id`
- `age`
- `gender`
- `grade`
- `institution_id`
- `consent_status`

### 4.2 sessions.csv

```csv
session_id,subject_id,recorded_at,task_type,site,camera_type,resolution,fps,duration_sec,notes
SE001,S001,2026-08-06,sword_pair_drill,site_a,phone,1920x1080,30,90,固定机位全身入镜
```

必填字段：

- `session_id`
- `subject_id`
- `recorded_at`
- `task_type`
- `fps`
- `duration_sec`

### 4.3 phase_annotations.csv

```csv
video_id,start_sec,end_sec,phase,annotator,confidence,notes
V001,0.0,5.2,preparation,A01,0.9,准备阶段
V001,5.2,21.8,engagement,A01,0.85,对抗阶段
```

推荐阶段：

- `preparation`
- `engagement`
- `attack_or_dodge`
- `mistake_recovery`
- `ending`

### 4.4 behavior_annotations.csv

```csv
video_id,start_sec,end_sec,behavior_label,intensity,annotator,confidence,notes
V001,7.4,10.2,hesitation,2,A01,0.8,出手前小幅试探
```

推荐标签：

- `hesitation`
- `impulsive_attack`
- `avoidance`
- `freeze`
- `slow_recovery`
- `loose_defense`
- `attention_drift`
- `stable_response`

### 4.5 scale_scores.csv

```csv
subject_id,session_id,scale_name,measured_at,anxiety_score,impulse_control_score,frustration_tolerance_score,raw_payload
S001,SE001,custom_v1,2026-08-06,58,72,65,"{}"
```

心理标签应尽量与视频采集同日完成，最多不超过 7 天。

### 4.6 expert_ratings.csv

```csv
subject_id,session_id,rater_id,anxiety_level,impulse_control,frustration_tolerance,confidence,notes
S001,SE001,E01,60,70,64,0.8,建议复核量表一致性
```

建议至少两个评分人。评分冲突较大时，不进入训练集，只进入待复核池。

## 5. 视频数据验收标准

### 5.1 训练样本最低标准

| 指标 | 最低要求 | 推荐要求 |
|---|---:|---:|
| 视频时长 | >= 30 秒 | 60-180 秒 |
| 帧率 | >= 25 FPS | 30 FPS |
| 分辨率 | >= 720p | 1080p |
| 人体可见性 | 全身或近全身 | 全身稳定入镜 |
| 有效姿态帧比例 | >= 70% | >= 85% |
| 平均关键点 visibility | >= 0.5 | >= 0.65 |
| 严重遮挡比例 | <= 30% | <= 15% |
| 拍摄角度 | 固定或可说明 | 固定正侧/斜侧机位 |
| 标注状态 | 至少有阶段标注 | 阶段 + 行为 + 心理标签 |

### 5.2 烟雾测试样本标准

烟雾测试样本只用于验证流水线，标准可以更低：

- MP4 可读取
- 时长 >= 10 秒
- 能检测到至少一个人体
- 能输出连续关键点
- 不要求心理标签

当前提供的 17 秒视频属于该类别。

### 5.3 拒收标准

以下视频不进入训练集：

- 无法打开或无法解码
- 主要人物无法识别或长期离开画面
- 有效姿态帧比例低于 70%
- 镜头频繁晃动且无法校正
- 关键阶段被遮挡
- 缺少 `subject_id`
- 缺少授权状态
- 缺少心理标签或专家评分

拒收视频可以保留在 `videos/rejected/`，用于鲁棒性测试，但不得用于训练心理映射模型。

## 6. 标注数据验收标准

### 6.1 阶段标注

验收要求：

- 每个训练视频必须覆盖完整时间轴
- 相邻片段不能重叠
- `start_sec < end_sec`
- 阶段标签来自预定义枚举
- 至少一名标注员完成，论文实验建议两名标注员交叉复核

质量指标：

- 时间边界误差：核心事件建议控制在 +/- 0.5 秒
- 阶段覆盖率：>= 95%
- 异常片段必须写入 `notes`

### 6.2 行为标注

验收要求：

- 标签必须来自预定义枚举
- 必须包含 `intensity` 或 `confidence`
- 单段行为最好不短于 0.5 秒
- 冲突标签需要复核

建议强度：

```text
0 = 未出现
1 = 轻微
2 = 明显
3 = 强烈
```

### 6.3 标注一致性

进入论文实验前建议达到：

- 分类标签 Cohen's kappa >= 0.60
- 连续评分 ICC >= 0.60
- 低一致性标签不进入训练集，可保留为探索分析

## 7. 心理标签验收标准

心理标签是最终模型能否成立的核心。

最低要求：

- 每个训练样本必须有量表或专家评分
- 标签时间与视频采集间隔 <= 7 天
- 量表名称、版本和计分方式必须记录
- 专家评分需要记录评分人、评分日期和置信度

推荐要求：

- 量表 + 专家评分双标签
- 每个心理维度 0-100 连续分数
- 同时保留低/中/高三分类标签
- 标签冲突样本进入复核池

暂定核心维度：

- 焦虑水平
- 冲动控制
- 抗挫折能力

可选扩展维度：

- 自信心
- 社交倾向
- 注意稳定性
- 压力恢复能力

## 8. 数据规模要求

### 8.1 V0：流程验证

- 1-5 段视频
- 可以没有心理标签
- 目标：跑通上传、姿态提取、特征提取、报告生成

### 8.2 V1：可解释姿态基线

- 30-50 名被试
- 每人 2-3 段视频
- 总视频数约 60-150 段
- 必须有阶段标注和至少一种心理标签
- 模型使用 Logistic Regression、Random Forest、XGBoost

### 8.3 V2：多模态融合

- 100-200 名被试
- 每人 2 次及以上评测
- 姿态、面部、量表尽量齐全
- 支持 late fusion 和质量加权

### 8.4 V3：时序深度模型

- 300 名以上被试更稳妥
- 每名被试多个 session
- 有较稳定的专家标签和阶段标注
- 支持 TCN、BiLSTM、Attention 或多任务模型

## 9. 数据划分标准

必须按被试划分，不能按视频片段随机划分。

推荐：

```text
train: 70% subjects
val:   15% subjects
test:  15% subjects
```

小样本阶段：

- 使用 `Leave-One-Subject-Out`
- 或 `GroupKFold`

严禁：

- 同一人的视频同时出现在训练集和测试集
- 同一 session 的不同切片跨集合
- 先切片再随机拆分

## 10. 数据质量评分

建议每个视频生成 `quality_report.json`：

```json
{
  "video_id": "V001",
  "duration_sec": 90.0,
  "fps": 30,
  "resolution": "1920x1080",
  "pose_valid_frame_ratio": 0.88,
  "mean_visibility": 0.72,
  "occlusion_ratio": 0.12,
  "face_valid_frame_ratio": 0.61,
  "camera_motion_level": "low",
  "accepted_for_training": true,
  "reasons": []
}
```

建议综合评分：

```text
quality_score =
  0.35 * pose_valid_frame_ratio
  + 0.25 * mean_visibility
  + 0.15 * duration_score
  + 0.15 * stability_score
  + 0.10 * metadata_completeness
```

训练集最低门槛：

```text
quality_score >= 0.70
```

## 11. 外部数据使用计划

外部数据按用途分层。

### 11.1 姿态基线

- COCO-Pose：用于 YOLO-Pose 预训练/验证
- MediaPipe Pose 示例和通用公开视频：用于姿态提取鲁棒性测试
- Ultralytics Track：用于多人或对抗场景中的目标 ID 维持验证

### 11.2 面部支路

- Py-Feat 自带预训练模型：用于快速提取 AU、emotion、gaze、head pose
- OpenFace 3.0：用于研究基线和特征对照
- EmoReact：用于儿童情绪识别方法参考

### 11.3 不用于心理结论

外部数据不得直接用于：

- 训练 SomaMind 最终心理风险模型
- 生成青少年心理筛查阈值
- 替代专家评估或量表
- 宣称模型已具备临床诊断能力

## 12. 首批实验流程

### Step 1：单视频流程测试

使用当前 MP4 样本：

```text
D:/Users/liuch/Downloads/091fce74bf121e4033f08e6afc7c15fa.mp4
```

目标：

- 读取视频元数据
- 跑通姿态提取
- 输出关键点序列
- 计算有效姿态帧比例
- 生成第一版 `quality_report.json`

验收：

- 程序不崩溃
- 能输出 `LandmarkStream`
- 能输出 `MotionFeatures`
- 能标记其为 `smoke_test_only`

### Step 2：小批量采集模板

采集 10 名被试，每人 2 段视频：

- 一段基础训练
- 一段对抗或反应任务

目标：

- 建立 `subjects.csv`
- 建立 `sessions.csv`
- 建立阶段标注
- 跑通所有视频的质量评分

验收：

- >= 80% 视频通过姿态质量门槛
- 每个视频都有 `subject_id`
- 每个 session 都有任务类型和采集日期

### Step 3：V1 训练集

扩展到 30-50 名被试。

目标：

- 建立第一个可解释姿态基线
- 使用 XGBoost/Logistic 做心理维度预测
- 输出 SHAP 或特征贡献说明

验收：

- 使用被试级划分
- 所有结果附带置信度
- 低置信样本进入人工复核
- 报告中明确“辅助筛查，不作诊断”

## 13. 数据验收清单

每个训练样本进入实验前必须满足：

- [ ] 视频可打开
- [ ] 时长 >= 30 秒
- [ ] FPS >= 25
- [ ] 分辨率 >= 720p
- [ ] 有 `subject_id`
- [ ] 有授权状态
- [ ] 有任务类型
- [ ] 有阶段标注
- [ ] 有心理标签
- [ ] 有质量报告
- [ ] 有模型版本记录
- [ ] 通过被试级数据划分检查

烟雾测试样本只需满足：

- [ ] 视频可打开
- [ ] 时长 >= 10 秒
- [ ] 能提取姿态关键点
- [ ] 明确标记为 `smoke_test_only`

## 14. 官方参考来源

- MediaPipe Pose / Pose Landmarker：<https://developers.google.com/edge/mediapipe/solutions/vision/pose_landmarker>
- MediaPipe GitHub：<https://github.com/google-ai-edge/mediapipe>
- Ultralytics Pose：<https://docs.ultralytics.com/tasks/pose>
- Ultralytics Track：<https://docs.ultralytics.com/modes/track>
- COCO-Pose：<https://docs.ultralytics.com/datasets/pose/coco>
- Py-Feat：<https://py-feat.org/>
- Py-Feat GitHub：<https://github.com/cosanlab/py-feat>
- EmoReact 论文页面和数据链接说明：<https://pmc.ncbi.nlm.nih.gov/articles/PMC12647764/>
- FACES 论文代码索引：<https://paperswithcode.com/paper/faces-of-the-mind-unveiling-mental-health>
