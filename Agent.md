# SomaMind Agent Project Context

## 项目目标

SomaMind（体心共育）通过剑术、武术等对抗场景中的自然身体反应，提取可解释的行为特征，辅助心理筛查和长期成长档案分析。

系统不能把模型输出包装成单独的心理诊断。所有结果需要包含数据质量、模型置信度和人工复核状态。

## 当前工程基线

- AI 引擎：`ai_engine/somamind_ai/`
- 当前链路：MediaPipe BlazePose -> 运动学特征 -> PsychologicalMapper
- 后端：FastAPI + Celery + Redis + SQLAlchemy
- 当前 Worker 仍使用模拟姿态提取和模拟报告生成
- 当前真实模型训练尚未完成，规则映射只是占位基线

## 约定的技术路线

采用：

1. 可解释姿态基线
2. 面部支路和量表支路
3. 质量感知的 late fusion
4. 数据量足够后再使用 TCN/BiLSTM/Attention

核心工程原则：

- 先处理标签质量、被试级数据划分、坐标归一化和关键点质量
- 不允许同一被试的片段跨训练集和测试集
- 先使用 Logistic Regression、Random Forest、XGBoost 等小样本友好模型
- 所有模型输出都要带模型版本、置信度和人工复核标记
- 外部数据集只用于预训练或方法验证，最终校准必须使用 SomaMind 自有数据
- 原始视频按合规策略处理，推理后优先删除，只保留脱敏特征和结果

## 实现优先级

### 第一优先级

- 在 `ai_engine/somamind_ai/pose/mediapipe_blazepose.py` 中实现 One Euro Filter
- 完成低可见度过滤、缺失帧处理、髋部中心化和人体尺度归一化
- 在 `ai_engine/somamind_ai/features/feature_extractor.py` 中实现窗口化运动特征
- 将 `backend/app/worker/tasks.py` 的模拟推理替换为真实 Pipeline

### 第二优先级

- 建立任务阶段和事件标注
- 建立被试级训练/验证数据协议
- 将 `PsychologicalMapper` 替换为可加载的监督模型
- 加入 SHAP、置信度校准和人工复核规则

### 第三优先级

- 接入 OpenFace 3.0 或 Py-Feat 面部支路
- 使用 late fusion 融合姿态、面部和量表结果
- 增加纵向趋势、模型漂移和群体公平性评估

### 后续阶段

- 在样本量和标签质量足够后评估 TCN、BiLSTM + Attention 等时序模型
- 可用 Ultralytics 作为人体检测、跟踪和 YOLO-Pose 对照基线
- 直接复用 Ultralytics 代码前确认 AGPL-3.0 许可证边界

## 论文方法对应关系

- One Euro Filter：姿态序列平滑
- MediaPipe gait / OpenPose ASD：姿态、固定窗口和运动学特征
- Wearable Internalizing：任务分阶段、小样本模型、LOSO
- FACES：标签异质性、质量控制和被试级划分
- OpenFace 3.0 / Py-Feat：面部 AU、视线和头部姿态
- ST-MERN：时空联合特征和可解释性
- 多模态综述：先使用 late fusion
- Digital Motor Markers / PyBodyTrack：标准化、可解释的动作指标

## 详细计划

完整的实施路线保存在：

`D:\Users\liuch\Desktop\2026暑\KinesioPsy\Document\AI_Implementation_Plan.md`

数据准备、数据边界和实验验收标准保存在：

`D:\Users\liuch\Desktop\2026暑\KinesioPsy\Document\Data_Requirements_and_Acceptance_Plan.md`

后续代码修改应优先遵循该计划，并保持 AI 引擎与后端业务层解耦。

## 数据工作原则

- 当前单条 MP4 样本只能作为烟雾测试和流程验证，不作为训练样本或论文结论依据
- 训练样本至少需要标准化视频、`subject_id`、任务阶段标注、行为标注和心理标签
- 联网补充的数据只能用于姿态/面部算法验证、预训练或对照实验，不能替代 SomaMind 自有心理标签
- 所有实验必须保留数据质量报告，包含有效姿态帧比例、关键点 visibility、时长、帧率、分辨率、遮挡情况和是否可进入训练
- 训练、验证和测试必须按被试划分，禁止按视频片段随机拆分
## 数据最小可用集

- 工作目录：`D:\Users\liuch\Desktop\2026暑\KinesioPsy\data\mvp`
- 模板目录：`data/mvp/templates`
- 烟雾样本清单：`data/mvp/manifests/smoke_test_videos.csv`
- 校验脚本：`ai_engine/scripts/validate_mvp_dataset.py`
- 当前单视频样本只作为 `smoke_test_only`，不进入训练集
- 后续新增样本必须先过模板和质量检查，再进入标注与训练流程
## 公开数据工作区

- 工作目录：`D:\Users\liuch\Desktop\2026暑\KinesioPsy\data\mvp\public`
- 执行计划：`D:\Users\liuch\Desktop\2026暑\KinesioPsy\Document\Public_Datasets_Execution_Plan.md`
- 先只做公开数据登记、许可核对和特征提取映射，不把公开标签写入 SomaMind 心理标签字段
- 公共数据只用于姿态/面部/跟踪/融合基线，不作为最终心理筛查训练集
## 公开数据 P0 状态

- 数据集登记表：`data/mvp/public/datasets.csv`
- 下载队列：`data/mvp/public/download_queue.csv`
- 许可审查表：`data/mvp/public/license_review.csv`
- 登记校验脚本：`ai_engine/scripts/validate_public_dataset_registry.py`
- 当前校验状态：`Public dataset registry validation passed.`
- 下一步优先处理：`PUB_COCO_POSE`，先做小子集下载、资产登记和 COCO keypoint 解析器
## 公开数据 P1 状态

- COCO-Pose 子集已导入 5 个样本
- 资产登记：`data/mvp/public/assets.csv`
- 标注登记：`data/mvp/public/annotations.csv`
- 质量报告：`data/mvp/public/quality_reports/`
- 下载队列中 `PUB_COCO_POSE` 已更新为 `subset_downloaded`
- 下一步：把 COCO 子集扩展到更多样本，或开始为 EmoReact 准备许可与解析器
## EmoReact staging 状态

- 计划文档：`Document/EmoReact_Staging_Plan.md`
- EULA/访问记录：`Document/EmoReact_EULA_Access_Record.md`
- 工作目录：`data/mvp/public/staging/emoreact`
- 访问申请模板：`data/mvp/public/staging/emoreact/access_request.md`
- 元数据模板：`manifest.csv`, `splits.csv`, `labels.csv`
- 校验脚本：`ai_engine/scripts/validate_emoreact_staging.py`
- 当前校验状态：`EmoReact staging validation passed.`
- EULA 状态：官方 Google Form 访问方式已确认，需项目负责人或数据责任人使用真实姓名、机构邮箱、机构地址和 EULA 确认自行提交
- 下载状态：未获批前禁止下载或进入训练；获批后原始视频只放 `data/mvp/public/raw/emoreact/`，不进入 Git
## 公开数据替代路线状态

- 替代计划：`Document/Public_Datasets_Replacement_Plan.md`
- EmoReact 已降级为申请后增强项，不再阻塞第一批公开数据实验
- 新优先主线：`PUB_CHILD_AU_VALENCE`，Mendeley Children's Emotional Expression Dataset: AUs and Valence Time Series
- 儿童 AU/Valence staging：`data/mvp/public/staging/child_au_valence`
- CAER staging：`data/mvp/public/staging/caer`
- FER2013 staging：`data/mvp/public/staging/fer2013`
- 新映射文档：`data/mvp/public/mappings/child_au_valence.md`, `caer.md`, `fer2013.md`
- 替代 staging 校验脚本：`ai_engine/scripts/validate_public_replacement_staging.py`
- 数据边界：公开 valence/emotion 标签只能用于公开标签命名空间和方法验证，不能写入 SomaMind 心理量表或专家评分字段
## PUB_CHILD_AU_VALENCE 当前状态

- 原始数据已下载：50 个 AU CSV + 50 个 Valence CSV
- 原始数据目录：`data/mvp/public/raw/child_au_valence/`
- staging 清单：`data/mvp/public/staging/child_au_valence/manifest.csv`
- 下载报告：`data/mvp/public/staging/child_au_valence/download_report.json`
- 特征表：`data/mvp/public/derived/child_au_valence/sequence_summary_v1.csv`
- 质量报告：`data/mvp/public/quality_reports/PUB_CHILD_AU_VALENCE_summary.json`
- 导入脚本：`ai_engine/scripts/download_child_au_valence.py`
- 特征脚本：`ai_engine/scripts/extract_child_au_valence_features.py`
- 队列状态：`downloaded_and_featured`
- 下一步：训练 AU -> valence 的第一个公开儿童时序/摘要特征 baseline
## PUB_CHILD_AU_VALENCE baseline 状态

- 首个 AU -> Valence baseline 已完成
- 训练脚本：`ai_engine/scripts/train_child_au_valence_baseline.py`
- 报告：`Document/Child_AU_Valence_Baseline_Report.md`
- 运行环境：`C:\Users\liuch\.codex\visualizations\2026\08\05\019fd238-6ebf-7641-a437-a300fed72cf3\somamind_ai_venv`
- 最佳回归模型：`ridge`
- 最佳分类模型：`logistic_regression`
- 回归指标：MAE 0.1404, RMSE 0.1724, R2 0.3688
- 分类指标：Accuracy 0.6000, Balanced Accuracy 0.5222, Macro F1 0.5244
- 下一步建议：做 frame/window 级别基线，但继续按 sequence prefix 分组
## PUB_CHILD_AU_VALENCE window baseline 状态

- 窗口级 baseline 已完成
- 训练脚本：`ai_engine/scripts/train_child_au_valence_window_baseline.py`
- 报告：`Document/Child_AU_Valence_Window_Baseline_Report.md`
- 窗口数：621
- 窗口大小：5，步长：1
- 最佳回归模型：`ridge`
- 最佳分类模型：`random_forest`（Accuracy 更高），`logistic_regression`（Balanced Accuracy / Macro F1 更稳）
- 回归指标：MAE 0.2151, RMSE 0.2696, R2 0.1400
- 分类指标：
  - `random_forest` Accuracy 0.5717
  - `logistic_regression` Balanced Accuracy 0.4824, Macro F1 0.4687
- 下一步建议：尝试更长窗口或轻量时序模型，同时保持按 sequence prefix 分组

## PUB_CHILD_AU_VALENCE TCN baseline 状态

- 轻量 TCN frame-level baseline 已完成
- 训练脚本：`ai_engine/scripts/train_child_au_valence_tcn.py`
- 报告：`Document/Child_AU_Valence_TCN_Baseline_Report.md`
- 比较报告：`Document/Child_AU_Valence_Model_Comparison.md`
- 预测输出：`experiments/child_au_valence_tcn_baseline/frame_cv_predictions.csv`
- 指标输出：`experiments/child_au_valence_tcn_baseline/metrics.json`
- 数据张量：`data/mvp/public/derived/child_au_valence/sequence_tensors_v1.npz`
- 冻结分组折：`data/mvp/public/derived/child_au_valence/sequence_group_folds_v1.json`
- 训练粒度：50 条序列、821 个有效帧、12 个 AU 特征、按 sequence prefix 分组
- 回归指标：MAE 0.1772, RMSE 0.2258, R2 0.2587
- 由回归阈值转换的分类指标：Accuracy 0.5566, Balanced Accuracy 0.5222, Macro F1 0.5151
- 已超过 window baseline 验收线：MAE 从 0.2151 改善到 0.1772，Macro F1 从 0.4687 改善到 0.5151
- 风险：Fold 2 明显不稳定，当前 TCN 只能作为公开数据方法验证 baseline，不能作为 SomaMind 心理标签模型
- 下一步建议：分析 Fold 2 误差来源，尝试专用 temporal classifier 或更强正则化，并保持同一冻结 GroupKFold

## PUB_CHILD_AU_VALENCE Fold 2 与 temporal variants 状态

- Fold 2 误差诊断已完成
- 诊断脚本：`ai_engine/scripts/diagnose_child_au_valence_fold_errors.py`
- 诊断报告：`Document/Child_AU_Valence_Fold2_Diagnostics.md`
- 诊断产物：`experiments/child_au_valence_fold_diagnostics/`
- Fold 2 主要误差来源：正向预测偏置，尤其集中在 `E01`；真实类别分布为 negative 59 / neutral 31 / positive 29，原始 TCN 预测为 negative 6 / neutral 32 / positive 81
- temporal variants 训练脚本：`ai_engine/scripts/train_child_au_valence_temporal_variants.py`
- variants 报告：`Document/Child_AU_Valence_Temporal_Variants_Report.md`
- variants 对比报告：`Document/Child_AU_Valence_Temporal_Experiment_Comparison.md`
- variants 产物目录：`experiments/child_au_valence_temporal_variants/`
- `regularized_tcn_huber`：总体 MAE 0.1757，Fold 2 MAE 0.1871；比原始 TCN 的总体 MAE 0.1772 和 Fold 2 MAE 0.2213 更稳，但阈值分类 Macro F1 降到 0.4958
- `tcn_classifier`：总体 Accuracy 0.6078，Balanced Accuracy 0.5640，Macro F1 0.5652；优于原始 TCN 的 Macro F1 0.5151，但 Fold 2 Macro F1 仅 0.4314
- 当前结论：回归路径优先保留 `regularized_tcn_huber` 作为候选；分类路径保留 `tcn_classifier` 作为候选；两者都仍只属于公开数据方法验证，不进入 SomaMind 心理标签生产链路
- 下一步建议：做 group-aware calibration 或 fold-internal validation，继续在同一冻结 GroupKFold 上评估，目标是降低 Fold 2 的 group/domain shift

## PUB_CHILD_AU_VALENCE frozen baseline 与 calibrated validation 状态

- 已固定三模型不可变比较基线，并记录 SHA-256
- 冻结脚本：`ai_engine/scripts/freeze_child_au_valence_temporal_baseline.py`
- 冻结文档：`Document/Child_AU_Valence_Frozen_Temporal_Baseline.md`
- 冻结 manifest：`experiments/child_au_valence_frozen_temporal_baseline/manifest.json`
- 已实现 outer frozen GroupKFold + inner group-disjoint validation + train-only calibration
- 校准训练脚本：`ai_engine/scripts/train_child_au_valence_calibrated_temporal.py`
- 校准报告：`Document/Child_AU_Valence_Calibrated_Temporal_Report.md`
- 校准对比脚本：`ai_engine/scripts/compare_child_au_valence_calibrated_temporal.py`
- 校准对比报告：`Document/Child_AU_Valence_Calibrated_vs_Frozen_Comparison.md`
- 回归结论：`inner_validated_calibrated_tcn_huber` 总体 MAE 0.1867、Fold 2 MAE 0.1986，均差于 frozen `regularized_tcn_huber` 的总体 MAE 0.1757、Fold 2 MAE 0.1871，因此不替换回归候选
- 分类结论：`inner_validated_calibrated_tcn_classifier` 总体 Macro F1 0.5624，略低于 frozen `tcn_classifier` 的 0.5652；但 Fold 2 Macro F1 从 0.4314 提升到 0.5064，可保留为 Fold 2 鲁棒性实验候选
- 当前推荐状态：回归候选继续使用 frozen `regularized_tcn_huber`；总体分类候选继续使用 frozen `tcn_classifier`；Fold 2 鲁棒性候选保留 calibrated classifier
- 下一步建议：做更温和的 group-aware classifier calibration 或受全局稳定性约束的 class-bias/threshold 搜索，不再尝试当前形式的回归仿射校准
