# EmoReact EULA 与访问申请记录

## 核验日期

2026-08-06

## 官方来源

- 数据集仓库：<https://github.com/bnojavan/EmoReact>
- 数据访问 EULA 表单：<https://docs.google.com/forms/d/1Pk7I9mIUBItVKrhZDM0grbucS0wnJ33zXbyisyNdso8/viewform>
- 论文与数据说明页：<https://pmc.ncbi.nlm.nih.gov/articles/PMC12647764/>

## 访问方式结论

EmoReact 当前不能作为无门槛公开直链数据直接下载。官方访问路径是通过 Google Forms 填写 End User License Agreement，并在申请获批后获得数据访问方式。

因此本项目状态应记录为：

- access_status: `eula_form_required`
- license_status: `verified_eula_research_only`
- download_status: `blocked_until_user_submission`
- raw_data_policy: `local_only_no_git`

## EULA 使用边界

在申请获批前，EmoReact 只能保留为待申请数据集，不能进入实际训练或特征提取。

获批后，本项目只将 EmoReact 用于：

- 儿童视频中的面部检测、姿态检测和质量过滤验证
- 短视频时序窗口构建
- 情绪标签命名空间内的多模态分类基线
- face + pose late fusion、TCN/BiLSTM/attention 等时序模型对照

不得用于：

- 直接训练 SomaMind 心理筛查标签
- 将 `anxiety`、`frustration` 等公开情绪标签写入 `scale_scores.csv`
- 重新分发原始视频或公开上传原始数据
- 在未确认额外授权前用于商业交付或商业模型训练

## 申请表需要的信息

以下信息需要由项目负责人或数据使用责任人本人提供，并使用可追踪的机构邮箱提交：

- Full name
- Affiliated email address
- Organization / institution
- Organization address
- Intended research use
- Agreement date
- EULA acknowledgement / signature

## 当前申请状态

申请材料已在项目内准备完成，但尚未提交官方表单。

原因：EULA 申请涉及个人姓名、机构邮箱、机构地址以及对数据使用条款的确认，不能由 Codex 代签或编造身份信息。

## 提交步骤

1. 使用项目负责人或数据责任人的机构邮箱打开官方表单。
2. 填写姓名、机构、机构地址和研究用途。
3. 研究用途建议使用 `data/mvp/public/staging/emoreact/access_request.md` 中的申请文本。
4. 勾选或确认 EULA 条款。
5. 提交后，将提交日期、提交邮箱和任何返回邮件记录到本文件。

## 获批后的验收门

收到访问方式后，才允许进入下一步数据处理。进入处理前必须完成：

- 官方回复或下载方式已归档
- EULA 版本或表单链接已记录
- 原始数据存放在 `data/mvp/public/raw/emoreact/`
- 原始数据不进入 Git
- 原始 split 保留
- 原始标签命名空间保留为 `emoreact`
- 所有派生特征写入 `data/mvp/public/derived/`
- `feature_manifests.csv` 记录提取器版本和质量报告
