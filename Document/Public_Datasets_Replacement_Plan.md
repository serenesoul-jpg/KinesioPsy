# 公开替代数据集执行计划

## 目标

EmoReact 需要 EULA 和机构身份提交，短期会阻塞第一批真实可训练样本建设。因此将 EmoReact 降级为“申请后增强项”，同时启用更容易落地的公开替代数据组合。

## 新优先级

### P2A：Children's Emotional Expression Dataset: AUs and Valence Time Series

官方来源：<https://data.mendeley.com/datasets/3fgwr2bwc9/1>

当前结论：优先替代 EmoReact 进入第一批儿童情绪时序实验。

公开页面记录的信息：

- 发布日期：2025-07-29
- 版本：1
- DOI：10.17632/3fgwr2bwc9.1
- 内容：儿童面部表情的时间序列数据
- 标签：AU01-AU25 frame-level vectors，以及 positive / neutral / negative valence
- 许可：CC BY 4.0

训练目标：

- AU 时间序列清洗和窗口化
- AU -> valence 三分类基线
- 小样本 Logistic Regression / Random Forest / XGBoost
- TCN/BiLSTM 作为后续序列模型对照
- 面部分支的标签命名空间与质量报告流程

限制：

- 没有原始视频，不能验证人脸检测、姿态检测或视频解码
- Valence 不是 SomaMind 心理量表标签，不能写入心理筛查字段
- 使用时必须保留署名和 DOI

映射目录：

```text
data/mvp/public/staging/child_au_valence/
  README.md
  manifest.csv
  labels.csv
  splits.csv
  schema.md

data/mvp/public/raw/child_au_valence/
  *.csv

data/mvp/public/derived/face_features/child_au_valence/
  *.parquet or *.csv
```

### P2B：CAER / CAER-S

官方来源：<https://caer-dataset.github.io/>

当前结论：作为视频级 face + context 情绪识别支线，排在儿童 AU/Valence 之后。

公开页面记录的信息：

- CAER benchmark 包含超过 13,000 个标注视频
- CAER-S 包含约 70k 从 CAER 抽帧得到的图片
- 7 类扩展情绪标签
- 可用于 research purposes
- 原视频版权仍归原始所有者

训练目标：

- face crop + context crop 双流特征
- 视频窗口分类和帧采样策略
- late fusion / adaptive fusion 工程验证
- 对比“只看脸”和“脸 + 场景”的差异

限制：

- 不是儿童专用数据
- 原视频版权复杂，不做重新分发
- 只在研究用途和本地 raw 存储下使用

### P2C：FER2013

来源：Kaggle 常见 FER2013 镜像。

当前结论：只作为 face classifier smoke test，不作为主线数据。

训练目标：

- 图像分类管线 smoke test
- face branch 输入输出格式验证
- 低成本检查模型训练脚本和评估脚本

限制：

- 48x48 灰度图，质量低
- 不是儿童专用
- 许可状态需要下载前再次核验

## EmoReact 新状态

EmoReact 不删除，继续保留为：

- access_status: `eula_form_required`
- download_status: `blocked_until_user_submission`
- usage: `post_approval_child_video_enhancement`

它不再阻塞第一批公开数据实验。

## 第一批实验验收标准

儿童 AU/Valence 进入实验前必须满足：

- [ ] 官方来源、DOI、版本、许可已登记
- [ ] 原始 CSV 放入 `data/mvp/public/raw/child_au_valence/`
- [ ] 不把 valence 写入 SomaMind 心理量表字段
- [ ] 每条样本有 `asset_id`
- [ ] AU 字段范围和缺失值检查通过
- [ ] 时间序列按样本切分，不能按帧随机切分
- [ ] `feature_manifests.csv` 记录派生特征路径、schema 和提取器版本

CAER/FER2013 进入实验前必须满足：

- [ ] 许可和下载方式再次记录
- [ ] 原始图片/视频不进入 Git
- [ ] 原始标签命名空间保留
- [ ] 不写入 SomaMind 心理标签字段

## 推荐下一步

先下载或登记 Mendeley 儿童 AU/Valence 的 CSV 文件，建立解析器：

```text
raw CSV -> manifest.csv / labels.csv -> derived face_features -> baseline valence classifier
```
## 2026-08-06 Mendeley 页面核验补充

已通过 Mendeley Data 页面确认以下元数据：

- 标题：Children’s Emotional Expression Dataset: Action Units and Valence Time Series
- DOI：10.17632/3fgwr2bwc9.1
- 发布时间：2025-07-29
- 版本：1
- 许可：Creative Commons Attribution 4.0 International
- 描述：每个样本包含 frame-level AU01-AU25 CSV 和对齐的 positive / neutral / negative valence CSV

当前限制：页面 HTML 可访问，但直接尝试的两个 API 文件清单路径未成功返回文件列表。后续下载优先使用页面 `Download All` 或继续探索 Mendeley 文件 API。下载前无需 EULA，但需要保留 CC BY 4.0 署名和 DOI。
## 2026-08-06 首批真实样本导入结果

`PUB_CHILD_AU_VALENCE` 已完成首批真实数据落地：

- 原始 AU CSV：50 个，位于 `data/mvp/public/raw/child_au_valence/AUs/`
- 原始 Valence CSV：50 个，位于 `data/mvp/public/raw/child_au_valence/Valences/`
- 配对序列：50 条
- staging 清单：`data/mvp/public/staging/child_au_valence/manifest.csv`
- 下载报告：`data/mvp/public/staging/child_au_valence/download_report.json`
- 序列级特征：`data/mvp/public/derived/child_au_valence/sequence_summary_v1.csv`
- 质量报告：`data/mvp/public/quality_reports/PUB_CHILD_AU_VALENCE_summary.json`

导入脚本：

- `ai_engine/scripts/download_child_au_valence.py`
- `ai_engine/scripts/extract_child_au_valence_features.py`

质量摘要：

- sequence_count: 50
- frame_count_min: 6
- frame_count_max: 31
- frame_count_mean: 16.42

当前数据已经可以进入第一个公开儿童 AU -> valence 基线实验，但仍不能作为 SomaMind 心理筛查标签。
