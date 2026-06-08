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
│   ├── main.py         # 服务入口
│   ├── config.py       # 统一配置
│   ├── app/api/        # REST 路由 + Pydantic 模型
│   ├── app/core/       # 扫描 / 向量化 / 检索 / LLM 模块
│   ├── app/db/         # ChromaDB 封装
│   └── tests/          # API 测试
├── frontend/           # Vue 3 前端 (Vite)
│   └── src/            # 组件 / 视图 / 状态管理
├── data/
│   ├── markdown/       # ⭐ 放你的 Markdown 笔记
│   └── chroma_db/      # ChromaDB 自动持久化
├── .env.example        # 环境变量模板
└── requirements.txt    # Python 依赖
```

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
| `GET` | `/api/notes` | 笔记列表 |
| `POST` | `/api/index` | 触发索引 |
| `GET` | `/api/search?q=...` | 语义搜索 |
| `POST` | `/api/chat` | RAG 流式问答 |

---

## 🧪 运行测试

```bash
pytest backend/tests/ -v
```

## 📄 开源协议

MIT
