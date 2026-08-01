# Markdown-Brain-RAG 🧠

> 基于 **Vue 3 + FastAPI + ChromaDB + sentence-transformers + DeepSeek Chat** 的本地 AI 第二大脑。
> 对本地 Markdown 笔记进行智能语义搜索与 RAG 流式问答。

---

# 项目前端页面展示 
![输入图片说明](static/%E5%AE%98%E7%BD%91%E4%BB%8B%E7%BB%8D%E9%A1%B51.png)
![输入图片说明](static/%E5%AE%98%E7%BD%91%E4%BB%8B%E7%BB%8D%E9%A1%B52.png)
![输入图片说明](static/%E5%AE%98%E7%BD%91%E4%BB%8B%E7%BB%8D%E9%A1%B53.png)
---

## ✨ 特性

| 功能 | 说明 |
|---|---|
| 📄 智能扫描 | 递归扫描 `data/markdown/`，支持 `.md` / `.mdx`，解析 YAML frontmatter |
| 🧩 文本分块 | tiktoken 感知的定长分块，支持重叠窗口 |
| 🔢 向量化 | 本地 sentence-transformers (BAAI/bge-small-zh-v1.5) 生成文本向量，无需 API Key |
| 🗃️ 向量存储 | ChromaDB 持久化存储，支持增量更新 |
| 🔍 语义搜索 | 基于向量相似度的 Top-K 检索 |
| 💬 RAG 流式问答 | 检索上下文 + DeepSeek Chat 流式 SSE 输出 |
| 🎨 前端界面 | Vue 3 + Pinia + Tailwind CSS，清爽现代 UI |

---

## 📁 项目结构

```
├── backend/            # FastAPI 后端
│   ├── main.py         # 服务入口 + lifespan 初始化
│   ├── config.py       # 全局配置（.env → 默认值）
│   ├── app/api/        # REST 路由 + Pydantic 模型
│   │   ├── routes.py   # 笔记 CRUD、搜索、索引、流式对话
│   │   ├── schemas.py  # 请求/响应数据模型
│   │   ├── sessions.py # 会话管理（增删改查、固定）
│   │   └── settings.py # 设置管理 + API Key 测试
│   ├── app/core/       # 核心业务逻辑
│   │   ├── scanner.py  # Markdown 扫描 + frontmatter 解析 + tiktoken 分块
│   │   ├── vectorizer.py # sentence-transformers 本地向量化（单例模型）
│   │   ├── retriever.py  # 语义检索（向量化 → ChromaDB 搜索 → 组装上下文）
│   │   └── llm.py        # DeepSeek Chat 流式对话封装（SSE）
│   ├── app/db/         # 数据持久化
│   │   ├── chroma_client.py # ChromaDB 持久化客户端封装
│   │   └── database.py      # SQLite 设置/会话 CRUD
│   └── tests/          # API 测试
├── frontend/           # Vue 3 前端 (Vite)
│   └── src/
│       ├── api/index.ts       # axios 接口封装（全部 API 调用集中在此）
│       ├── stores/chat.ts     # Pinia store：多会话、流式对话、持久化
│       ├── views/             # 页面视图（无 Vue Router，用 v-if 切换）
│       │   ├── Landing.vue    # 首页落地页
│       │   ├── Home.vue       # 主工作区：侧栏 + ChatPanel
│       │   ├── NotesPage.vue  # 笔记管理（侧栏模式）
│       │   ├── NotesManagerPage.vue # 笔记库（独立网格页面，批量操作）
│       │   └── SettingsPage.vue # 设置页（API、检索、LLM 参数）
│       └── components/        # 可复用组件
├── data/
│   ├── markdown/       # ⭐ 放你的 Markdown 笔记
│   └── chroma_db/      # ChromaDB 自动持久化
├── .env.example        # 环境变量模板
└── requirements.txt    # Python 依赖
```

---

## 🚀 快速开始

### 1. 环境准备

```bash
# Python 3.11+
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# Node.js 18+
cd frontend && npm install
```

### 2. 配置

```bash
cp .env.example .env
# 编辑 .env，填入 DEEPSEEK_API_KEY（仅 Chat 功能需要，索引和搜索使用本地模型）
```

### 3. 放入笔记

将你的 Markdown 笔记放入 `data/markdown/` 目录。

### 4. 启动

```bash
# 终端 1 — 后端
uvicorn backend.main:app --reload --port 8000

# 终端 2 — 前端
cd frontend && npm run dev
```

打开 `http://localhost:5173` 即可使用。

---

## 📡 API 概览

| 方法 | 路径 | 说明 |
|---|---|---|
| `GET` | `/health` | 健康检查 |
| `GET` | `/api/notes` | 笔记列表（支持按文件名/标题搜索） |
| `POST` | `/api/notes/upload` | 上传 Markdown 文件（自动增量索引） |
| `GET` | `/api/notes/{path}` | 获取笔记原始内容 |
| `GET` | `/api/notes/detail/{path}` | 笔记详情（含 frontmatter、标签、统计） |
| `POST` | `/api/notes/{path}/index` | 单篇笔记增量索引 |
| `DELETE` | `/api/notes/{path}` | 删除笔记（同步清理向量） |
| `POST` | `/api/notes/batch/index` | 批量索引指定笔记 |
| `POST` | `/api/notes/batch/delete` | 批量删除笔记 |
| `POST` | `/api/notes/export` | 批量导出笔记为 ZIP |
| `GET` | `/api/notes/stats` | 笔记库统计（总数、已索引/未索引、标签云） |
| `POST` | `/api/index/refresh` | 一键全量重索引 |
| `GET` | `/api/search?q=...` | 语义搜索（Top-K 检索） |
| `POST` | `/api/chat/stream` | RAG 流式问答（SSE） |
| `GET` | `/api/sessions` | 会话列表 |
| `POST` | `/api/sessions` | 创建新会话 |
| `GET` | `/api/sessions/{id}` | 获取会话详情（含消息历史） |
| `PUT` | `/api/sessions/{id}` | 更新会话（消息/标题） |
| `DELETE` | `/api/sessions/{id}` | 删除会话 |
| `PUT` | `/api/sessions/{id}/pin` | 切换会话固定状态 |
| `GET` | `/api/settings` | 获取全部设置（API Key 自动脱敏） |
| `POST` | `/api/settings` | 批量保存设置 |
| `POST` | `/api/settings/test` | 测试 API Key 连通性 |

---

## 🧪 运行测试

```bash
pytest backend/tests/ -v
```

## 📄 开源协议

MIT
