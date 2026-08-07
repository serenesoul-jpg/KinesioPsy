# SomaMind 自有数据 MVP 与 Subject-Level Baseline 下一阶段计划

生成日期：2026-08-07

## 阶段定位

当前公开数据实验已经完成到“方法验证”阶段：AU -> Valence 的 sequence/window/TCN/temporal classifier/fold-internal validation 都已经形成可复现基线。下一阶段不再继续追公开数据集上的边际提升，而是转入 SomaMind 自有数据建设。

公开数据的作用保持为：验证姿态、面部、时序建模、分组划分、质量控制和评估流程。公开数据标签不能写入 SomaMind 心理量表字段，也不能替代自有心理标签。

## 下一阶段目标

建设第一批可进入训练的 SomaMind 自有 MVP 数据集，并训练第一个 subject-level baseline。

该阶段的核心交付不是复杂模型，而是一个可信的数据闭环：从视频采集、任务阶段标注、行为标注、心理标签、质量报告，到被试级划分和可复现训练评估。

## 执行顺序

### 1. 冻结公开数据方法验证结果

状态：已完成，作为后续技术参考基线。

保留以下公开数据实验作为只读参考：

- `Document/Child_AU_Valence_Frozen_Temporal_Baseline.md`
- `Document/Child_AU_Valence_Calibrated_vs_Frozen_Comparison.md`
- `experiments/child_au_valence_frozen_temporal_baseline/manifest.json`

后续不再把公开 AU/Valence 指标当作 SomaMind 业务目标，只作为模型训练与评估流程样板。

### 2. 完成 SomaMind MVP 数据规范

需要固定以下字段和模板：

- `subject_id`：被试唯一编号，必须贯穿视频、任务、量表、专家评分和特征文件
- `session_id`：一次采集会话编号
- `video_id`：视频编号，关联原始视频或脱敏后视频
- `task_phase`：任务阶段，例如准备、观察、对抗、恢复、访谈等
- `phase_start_time` / `phase_end_time`：阶段时间边界
- `behavior_label`：可观察行为标签，例如回避、迟疑、冻结、冲动、攻击性、协作、恢复速度等
- `scale_score`：心理量表分数，必须记录量表名称、版本、填写人和时间
- `expert_rating`：专家评分，必须记录评分人、评分维度、评分标准和是否双评
- `quality_metrics`：帧率、分辨率、时长、有效姿态帧比例、关键点 visibility、遮挡、多人干扰、是否可训练

验收标准：

- 每条训练样本必须能追溯到 `subject_id` 和 `session_id`
- 每个视频必须至少有一个明确任务阶段
- 进入训练的数据必须有质量报告
- 心理标签必须来自 SomaMind 自有量表或专家评分，不得来自公开情绪/valence 标签
- 所有训练/验证/测试划分必须按 `subject_id` 分组，禁止按视频片段随机拆分

### 3. 收集第一批真实样本

建议第一批目标：

- 最小可用：10-15 名被试，每名 1-2 个 session
- 更稳妥：20-30 名被试，每名 1-2 个 session
- 每个 session 至少包含一个结构化动作/对抗任务和一个恢复/静息片段

每个被试至少需要：

- 一段标准化采集视频
- `subjects.csv` 记录
- `sessions.csv` 记录
- `videos.csv` 记录
- `phase_annotations.csv` 阶段标注
- `behavior_annotations.csv` 行为标注
- `scale_scores.csv` 或 `expert_ratings.csv` 中至少一种心理标签
- `quality_reports/*.json` 质量报告

### 4. 跑数据校验与 QA 报告

先使用现有模板和校验脚本：

- `data/mvp/templates/`
- `data/mvp/current/`
- `ai_engine/scripts/validate_mvp_dataset.py`

需要补强的校验项：

- `subject_id` 是否跨表一致
- session/video/phase 是否完整关联
- 阶段时间是否超出视频时长
- 训练候选样本是否有心理标签
- 训练候选样本是否有质量报告
- 同一 `subject_id` 是否可能跨 train/test 泄漏

验收标准：

- 校验脚本通过
- 每个样本有明确 `train_eligible` 状态
- 不合格样本有明确原因，例如缺标签、有效帧不足、遮挡严重、阶段缺失
- QA 报告可以直接告诉我们哪些样本能训练，哪些只能烟雾测试

### 5. 训练第一个自有 subject-level baseline

第一版模型不追求复杂度，优先可解释与防泄漏：

- 输入：每个 subject/session 的姿态窗口特征、阶段聚合特征、质量特征
- 目标：SomaMind 自有心理标签，例如量表分段、专家评分等级或风险标记
- 划分：GroupKFold 或 LOSO，group=`subject_id`
- 模型：Logistic Regression、Ridge/ElasticNet、Random Forest
- 输出：每个 subject 的预测、置信度、质量说明、人工复核标记

验收标准：

- 训练脚本固定随机种子和数据版本
- 无 subject leakage
- 输出总体指标、fold 指标和混淆矩阵/回归误差
- 输出特征重要性或可解释分析
- 产出 Markdown 报告，明确样本量不足带来的限制

## 文件与目录建议

继续使用现有目录结构：

- 自有数据模板：`data/mvp/templates/`
- 自有数据当前集：`data/mvp/current/`
- 质量报告：`data/mvp/current/quality_reports/`
- 自有实验结果：`experiments/somamind_subject_baseline/`
- 自有训练报告：`Document/SomaMind_Subject_Level_Baseline_Report.md`

建议新增脚本：

- `ai_engine/scripts/validate_somamind_current_dataset.py`
- `ai_engine/scripts/extract_somamind_subject_features.py`
- `ai_engine/scripts/train_somamind_subject_baseline.py`

## 当前不做的事

- 不把公开 valence/emotion 标签当作 SomaMind 心理标签
- 不训练生产心理诊断模型
- 不引入大模型或复杂 TCN/BiLSTM 作为第一版自有数据模型
- 不按视频片段随机切 train/test
- 不上传原始视频、敏感个人信息、未脱敏数据或受限公开数据到 GitHub

## 下一步执行建议

优先执行 `validate_somamind_current_dataset.py` 的增强版，实现跨表一致性、标签完整性、质量报告完整性和 subject-level split 泄漏检查。只有数据校验通过后，再进入特征提取和 subject-level baseline 训练。
