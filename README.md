# DocLoom

把 PDF 资料织成可检索的知识库，用「有依据的问答」代替「看起来像对的回答」。

后端 FastAPI + SQLModel + FAISS + Celery，前端 Vue 3 + Vite。

## 它解决什么问题

把资料丢给大模型直接问，最容易出的两个问题是：**答案没法核对**，以及**查不到的时候它照样编**。DocLoom 从这两端收紧：

- 回答只用检索到的原文片段组织，并附上「哪份文档、第几页、哪一段」的引用，点开能回到原文核对；
- 检索结果的相似度不够时，直接告诉用户库里没有依据，而不是让模型自由发挥；
- 索引增量构建，新增一份 PDF 不必把整个库重跑一遍。

## 核心能力

| 能力 | 说明 |
| --- | --- |
| 知识库 / 文件夹 / 文档管理 | 个人知识库，库内可建文件夹分类，文档级去重与级联删除 |
| manifest 增量索引 | 按文档清单与内容哈希 diff 出新增 / 修改 / 删除，只重切变更文档，索引按版本重建后切换生效 |
| 范围检索 | 提问范围可选全库 / 指定文件夹 / 单份文件，检索只在该范围内召回 |
| 检索拒答 | 向量距离未过阈值的提问直接拒答，拒答结果同样落库，历史回放可见 |
| Rerank 重排 | 召回后可接重排模型精排，超时或不可用时自动降级为向量序 |
| 引用溯源 | 回答附 chunk 级引用（文档、页码、片段），历史消息可重新还原引用 |
| 流式对话 | SSE 推送思考过程与增量答案，支持普通 RAG 与 Agent 两种模式 |
| 并发与限流 | 分钟配额 + 并发名额（Redis 租约，异常中断自动回收） |
| 回归评估 | Golden 20 问句评估集，改检索参数前后可比对 |

## 技术栈

- **Web / ORM**：FastAPI、Pydantic、SQLModel、Uvicorn
- **检索**：FAISS 本地向量索引、LangChain 文本切分、可选 Rerank（SiliconFlow / Qwen3-Reranker）
- **存储**：PostgreSQL（或 SQLite 起步）、Redis（缓存 / 限流 / Celery broker）、MinIO（对象存储）
- **异步**：Celery worker 承担 PDF 解析与索引构建
- **前端**：Vue 3 + Vite + TypeScript

## 架构

后端分四层，单向依赖：`api/routers` → `usecases` → `domain` / `infra`。

- 路由层只做参数校验与响应组装，不写 SQL、不碰向量库；
- 业务编排集中在 `usecases`，HTTP 与后台任务复用同一套逻辑；
- `domain` 放模型与纯逻辑（scope 编码、清单 diff、历史裁剪），不依赖外部 SDK；
- `infra` 包住外部世界：仓储、向量库、模型客户端、对象存储、任务队列。

细节见 [`docs/architecture/layering.md`](docs/architecture/layering.md) 与 [`docs/architecture/usecases-style.md`](docs/architecture/usecases-style.md)。

## 界面预览

**首页** — Welcome、会话侧栏、选知识库输入框。

<p align="center">
  <img src="docs/screenshots/home.png" width="100%" alt="首页" />
</p>

**知识库浏览** — 个人知识库、文件夹树、PDF 上传。

<p align="center">
  <img src="docs/screenshots/kb-browse.png" width="100%" alt="知识库浏览" />
</p>

**RAG 对话与引用** — 库内有答案的问题，回答流式返回并附来源引用。

<p align="center">
  <img src="docs/screenshots/rag-chat.png" width="100%" alt="RAG 对话与引用" />
</p>

**检索拒答** — 库外问题或距离未过阈值时拒答，避免幻觉。

<p align="center">
  <img src="docs/screenshots/retrieval-refusal.png" width="100%" alt="检索拒答" />
</p>

## 快速开始

### 1. 起基础设施

```bash
docker compose up -d
```

会拉起 PostgreSQL（5432）、Redis（6379）、MinIO（9000，控制台 9001）。

### 2. 起后端

```bash
python -m venv .venv
.venv\Scripts\activate          # Linux / macOS: source .venv/bin/activate
pip install -r backend/requirements.txt

cd backend
cp .env.example .env            # 填入 LLM / Embedding 的 Key
uvicorn docloom.main:app --reload --port 8000
```

不配 `DATABASE_URL` 时默认使用 SQLite（`backend/data/`），本地试跑不需要 Postgres。

### 3. 起前端

```bash
cd frontend
npm install
npm run dev
```

访问 http://localhost:3000 ，`/api` 由 Vite 代理到 8000。

### 4. 起索引 worker

上传 PDF 后需要建向量索引，另开一个终端：

```bash
cd backend
celery -A docloom.infra.tasks.celery_app:celery_app worker --loglevel=info
# Windows 需追加 --pool=solo
```

## 目录结构

```
DocLoom/
  backend/          # FastAPI 应用、用例层、索引 worker、Celery 任务
    docloom/
      api/          # 路由、schema、鉴权依赖、统一响应
      usecases/     # 业务编排（对话、文档、知识库、工具）
      domain/       # 数据模型与领域纯逻辑
      infra/        # 仓储、向量库、模型客户端、限流、存储、任务
    tests/          # pytest 用例
  frontend/         # Vue 3 单页应用
  eval/             # Golden 20 检索评估
  docs/             # 架构约定
  docker-compose.yml
```

## 测试与评估

```bash
cd backend
pytest tests/ -q                       # 单元 + 接口测试（默认 SQLite）
python ../eval/run_rag_eval.py         # Golden 20 检索评估
```

## 可配置项

关键环境变量（完整见 `backend/.env.example`）：

| 变量 | 作用 |
| --- | --- |
| `RETRIEVAL_MAX_DISTANCE` | 全局检索距离阈值，超过即拒答；与 Embedding 模型绑定，换模型需重新标定 |
| `RERANK_ENABLED` / `RERANK_MODEL` | 是否开启重排及重排模型，失败自动降级 |
| `RETRIEVAL_CACHE_TTL_SECONDS` | 检索结果缓存时长，缓存键绑定索引版本，索引更新即失效 |
| `RETRIEVAL_MAX_FETCH_K` | 带范围过滤时的候选上限，防止大库整库打分拖慢响应 |
| `CHAT_RATE_LIMIT_PER_MINUTE` / `CHAT_CONCURRENT_LIMIT` | 对话分钟配额与并发上限 |

阈值可以按库覆盖：`PATCH /api/v1/knowledge-bases/{id}` 传 `retrieval_max_distance`，传 `0` 表示取消覆盖、回落到全局值。适合「一个库是规范文档（严格）、另一个库是零散笔记（宽松）」这类场景。

## 主要接口

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| POST | `/api/v1/knowledge-bases` | 新建知识库 |
| PATCH | `/api/v1/knowledge-bases/{id}` | 改名 / 改描述 / 覆盖检索阈值 |
| GET | `/api/v1/knowledge-bases/{id}/stats` | 文档数、片段数、当前索引版本与就绪状态 |
| POST | `/api/v1/documents` | 上传 PDF 并触发索引 |
| POST | `/api/v1/chat/stream` | 流式问答（SSE） |

## License

MIT
