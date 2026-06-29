# 文献与开源资源库

> 体心共育（SomaMind）项目 — 面部表情 / 儿童肢体动作 / 多模态心理筛查  
> 更新日期：2026-06

本目录汇总前期调研的**必读学术文献**与**核心开源工具**，供数据标注、特征工程与模型训练参考。

---

## 目录结构

```
Document/paper/
├── README.md                 # 本索引（阅读顺序 + 引用）
├── references.bib            # BibTeX 参考文献
├── literature/               # 学术论文 PDF（已下载）
├── surveys/                  # 综述类 PDF
├── ethics/                   # 伦理与合规指南 PDF
└── repos/                    # 开源仓库（浅克隆）
    ├── py-feat/
    ├── OpenFace-3.0/
    ├── PyBodyTrack/
    └── FACES-dataset/
```

---

## 一、推荐阅读顺序

| 顺序 | 主题 | 本地文件 | 优先级 |
|------|------|----------|--------|
| 1 | FACES 大规模青少年面部心理研究 | `literature/01_*.pdf` | ⭐⭐⭐ |
| 2 | 儿童早期内化障碍（可穿戴/应激任务） | `literature/02_*.pdf` | ⭐⭐⭐ |
| 3 | EmoReact + ST-MERN 儿童情绪 | `literature/03_*.pdf` | ⭐⭐⭐ |
| 4 | OpenPose 姿态 → ASD 预测 | `literature/04_*.pdf` | ⭐⭐ |
| 5 | MediaPipe 步态 → ASD | `literature/05_*.pdf` | ⭐⭐ |
| 6 | OpenFace 3.0 工具论文 | `literature/06_*.pdf` | ⭐⭐⭐ |
| 7 | Py-Feat 工具论文 | `literature/07_*.pdf` | ⭐⭐⭐ |
| 8 | One Euro Filter 平滑算法 | `literature/08_*.pdf` | ⭐⭐⭐ |
| 9 | 多模态情感识别综述（Late Fusion） | `surveys/09_*.pdf` | ⭐⭐⭐ |
| 10 | 数字运动标记与 ASD 临床转化 | `literature/13_*.pdf` | ⭐⭐ |
| 11 | PyBodyTrack 运动量化库 | `literature/15_*.pdf` | ⭐⭐ |
| 12 | 语音检测早期焦虑（补充） | `literature/14_*.pdf` | ⭐ |
| — | EDPB 视频设备指南 | `ethics/11_*.pdf` | ⭐⭐⭐ |
| — | 英国儿童生物特征数据指南 | `ethics/12_*.pdf` | ⭐⭐⭐ |
| — | EDPB 人脸识别执法指南 | `ethics/13_*.pdf` | ⭐⭐ |

---

## 二、学术文献清单

### 2.1 儿童与青少年心理/情绪评估

#### [01] FACES：11,427 名青少年面部视频与心理健康

| 项目 | 内容 |
|------|------|
| **标题** | Faces of the Mind: Unveiling Mental Health States Through Facial Expressions in 11,427 Adolescents |
| **作者** | Xu Xiao et al. |
| **期刊** | IEEE Transactions on Affective Computing, 2026 |
| **本地** | `literature/01_FACES_Xu2024_Faces_of_the_Mind.pdf` |
| **在线** | [arXiv:2405.20072](https://arxiv.org/abs/2405.20072) · [DOI](https://doi.org/10.1109/taffc.2026.3656335) |
| **要点** | 最大规模青少年中性朗读面部数据集；DASS-21 量表对齐；SDI 指标处理症状异质性；凝视与面部特征作为情绪障碍标记 |
| **代码** | `repos/FACES-dataset/` · [GitHub njnklab/FACES](https://github.com/njnklab/FACES) |

#### [02] 3–7 岁儿童内化障碍：可穿戴传感器 + 机器学习

| 项目 | 内容 |
|------|------|
| **标题** | Rapid detection of internalizing diagnosis in young children enabled by wearable sensors and machine learning |
| **作者** | Egger et al. |
| **期刊** | PLOS ONE, 2019 |
| **本地** | `literature/02_PLOS_ONE_Wearable_Internalizing_3-7yo.pdf` |
| **在线** | [DOI:10.1371/journal.pone.0210267](https://doi.org/10.1371/journal.pone.0210267) |
| **要点** | 恐惧诱发任务 + IMU 运动数据；约 81% 准确率识别内化障碍；优于部分家长自评量表；与 TSST-C 诱发范式思路相近 |

#### [03] EmoReact + ST-MERN：儿童时空多模态情绪识别

| 项目 | 内容 |
|------|------|
| **标题** | Spatiotemporal multimodal emotion recognition using Temporal video sequences and pose features for child emotion classification |
| **期刊** | Scientific Reports, 2025 |
| **本地** | `literature/03_ST-MERN_EmoReact_Child_Emotion.pdf` |
| **在线** | [DOI:10.1038/s41598-025-25813-8](https://doi.org/10.1038/s41598-025-25813-8) |
| **要点** | 儿童表情更直接、与成人差异大；融合视频时序 + 姿态 latent 特征；BiLSTM-Attn / TCN / LSTM |

#### [14] 语音检测早期儿童焦虑/抑郁（补充）

| 项目 | 内容 |
|------|------|
| **标题** | Giving Voice to Vulnerable Children: Machine Learning Analysis of Speech Detects Anxiety and Depression in Early Childhood |
| **本地** | `literature/14_Speech_Anxiety_Early_Childhood.pdf` |
| **在线** | [PubMed:31034426](https://pubmed.ncbi.nlm.nih.gov/31034426/) |
| **要点** | 3 分钟语音任务；80% 准确率；低基频、重复语调等与内化障碍相关 |

---

### 2.2 肢体动作与多模态融合

#### [04] OpenPose 2D 姿态 → 幼儿 ASD 自动预测

| 项目 | 内容 |
|------|------|
| **标题** | Using 2D video-based pose estimation for automated prediction of autism spectrum disorders in young children |
| **期刊** | Scientific Reports, 2021 |
| **本地** | `literature/04_OpenPose_ASD_Prediction_Young_Children.pdf` |
| **在线** | [DOI:10.1038/s41598-021-94378-z](https://doi.org/10.1038/s41598-021-94378-z) |
| **要点** | OpenPose 骨骼点 + CNN-LSTM；社交互动视频；准确率 > 80% |

#### [05] MediaPipe 步态分析 → ASD 早期检测

| 项目 | 内容 |
|------|------|
| **标题** | Early detection of autism spectrum disorder: gait deviations and machine learning |
| **期刊** | Scientific Reports, 2025 |
| **本地** | `literature/05_MediaPipe_Gait_ASD_Detection.pdf` |
| **在线** | [DOI:10.1038/s41598-025-85348-w](https://doi.org/10.1038/s41598-025-85348-w) |
| **要点** | 单 RGB 摄像头 + BlazePose；步长、肘/肩角度等运动学特征；Logit 回归准确率 0.82 |

#### [13] 数字运动标记（DMM）临床转化综述

| 项目 | 内容 |
|------|------|
| **标题** | Digital motor markers for early autism detection: promise, pitfalls, and a path to clinics |
| **期刊** | Frontiers in Psychiatry, 2025 |
| **本地** | `literature/13_Frontiers_Digital_Motor_Markers_ASD.pdf` |
| **在线** | [DOI:10.3389/fpsyt.2025.1720138](https://doi.org/10.3389/fpsyt.2025.1720138) |
| **要点** | OpenPose/MediaPipe 从普通视频提取运动学特征；标准化与可解释性挑战 |

#### [09] 多模态情感识别综述（含 Late Fusion）

| 项目 | 内容 |
|------|------|
| **标题** | A Survey of Deep Learning-Based Multimodal Emotion Recognition: Speech, Text, and Face |
| **本地** | `surveys/09_Multimodal_Emotion_Recognition_Survey.pdf` |
| **在线** | [Semantic Scholar](https://www.semanticscholar.org/paper/A-Survey-of-Deep-Learning-Based-Multimodal-Emotion) |
| **要点** | Early / Late / Hybrid Fusion 对比；Late Fusion 模块化、可处理单模态缺失 |

**延伸阅读（需机构访问或在线阅读）：**

- [MDPI 多模态情感识别综合综述](https://www.mdpi.com/2313-7673/10/7/418) — 决策级融合与混合融合策略

---

### 2.3 工具论文

#### [06] OpenFace 3.0

| 项目 | 内容 |
|------|------|
| **标题** | OpenFace 3.0: A Lightweight Multitask System for Comprehensive Facial Behavior Analysis |
| **本地** | `literature/06_OpenFace3_Multitask_Facial_Behavior.pdf` |
| **在线** | [arXiv:2506.02891](https://arxiv.org/abs/2506.02891) |
| **代码** | `repos/OpenFace-3.0/` |

#### [07] Py-Feat

| 项目 | 内容 |
|------|------|
| **标题** | Py-Feat: Python Facial Expression Analysis Toolbox |
| **期刊** | Affective Science, 2023 |
| **本地** | `literature/07_Py-Feat_Toolbox_Cheong2023.pdf` |
| **在线** | [DOI:10.1007/s42761-023-00191-4](https://doi.org/10.1007/s42761-023-00191-4) |
| **代码** | `repos/py-feat/` · [文档](https://cosanlab.github.io/py-feat/) |

#### [08] One Euro Filter

| 项目 | 内容 |
|------|------|
| **标题** | 1€ Filter: A Simple Speed-based Low-pass Filter for Noisy Input in Interactive Systems |
| **会议** | CHI 2012 |
| **本地** | `literature/08_One_Euro_Filter_CHI2012.pdf` |
| **在线** | [作者主页](https://gery.casiez.net/1euro/) · [PyPI: OneEuroFilter](https://pypi.org/project/OneEuroFilter/) |

#### [15] PyBodyTrack

| 项目 | 内容 |
|------|------|
| **标题** | PyBodyTrack: A python library for multi-algorithm motion quantification and tracking in videos |
| **期刊** | SoftwareX, 2025 |
| **本地** | `literature/15_PyBodyTrack_SoftwareX2025.pdf` |
| **在线** | [DOI:10.1016/j.softx.2025.102272](https://doi.org/10.1016/j.softx.2025.102272) |
| **代码** | `repos/PyBodyTrack/` |

---

### 2.4 数据安全与未成年人伦理（需手动补下载 1 篇）

| 编号 | 标题 | 本地 | 在线 |
|------|------|------|------|
| 10 | Council of Europe — Guidelines on facial recognition | ⚠️ 需手动下载 | [PDF 链接](https://rm.coe.int/guidelines-facial-recognition-web-a5-2750-3427-6868-1/1680a31751) |
| 11 | EDPB — Guidelines on video devices | `ethics/11_*.pdf` | [EDPB](https://www.edpb.europa.eu/our-work-tools/our-documents/guidelines/guidelines-32019-processing-personal-data-through-video_en) |
| 12 | UK — Protection of biometric data of children in schools | `ethics/12_*.pdf` | [GOV.UK PDF](https://assets.publishing.service.gov.uk/media/6a313437141f0690ad5fa3fb/Protection_of_biometric_data_of_children_in_schools_and_colleges.pdf) |
| 13 | EDPB — Facial recognition in law enforcement | `ethics/13_*.pdf` | [EDPB PDF](https://www.edpb.europa.eu/system/files/2023-05/edpb_guidelines_202304_frtlawenforcement_v2_en.pdf) |
| 14 | 德国儿童救济会 — 儿童生物特征数据法律意见 | ⚠️ 需手动下载 | [PDF 链接](https://www.dkhw.de/filestorage/1_Informieren/1.1_Unsere_Themen/Kinder_und_Medien/Kinderrechte_und_KI/Deutsches_Kinderhilfswerk__legal_expert_opinion.pdf) |

---

## 三、开源工具与本地仓库

### 已克隆（`repos/`）

| 工具 | 路径 | 用途 | 快速测试 |
|------|------|------|----------|
| **Py-Feat** | `repos/py-feat/` | AU / 情绪 / 关键点 / 视线 | `pip install py-feat` |
| **OpenFace 3.0** | `repos/OpenFace-3.0/` | 多任务面部分析 Python API | 见仓库 `demo.py` |
| **PyBodyTrack** | `repos/PyBodyTrack/` | MediaPipe/YOLO 运动量化 | `pip install PyBodyTrack` |
| **FACES 实验代码** | `repos/FACES-dataset/` | 大规模青少年面部基准实验 | 见 `experiments/` |

### 无需克隆（pip / 官方文档）

| 工具 | 安装 | 文档 |
|------|------|------|
| **MediaPipe** | `pip install mediapipe` | [Pose 文档](https://ai.google.dev/edge/mediapipe/solutions/vision/pose_landmarker) |
| **One Euro Filter** | `pip install OneEuroFilter` | [gery.casiez.net/1euro](https://gery.casiez.net/1euro/) |
| **OpenCV** | `pip install opencv-python` | — |

### 建议测试顺序

```bash
# 1. 面部特征（Py-Feat）
pip install py-feat
python -c "from feat import Detector; print('Py-Feat OK')"

# 2. 姿态 + 运动量化（PyBodyTrack + MediaPipe）
pip install PyBodyTrack mediapipe

# 3. One Euro Filter 平滑
pip install OneEuroFilter

# 4. OpenFace 3.0（需按 repos/OpenFace-3.0/README 配置环境）
cd Document/paper/repos/OpenFace-3.0
# 参考仓库安装说明
```

---

## 四、与 SomaMind 项目的映射

| 调研结论 | 本项目模块 |
|----------|-----------|
| FACES + DASS-21 标签体系 | `HealthProfile.summary_scores` 字段设计 |
| ST-MERN 时空 + 姿态融合 | `ai_engine` Late Fusion 架构 |
| MediaPipe 33 点 + 1€ Filter | `MediaPipeBlazePoseEstimator` + 平滑 TODO |
| Py-Feat / OpenFace AU 特征 | 面部分支（待实现） |
| PyBodyTrack 运动学指标 | `FeatureExtractor` 可对接或参考 |
| Late Fusion 决策层融合 | `PsychologicalMapper` + 多模态融合 |
| EDPB / 英国指南 | `security.py` 加密脱敏策略 |

---

## 五、引用

BibTeX 见 [`references.bib`](references.bib)。

---

## 免责声明

文献仅供学术研究参考；涉及未成年人心理与生物特征数据的采集、训练与部署，须遵守当地法律法规并完成伦理审批。
