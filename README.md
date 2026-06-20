# 体心共育（SomaMind）

> 基于对抗性运动无感动捕的青少年心理健康服务系统

通过剑术、武术等对抗场景中的自然身体反应，利用 AI 提取行为指纹并映射为心理特质，解决传统心理测评中的病耻感、防御心理、成本高与难以规模化普筛等问题。

---

## 已实现功能概览

| 模块 | 状态 | 说明 |
|------|------|------|
| 实现路径文档 | ✅ | `Document/实现路径.md` — 云-边-端架构与分阶段路线 |
| 云端 API 后端 | ✅ | FastAPI + SQLAlchemy 异步 ORM，DDD 分层 |
| AI 推理引擎 | ✅ 骨架 | MediaPipe 动捕、特征工程、心理映射（可独立部署） |
| 机构端 Web | ✅ | Vue 3 管理后台，含心理档案数据大屏 |
| 异步任务流水线 | ✅ | Celery + Redis，视频上传 → Worker → WebSocket 推送 |
| 学生端小程序 | ⏳ | 尚未开发 |
| 真实 AI 模型训练 | ⏳ | 当前为规则 / 模拟推理，待案例库标注后替换 |
| JWT / RBAC 鉴权 | ⏳ | 角色枚举与权限模型已预留，鉴权中间件待接入 |

### 后端（`backend/`）

- **领域模型**：User、Institution、AssessmentTask、HTPAssessment、ScaleAssessment、HealthProfile
- **评测任务状态机**：`pending → processing → completed / failed`
- **REST API**：评测任务 CRUD、心理档案、视频上传
- **异步处理**：Celery Worker 模拟骨骼点提取与报告生成
- **实时推送**：WebSocket + Redis Pub/Sub 跨进程进度通知
- **数据安全占位**：敏感字段加密、视频路径脱敏、推理后删除临时视频
- **开发便利**：SQLite 本地库、DEBUG 模式自动建表与演示种子数据

### AI 引擎（`ai_engine/`）

- **BasePoseEstimator** 抽象基类 + **MediaPipe BlazePose** 实现（25 FPS 骨骼点流）
- **FeatureExtractor**：速度/加速度、犹豫指数、空当暴露面积
- **PsychologicalMapper**：行为指纹 → 焦虑 / 冲动控制 / 抗挫折能力（规则 + XGBoost 接口）
- **BehaviorFingerprintPipeline**：端到端编排入口

### 机构端前端（`frontend/`）

- **侧边栏导航**：数据看板、心理档案、预警中心、课程管理
- **心理档案数据大屏**：
  - ECharts 五维雷达图（焦虑、冲动控制、抗挫折、自信心、社交倾向）
  - ECharts 近半年心理健康指数折线图
- **响应式布局**：Tailwind CSS，支持折叠侧边栏

---

## 系统架构

```
┌─────────────────────────────────────────────────────────────┐
│  机构端 Web (Vue 3)          │  学生端 (规划中)              │
└──────────────┬──────────────────────────────────────────────┘
               │ HTTP / WebSocket
┌──────────────▼──────────────────────────────────────────────┐
│  云端 API (FastAPI)                                          │
│  用户权限 │ 评测编排 │ 档案报告 │ 视频上传 │ WS 推送         │
└──────────────┬───────────────────────┬──────────────────────┘
               │ Celery 队列            │
┌──────────────▼──────────┐   ┌────────▼────────────────────┐
│  Redis (Broker/PubSub)  │   │  AI 推理引擎 (ai_engine)     │
└──────────────┬──────────┘   │  动捕 → 特征 → 心理映射      │
               │               └─────────────────────────────┘
┌──────────────▼──────────┐
│  Celery Worker          │
│  模拟/真实推理 │ 更新 DB │
└──────────────┬──────────┘
               │
┌──────────────▼──────────┐
│  SQLite / PostgreSQL    │
│  临时视频目录 (模拟 OSS) │
└─────────────────────────┘
```

---

## 项目结构

```
KinesioPsy/
├── Document/
│   └── 实现路径.md              # 产品与工程技术路线
├── backend/                       # 云端 API + Celery Worker
│   ├── app/
│   │   ├── api/v1/                # HTTP / WebSocket 路由
│   │   ├── core/                  # 配置、DB、Celery、Redis
│   │   ├── models/                # SQLAlchemy ORM
│   │   ├── schemas/               # Pydantic 校验
│   │   ├── services/              # 领域服务
│   │   └── worker/                # Celery 消费者
│   ├── run_worker.py
│   └── requirements.txt
├── ai_engine/                     # 独立 AI 推理模块
│   ├── somamind_ai/
│   │   ├── pose/                  # 姿态估计
│   │   ├── features/              # 行为指纹特征
│   │   ├── mapping/               # 心理特质映射
│   │   └── pipeline.py
│   └── requirements.txt
├── frontend/                      # 机构端 Web 管理后台
│   ├── src/
│   │   ├── components/            # 图表、侧边栏、档案大屏
│   │   ├── views/
│   │   └── router/
│   └── package.json
└── README.md
```

---

## 技术栈

| 层级 | 技术 |
|------|------|
| 后端 API | Python 3.11+、FastAPI、SQLAlchemy 2.0（异步）、Pydantic v2 |
| 任务队列 | Celery、Redis |
| 数据库 | SQLite（开发）/ PostgreSQL（生产） |
| AI | MediaPipe BlazePose、NumPy、XGBoost、OpenCV |
| 前端 | Vue 3、TypeScript、Vite、Tailwind CSS、vue-echarts |

---

## 快速开始

### 环境要求

- Python 3.11+
- Node.js 18+
- Redis 6+（异步任务与 WebSocket 推送）

### 1. 启动 Redis

```bash
redis-server
```

### 2. 启动后端 API

```bash
cd backend
pip install -r requirements.txt
cp .env.example .env          # 可按需修改配置
uvicorn app.main:app --reload --port 8000
```

- API 文档：http://localhost:8000/docs
- 健康检查：http://localhost:8000/health

> `DEBUG=true` 时自动创建 SQLite 数据库（`./data/somamind.db`）并插入演示用户（`user_id=1`）。

### 3. 启动 Celery Worker

```bash
cd backend
python run_worker.py
```

### 4. 启动机构端前端

```bash
cd frontend
npm install
npm run dev
```

- 管理后台：http://localhost:5173/
- 心理档案大屏：http://localhost:5173/health-profile

前端已配置 Vite 代理：`/api` → `http://localhost:8000`。

---

## 主要 API 接口

| 方法 | 路径 | 说明 |
|------|------|------|
| `POST` | `/api/v1/assessments/upload_video` | 上传评测视频，创建 pending 任务并入队 |
| `GET` | `/api/v1/assessment-tasks/{id}` | 查询评测任务状态 |
| `PATCH` | `/api/v1/assessment-tasks/{id}/status` | 更新任务状态（内部/Worker） |
| `GET` | `/api/v1/health-profiles/{id}` | 查询心理健康档案 |
| `WS` | `/api/v1/ws/assessments/{task_id}` | 订阅评测进度推送 |

### 上传视频示例

```bash
curl -X POST http://localhost:8000/api/v1/assessments/upload_video \
  -F "file=@test.mp4" \
  -F "user_id=1"
```

响应中包含 `websocket_url`，客户端可连接该地址接收 `task_progress` / `task_completed` 事件。

### WebSocket 消息格式

```json
{
  "type": "task_progress",
  "task_id": 1,
  "status": "processing",
  "progress_percent": 55,
  "payload": { "stage": "pose_extraction_done" }
}
```

---

## 业务流程（视频评测）

1. 端侧 / 机构端调用 `upload_video` 上传对抗训练视频
2. 服务端将视频写入临时目录（模拟 OSS），创建 `AssessmentTask`（`pending`）
3. 任务 ID 与视频路径推入 Celery 队列
4. Worker 消费任务：骨骼点提取 → 报告生成 → 写入 `HealthProfile`
5. 各阶段通过 Redis Pub/Sub 推送至 WebSocket 客户端
6. 推理完成后删除临时视频，数据库仅保留脱敏特征与得分

---

## 数据安全与合规

- 视频 OSS 路径加密存储，API 响应不返回明文路径
- 推理完成后按策略销毁原始视频，持久化骨骼衍生特征与心理得分
- 心理测评结果附带置信度与「需人工复核」标记，定位为筛查辅助工具
- 生产环境须替换 `SECRET_KEY`、`ENCRYPTION_KEY`，并启用 HTTPS 与 RBAC 鉴权

---

## 后续规划

- [ ] Worker 对接 `ai_engine` 真实 BlazePose 推理
- [ ] JWT 登录与 RBAC 权限中间件
- [ ] Alembic 数据库迁移（替代 DEBUG 自动建表）
- [ ] 前端对接后端 API，替换 mock 数据
- [ ] 预警中心规则引擎与通知渠道
- [ ] 学生端微信小程序（视频采集与量表填写）
- [ ] 私有化 / Docker Compose 一键部署

详细分阶段计划见 [`Document/实现路径.md`](Document/实现路径.md)。

---

## 许可证

本项目为「体心共育」研究/演示工程，未经授权请勿用于生产环境处理真实未成年人心理数据。
