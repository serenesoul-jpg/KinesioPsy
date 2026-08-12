# SomaMind 数据采集与处理规范

生成日期：2026-08-11

## 1. 文档目的

本文档用于直接指导 SomaMind 自有数据的采集、整理、标注、质量验收和训练前处理。

当前项目已经完成公开数据方法验证和自有数据 MVP 脚本骨架。下一步的核心不是继续调公开数据模型，而是补齐第一批合格的 SomaMind 自有训练数据，并形成第一个 subject-level baseline。

训练数据必须来自 SomaMind 自有采集、已授权、可追溯、可复核的数据。公开视频、公开 AU/Valence 标签、公开情绪标签只能用于方法验证，不能替代本项目的心理量表或专家评分。

## 2. 当前阶段目标

### V0：流程验证

目标：确认视频读取、姿态提取、质量报告、数据校验、特征提取、训练门禁可以稳定运行。

数据要求：

- 1-5 段 smoke-test 视频即可
- 可以没有心理标签
- 必须明确标记为 `smoke_test_only`
- 不进入训练集

### V1：最小训练闭环

目标：用少量真实被试跑通 subject-level sanity training。

数据要求：

- 最少 2 名可训练 subject
- 每名 subject 至少 1 个 session
- 每个 session 至少 1 段合格视频
- 每段训练视频必须有阶段标注、行为标注和质量报告
- 每个 session 必须至少有一种心理标签来源：量表或专家评分

### V2：可汇报 baseline

目标：形成第一版可解释、可复现、可汇报的 subject-level baseline。

数据要求：

- 建议 10-15 名以上 subject
- 更稳妥目标为 20-30 名 subject
- 每名 subject 建议 1-2 个 session
- 所有训练/验证/测试划分必须按 `subject_id` 分组

## 3. 数据交付目录

所有当前自有 MVP 数据放在：

```text
data/mvp/current/
```

必需文件：

```text
data/mvp/current/
  subjects.csv
  sessions.csv
  videos.csv
  phase_annotations.csv
  behavior_annotations.csv
  scale_scores.csv
  expert_ratings.csv
  quality_reports/
    <video_id>_quality_report.json
  derived/
```

原始视频不要提交到 Git。`videos.csv` 中的 `video_path` 可以指向本地绝对路径或受控对象存储路径。

## 4. 编号规则

建议使用稳定、不可识别个人身份的编号。

| 对象 | 推荐格式 | 示例 | 说明 |
|---|---|---|---|
| subject | `SYYYYNNN` | `S2026001` | 一个被试一个编号，不使用姓名、手机号、身份证 |
| session | `SE_<subject_id>_<date>_<n>` | `SE_S2026001_20260811_01` | 一次采集会话一个编号 |
| video | `V_<session_id>_<n>` | `V_SE_S2026001_20260811_01_01` | 一段视频一个编号 |
| annotator | `Axx` | `A01` | 标注员编号 |
| rater | `Exx` | `E01` | 专家评分人编号 |
| institution | `ORGxxx` | `ORG001` | 机构编号 |

## 5. 采集前准备

每次采集前必须确认：

- 已取得本人及监护人授权，`consent_status` 可填写为有效同意状态
- 采集任务、场地、机位、设备、帧率、分辨率已固定
- 采集人员知道本次 session 的 `subject_id` 和 `session_id`
- 原始视频保存位置受控，不上传公开仓库
- 采集表格当天同步填写，避免事后补录造成错配

有效同意状态必须使用以下值之一：

```text
approved
consented
yes
true
signed
guardian_consented
```

推荐使用 `guardian_consented` 或 `signed`。

## 6. 视频采集要求

### 训练视频最低要求

| 指标 | 最低要求 | 推荐要求 |
|---|---:|---:|
| 时长 | >= 30 秒 | 60-180 秒 |
| 帧率 | >= 25 FPS | 30 FPS |
| 分辨率 | >= 1280x720 | 1920x1080 |
| 人体入镜 | 全身或近全身 | 全身稳定入镜 |
| 关键阶段 | 不被遮挡 | 准备、对抗、恢复均清晰 |
| 镜头 | 尽量固定 | 固定机位、少移动 |
| 人数 | 主体清楚 | 避免多人严重交叉遮挡 |
| 光照 | 可识别人体姿态 | 无明显过曝、欠曝、频闪 |

### 推荐任务结构

每个 session 建议包含：

- 准备阶段：站姿、起势、等待指令
- 观察阶段：面对对手或任务刺激
- 对抗/反应阶段：剑术、武术、躲闪、攻防、反应任务
- 错误/压力事件：失误、被击中、被压制、突然变化
- 恢复阶段：停止后调整、重新开始、教练反馈后反应

如果实际任务不同，可以保留自定义 `task_type`，但阶段标注必须能解释视频中的主要行为过程。

### 不进入训练的视频

以下视频只能作为 smoke test 或 rejected 样本：

- 时长不足 30 秒
- 没有 `subject_id`
- 没有有效授权
- 没有阶段标注
- 没有行为标注
- 没有量表或专家评分
- 质量报告 `accepted_for_training=false`
- 人体长期离开画面
- 严重遮挡、严重晃动或无法解码

## 7. CSV 文件规范

所有 CSV 使用 UTF-8 编码，第一行必须是表头。字段名必须与下列规范完全一致。

### 7.1 subjects.csv

路径：

```text
data/mvp/current/subjects.csv
```

字段：

```csv
subject_id,age,gender,grade,institution_id,experience_level,dominant_hand,consent_status
```

示例：

```csv
subject_id,age,gender,grade,institution_id,experience_level,dominant_hand,consent_status
S2026001,12,F,初一,ORG001,beginner,right,guardian_consented
```

填写要求：

- `subject_id` 必须唯一
- `age` 填整数年龄
- `gender` 建议使用 `F`、`M`、`U`
- `grade` 填年级，例如 `初一`
- `experience_level` 建议使用 `beginner`、`intermediate`、`advanced`
- `dominant_hand` 建议使用 `left`、`right`、`unknown`
- 不填写姓名、身份证、手机号、家庭地址等直接身份信息

### 7.2 sessions.csv

路径：

```text
data/mvp/current/sessions.csv
```

字段：

```csv
session_id,subject_id,recorded_at,task_type,site,camera_type,resolution,fps,duration_sec,notes
```

示例：

```csv
session_id,subject_id,recorded_at,task_type,site,camera_type,resolution,fps,duration_sec,notes
SE_S2026001_20260811_01,S2026001,2026-08-11,sword_pair_drill,site_a,phone_fixed,1920x1080,30,92,"固定机位，全身入镜"
```

填写要求：

- `session_id` 必须唯一
- `subject_id` 必须存在于 `subjects.csv`
- `recorded_at` 使用 `YYYY-MM-DD`
- `fps` 和 `duration_sec` 必须为正数
- 如果后续增加 `split` 或 `dataset_split` 字段，同一 `subject_id` 只能出现在一个 split 中

### 7.3 videos.csv

路径：

```text
data/mvp/current/videos.csv
```

字段：

```csv
video_id,session_id,video_path,status,width,height,resolution,fps,frame_count,duration_sec,size_mb,quality_report_path,notes
```

示例：

```csv
video_id,session_id,video_path,status,width,height,resolution,fps,frame_count,duration_sec,size_mb,quality_report_path,notes
V_SE_S2026001_20260811_01_01,SE_S2026001_20260811_01,D:/SomaMind/videos/V_SE_S2026001_20260811_01_01.mp4,train_eligible,1920,1080,1920x1080,30,2760,92,128.5,data/mvp/current/quality_reports/V_SE_S2026001_20260811_01_01_quality_report.json,"可训练"
```

可训练状态值：

```text
train_eligible
training_ready
accepted_for_training
ready_for_training
current_train
```

烟雾测试状态值：

```text
smoke_test_only
smoke
pipeline_smoke_test
```

填写要求：

- `video_id` 必须唯一
- `session_id` 必须存在于 `sessions.csv`
- `width`、`height`、`fps`、`frame_count`、`duration_sec`、`size_mb` 必须为正数
- `quality_report_path` 必须指向实际存在的 JSON
- 训练视频的 `status` 建议统一使用 `train_eligible`

### 7.4 phase_annotations.csv

路径：

```text
data/mvp/current/phase_annotations.csv
```

字段：

```csv
video_id,start_sec,end_sec,phase,annotator,confidence,notes
```

示例：

```csv
video_id,start_sec,end_sec,phase,annotator,confidence,notes
V_SE_S2026001_20260811_01_01,0.0,8.5,preparation,A01,0.95,"准备和等待指令"
V_SE_S2026001_20260811_01_01,8.5,70.0,engagement,A01,0.9,"攻防对抗"
V_SE_S2026001_20260811_01_01,70.0,92.0,recovery,A01,0.88,"停止后的恢复反应"
```

推荐阶段枚举：

```text
preparation
observation
engagement
attack
dodge
mistake
mistake_recovery
coach_feedback
recovery
ending
```

填写要求：

- 每个训练视频至少 1 条阶段标注
- 推荐覆盖完整视频时间轴
- `start_sec >= 0`
- `end_sec > start_sec`
- `end_sec` 不能超过视频 `duration_sec`
- `confidence` 范围为 0 到 1

### 7.5 behavior_annotations.csv

路径：

```text
data/mvp/current/behavior_annotations.csv
```

字段：

```csv
video_id,start_sec,end_sec,behavior_label,intensity,annotator,confidence,notes
```

示例：

```csv
video_id,start_sec,end_sec,behavior_label,intensity,annotator,confidence,notes
V_SE_S2026001_20260811_01_01,14.2,16.8,hesitation,2,A01,0.82,"出手前多次停顿"
V_SE_S2026001_20260811_01_01,33.5,35.0,avoidance,3,A01,0.78,"连续后退回避"
```

推荐行为标签：

```text
hesitation
avoidance
freeze
impulsive_attack
loose_defense
slow_recovery
attention_drift
stable_response
active_exploration
cooperative_response
frustration_signal
```

`intensity` 推荐标准：

```text
1 = 轻微
2 = 明显
3 = 强烈
4 = 很强
5 = 极强
```

填写要求：

- 每个训练视频至少 1 条行为标注
- 行为必须是可观察动作，不要直接写心理结论
- `confidence` 范围为 0 到 1
- 行为片段可以不覆盖全视频，但必须覆盖关键事件

### 7.6 scale_scores.csv

路径：

```text
data/mvp/current/scale_scores.csv
```

字段：

```csv
subject_id,session_id,scale_name,measured_at,anxiety_score,impulse_control_score,frustration_tolerance_score,raw_payload
```

示例：

```csv
subject_id,session_id,scale_name,measured_at,anxiety_score,impulse_control_score,frustration_tolerance_score,raw_payload
S2026001,SE_S2026001_20260811_01,SomaMindScaleV1,2026-08-11,58,72,65,"{""version"":""v1"",""source"":""self_report_with_guardian""}"
```

填写要求：

- `subject_id` 必须存在于 `subjects.csv`
- `session_id` 必须存在于 `sessions.csv`
- `subject_id` 必须与该 session 所属 subject 一致
- `measured_at` 使用 `YYYY-MM-DD`
- 心理标签建议与视频采集同日完成，最多不超过 7 天
- 可以先只填一个目标字段，例如 `anxiety_score`
- `raw_payload` 不放姓名、手机号等身份信息

### 7.7 expert_ratings.csv

路径：

```text
data/mvp/current/expert_ratings.csv
```

字段：

```csv
subject_id,session_id,rater_id,anxiety_level,impulse_control,frustration_tolerance,confidence,notes
```

示例：

```csv
subject_id,session_id,rater_id,anxiety_level,impulse_control,frustration_tolerance,confidence,notes
S2026001,SE_S2026001_20260811_01,E01,60,70,63,0.8,"结合视频和现场观察评分"
```

填写要求：

- 量表不足时，专家评分可作为第一版标签来源
- 建议至少固定一个主目标，例如 `anxiety_level`
- 推荐 0-100 连续分数
- `confidence` 范围为 0 到 1
- 如果有双评，后续可计算一致性；分歧大的样本进入复核池

## 8. 质量报告 JSON

每个训练视频必须有一个质量报告：

```text
data/mvp/current/quality_reports/<video_id>_quality_report.json
```

当前校验脚本要求 `acceptance.accepted_for_training=true` 才能进入训练。推荐使用以下结构：

```json
{
  "video_id": "V_SE_S2026001_20260811_01_01",
  "session_id": "SE_S2026001_20260811_01",
  "video_metadata": {
    "fps": 30,
    "frame_count": 2760,
    "duration_sec": 92,
    "width": 1920,
    "height": 1080,
    "resolution": "1920x1080"
  },
  "pipeline_result": {
    "status": "completed",
    "landmark_frames": 2500,
    "num_landmarks": 33
  },
  "quality_metrics": {
    "pose_valid_frame_ratio": 0.91,
    "mean_visibility": 0.74,
    "occlusion_ratio": 0.08,
    "camera_motion_level": "low"
  },
  "acceptance": {
    "accepted_for_training": true,
    "rejection_reasons_for_training": []
  }
}
```

质量建议门槛：

| 指标 | 最低要求 | 推荐要求 |
|---|---:|---:|
| `duration_sec` | >= 30 | >= 60 |
| `fps` | >= 25 | 30 |
| `pose_valid_frame_ratio` | >= 0.70 | >= 0.85 |
| `mean_visibility` | >= 0.50 | >= 0.65 |
| `occlusion_ratio` | <= 0.30 | <= 0.15 |
| `pipeline_result.status` | `completed` | `completed` |

拒收原因建议使用稳定英文枚举：

```text
duration_too_short
low_fps
low_resolution
low_pose_valid_frame_ratio
low_visibility
severe_occlusion
camera_motion_too_high
decode_failed
subject_out_of_frame
missing_consent
missing_annotations
missing_labels
```

## 9. 训练资格判定

一个视频要成为 `train_eligible=true`，必须同时满足：

- `videos.csv.status` 是可训练状态，或质量报告中 `accepted_for_training=true`
- session 能关联到有效 `subject_id`
- subject 存在于 `subjects.csv`
- `consent_status` 是有效同意状态
- 有至少 1 条阶段标注
- 有至少 1 条行为标注
- session 有量表或专家评分
- 质量报告存在且 `accepted_for_training=true`
- 质量报告没有拒收原因

当前脚本会输出：

```text
data/mvp/current/quality_reports/train_eligibility_report.csv
```

这个文件会列出每个视频是否可训练，以及不可训练原因。

## 10. 数据处理流程

### Step 1：填写基础表

先填写：

```text
subjects.csv
sessions.csv
videos.csv
```

检查重点：

- subject、session、video 编号是否一致
- `video_path` 是否真实可访问
- `duration_sec`、`fps`、`frame_count` 是否准确
- `quality_report_path` 是否指向正确 JSON

### Step 2：完成标注

再填写：

```text
phase_annotations.csv
behavior_annotations.csv
```

检查重点：

- 标注时间不超过视频时长
- `end_sec` 大于 `start_sec`
- 每段训练视频至少有阶段和行为标注
- `confidence` 在 0 到 1 之间

### Step 3：补心理标签

至少填写一种：

```text
scale_scores.csv
expert_ratings.csv
```

检查重点：

- `subject_id`、`session_id` 与基础表一致
- 至少一个目标字段有数值
- 建议第一版固定主目标：`anxiety_score` 或 `anxiety_level`

### Step 4：生成质量报告

每个训练视频生成：

```text
quality_reports/<video_id>_quality_report.json
```

检查重点：

- `video_id` 与 `videos.csv` 完全一致
- `acceptance.accepted_for_training=true`
- 拒收原因为空数组
- 姿态质量指标达到训练门槛

### Step 5：运行数据校验

```powershell
python ai_engine/scripts/validate_somamind_current_dataset.py
```

成功产物：

```text
Document/SomaMind_Current_Dataset_Validation_Report.md
data/mvp/current/quality_reports/current_dataset_validation_report.json
data/mvp/current/quality_reports/train_eligibility_report.csv
```

如果状态为 `failed`，先修复 errors。只有 warnings 时可以继续，但如果 warning 是没有可训练样本，就不能训练真实 baseline。

### Step 6：提取 subject features

```powershell
python ai_engine/scripts/extract_somamind_subject_features.py
```

成功产物：

```text
data/mvp/current/derived/subject_features_v1.csv
data/mvp/current/derived/video_motion_features_v1.csv
data/mvp/current/derived/feature_extraction_skipped_v1.csv
data/mvp/current/derived/subject_feature_extraction_report_v1.json
Document/SomaMind_Subject_Feature_Extraction_Report.md
```

注意：

- 脚本只处理 `train_eligible=true` 的视频
- `smoke_test_only` 会被跳过
- 有可训练视频时，需要 Python 环境具备 `numpy`、`cv2`、`mediapipe`

### Step 7：训练 subject-level baseline

```powershell
python ai_engine/scripts/train_somamind_subject_baseline.py
```

成功产物：

```text
experiments/somamind_subject_baseline/training_manifest.json
experiments/somamind_subject_baseline/metrics.json
experiments/somamind_subject_baseline/cv_predictions.csv
experiments/somamind_subject_baseline/feature_importance.csv
Document/SomaMind_Subject_Level_Baseline_Report.md
```

训练门槛：

- 至少 1 行 subject features
- 每条训练样本必须有 `subject_id`
- 至少一种心理标签来源
- 至少 1 个数值特征
- 至少 2 个 labeled subjects 才能 sanity training
- 建议 10-15 个 subjects 后再形成可汇报 baseline

## 11. 数据划分要求

严禁按视频片段随机划分训练集和测试集。

必须按 `subject_id` 分组：

```text
train: 70% subjects
val: 15% subjects
test: 15% subjects
```

小样本阶段使用：

```text
Leave-One-Subject-Out
GroupKFold(group=subject_id)
```

禁止：

- 同一 subject 同时出现在 train 和 test
- 同一 session 的不同片段跨集合
- 先切片再随机拆分

## 12. 现场采集表单清单

每个 subject 采集当天必须完成：

- subject 编号
- 年龄、性别、年级、机构、经验水平、惯用手
- 授权状态
- session 编号
- 采集日期
- 任务类型
- 场地
- 设备和机位
- 视频编号
- 视频路径
- 帧率、分辨率、时长、文件大小
- 阶段标注
- 行为标注
- 量表或专家评分
- 质量报告

## 13. 最小交付包验收清单

### 单个训练视频

- [ ] `videos.csv` 有该 `video_id`
- [ ] `session_id` 能关联到 `sessions.csv`
- [ ] `subject_id` 能关联到 `subjects.csv`
- [ ] `consent_status` 是有效同意状态
- [ ] 视频时长 >= 30 秒
- [ ] FPS >= 25
- [ ] 分辨率至少 720p
- [ ] 有阶段标注
- [ ] 有行为标注
- [ ] 有量表或专家评分
- [ ] 有质量报告 JSON
- [ ] `accepted_for_training=true`
- [ ] 校验脚本输出 `train_eligible=true`

### 第一批 sanity training

- [ ] 至少 2 个 labeled subjects
- [ ] 每个 subject 至少 1 段可训练视频
- [ ] 至少一个目标字段可训练
- [ ] 特征提取产出非空 `subject_features_v1.csv`
- [ ] baseline 脚本状态不是 `not_enough_data`

### 第一版可汇报 baseline

- [ ] 至少 10-15 个 labeled subjects
- [ ] 按 `subject_id` 分组评估
- [ ] 有 manifest、metrics、predictions、feature importance
- [ ] 报告明确样本量和适用边界
- [ ] 模型结果只作为研究辅助，不作为心理诊断

## 14. 首批采集建议

第一批不要追求复杂模型，优先保证数据闭环完整。

推荐顺序：

1. 先采集 2 个 subject，每人 1 段 60-90 秒视频。
2. 同日补齐量表或专家评分，先固定 `anxiety_score` 或 `anxiety_level` 一个主目标。
3. 完成阶段标注和行为标注。
4. 生成质量报告并运行数据校验。
5. 跑特征提取和 subject-level baseline，确认不再是 `not_enough_data`。
6. 再扩展到 10-15 个 subject，形成第一版可汇报 baseline。

## 15. 关键边界

- 不采集无授权未成年人视频
- 不在 Git 中保存原始视频或可识别身份信息
- 不把公开视频标签写入 SomaMind 心理标签字段
- 不把 smoke-test 样本当作训练样本
- 不按视频片段随机拆分数据集
- 不把当前模型输出包装成心理诊断

