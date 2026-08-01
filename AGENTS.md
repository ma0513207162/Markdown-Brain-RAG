 # Markdown-Brain-RAG — Agent 指南
 
 ## 项目定位
 
 本地 AI 第二大脑。用户把 Markdown 笔记放入 `data/markdown/`，系统自动扫描、分块、向量化后存入 ChromaDB。用户通过聊天界面提问，系统做语义检索找到相关笔记片段，拼入 Prompt 后调用 LLM 流式回答。所有 Embedding 本地运行，数据不出本地。
 
 - 后端：FastAPI (Python 3.11+)
 - 前端：Vue 3 + TypeScript + Pinia + UnoCSS (Vite)
 - 向量库：ChromaDB (持久化，余弦距离)
 - Embedding：sentence-transformers `BAAI/bge-small-zh-v1.5` (384 维)
 - LLM：DeepSeek Chat（兼容 OpenAI 格式）
 - 配置/会话：SQLite (`data/app.db`)
 
 ---
 
 ## 开发命令
 
 ```bash
 # 后端启动（开发模式，热重载）
 uvicorn backend.main:app --reload --port 8000
 
 # 前端启动
 cd frontend && npm run dev
 
 # 前端构建
 cd frontend && npm run build
 
 # Docker 全量启动
 docker compose up -d
 
 # 启动后端后打开 API 文档
 # http://127.0.0.1:8000/docs
 # http://127.0.0.1:8000/redoc
 ```
 
 ### 环境准备
 
 ```bash
 # Python 环境
 python -m venv .venv
 .venv\Scripts\activate
 pip install -r backend\requirements.txt
 
 # 前端
 cd frontend && npm install
 
 # 配置（首次必须）
 copy .env.example .env
 # 编辑 .env 填入 DEEPSEEK_API_KEY
 ```
 
 > **注意**: 包管理器必须用 `npm`。虽然项目历史遗留了 `pnpm-lock.yaml`，但 Dockerfile 和实际运行都用 npm，不要混用。
 
 ---
 
 ## 模块结构
 
 ```
 backend/
 ├── main.py                  # FastAPI 入口 + lifespan 初始化
 ├── config.py                # 全局配置（.env → 环境变量 → 默认值）
 ├── app/api/
 │   ├── routes.py            # 核心路由：笔记CRUD、搜索、索引、流式对话
 │   ├── schemas.py           # Pydantic 请求/响应模型
 │   ├── sessions.py          # 会话管理路由
 │   └── settings.py          # 设置管理路由 + API Key 连接测试
 ├── app/core/
 │   ├── scanner.py           # Markdown 扫描 + frontmatter 解析 + tiktoken 分块
 │   ├── vectorizer.py        # sentence-transformers 本地向量化（单例模型）
 │   ├── retriever.py         # 语义检索（向量化 → ChromaDB 搜索 → 组装上下文）
 │   └── llm.py               # DeepSeek Chat 流式对话封装
 ├── app/db/
 │   ├── chroma_client.py     # ChromaDB 持久化客户端封装
 │   └── database.py          # SQLite 设置/会话 CRUD
 
 frontend/src/
 ├── api/index.ts             # axios 接口封装（全部 API 调用集中在此）
 ├── stores/chat.ts           # Pinia store：多会话、流式对话、持久化
 ├── views/                   # 页面视图（无 Vue Router，用 v-if 切换）
 │   ├── Landing.vue          # 首页落地页 + 交互式预览
 │   ├── Home.vue             # 主工作区：侧栏 + ChatPanel
 │   ├── NotesPage.vue        # 笔记管理（侧栏模式）
 │   ├── NotesManagerPage.vue # 笔记库（独立网格页面，批量操作）
 │   └── SettingsPage.vue     # 设置页（API、检索、LLM 参数）
 ├── components/              # 可复用组件
 └── App.vue                  # 根视图切换（v-if 手动路由）
 ```
 
 > **关键原则**: 代码改动必须与已有模块的职责边界对齐。`routes.py` 负责 HTTP 编排，`core/` 负责业务逻辑，`db/` 负责数据持久化，`api/` 负责前端接口。不要在路由里直接操作数据库，反之亦然。
 
 ---
 
 ## 代码约定
 
 ### 通用
 
 - **注释使用中文**。所有模块的 docstring 和代码注释用中文，接口注释用中英文混合。
 - **日志使用英文**。`logger.info()` / `logger.warning()` 的消息用英文，包含 emoji 前缀如 🗄️、⚙️、🔑 等。
 - API 响应中的 `message` 字段用中文（含 emoji）：如 `"✅ '{source_name}' 索引成功"`。
 - 文件编码统一 UTF-8。
 
 ### Python 后端
 
 - **导入顺序**: 标准库 → 第三方库 → 本地模块，每组之间空一行。
 - **类型注解**: 所有函数参数和返回值必须标注类型（Python 3.10+ union 语法，如 `str | None` 而非 `Optional[str]`）。
 - **路由函数**: 使用 `response_model`、`responses` 参数声明 Pydantic 模型和错误响应。
 - **配置获取**: 优先从 SQLite settings 表读取运行时配置（`get_setting()` / `_get_chunk_settings_from_db()`），回退到 `config.py` 中的 `settings` 对象。
 - **路径穿越防护**: 所有接收 `path` 参数的端点必须检查 `".."` 和绝对路径前缀。
 - **错误处理**: 业务异常抛 `HTTPException`（含 `status_code` 和 `detail`），基础设施异常包装后抛 500。
 - **日志**: 每个关键操作（索引、搜索、删除）记录 `logger.info()`，异常记录 `logger.error()`。
 
 ### TypeScript / Vue 前端
 
 - **API 调用**: 全部集中在 `api/index.ts`，每个接口导出独立的 async 函数，返回类型明确。
 - **Store**: 使用 Pinia `defineStore` + setup 语法（composition API）。
 - **camelCase**: 前端内部用 camelCase（如 `createdAt`），API 传输用 snake_case（如 `created_at`），通过 `apiToSession()` / `metaToSessionMeta()` 等转换函数映射。
 - **组件通信**: 父→子用 props + 类型标注的 emits（`defineEmits<{ event: [arg: type] }>()`），子→父用 emits。
 - **CSS**: 使用 UnoCSS utility classes，样式覆盖用 `<style scoped>`。
 - **Markdown 渲染**: 使用 `vue-markdown-render` 组件，配合 `markdown-body` CSS class。
 - **错误处理**: 尽量不做空 `catch {}`，至少 `console.warn` 或弹出 toast 提示。
 
 ### SSE 流式协议
 
 与 LLM 的流式对话使用 Server-Sent Events：
 
 ```
 # 事件流顺序
 event: metadata
 data: {"sources": [...]}     # 检索到的笔记来源
 
 data: <token_1>              # 逐 token 生成（无 event 前缀视为默认事件）
 data: <token_2>
 ...
 data: [DONE]                 # 结束标志
 
 event: error                 # 出错时
 data: {"message": "..."}
 ```
 
 > **注意**: LLM 输出中的 `\n` 不需要转义。之前版本的 `\\n` hack 已经废弃，不要在新代码中引入。
 
 ---
 
 ## 关键架构模式
 
 ### 1. 配置优先级链
 
 ```
 前端设置页（UI 保存） → SQLite settings 表（持久化）
                     → `_sync_runtime_settings()` → 运行时 settings 对象（立即生效）
                     → `_get_chunk_settings_from_db()` → 各路由读取
 ```
 
 .env 文件是初始值来源，一旦用户通过前端保存了设置，DB 中的值就覆盖 .env。如需重置，直接在设置页修改或清空 DB。
 
 **不要直接在 config.py 里硬编码业务参数**。所有用户可调节的参数（chunk_size, temperature, top_k 等）都应该通过 DB 设置读取。
 
 ### 2. Embedding 模型单例
 
 `vectorizer.py` 中的 `_get_model()` 使用模块级全局变量实现单例，懒加载。模型在首次调用时加载（约 10-30 秒），之后复用。Lifespan 中应该预热但当前未实现。
 
 ### 3. ChromaDB + 索引增量更新
 
 - 全量索引：清空 collection → 扫描全部文件 → 分块 → 向量化 → 写入
 - 单篇索引：先删该文件的旧向量 → 分块 → 向量化 → 写入（覆盖）
 - `delete_by_source()` 用 `where={"source": filename}` 过滤删除
 
 ### 4. 会话管理
 
 后端 SQLite 是真实来源，前端是内存缓存。每次流式对话完成后调用 `_persistCurrentSession()` 持久化到后端。切换会话时按需从后端加载消息。
 
 ### 5. 健康检查
 
 后端无需 DB migration 脚本，`init_db()` 在 `lifespan` 中幂等执行。`sessions` 表的 `pinned` 列通过 ALTER TABLE ADD COLUMN + try/except 做向后兼容。
 
 ---
 
 ## 已知陷阱
 
 以下是在代码中已识别但尚未修复的问题，修改相关模块时务必注意：
 
 1. **SQLite 线程安全**: `database.py` 的 `threading.local()` 在 FastAPI 异步调度下可能跨线程复用连接。新代码优先从 `_get_connection()` 获取连接，不要在函数外缓存 connection 对象。长期应迁移到 `aiosqlite`。
 
 2. **`get_indexed_sources()` 全量加载**: 每次调用都通过 `collection.get(include=["metadatas"])` 加载所有文档元数据。不要在高频路径（如 `GET /api/notes`）中频繁调用它。考虑在索引时维护一份轻量缓存。
 
 3. **`SCORE_THRESHOLD` 未生效**: 设置页配置了但 `retriever.retrieve_context()` 未使用。修改 `retriever.py` 时记得加上阈值过滤逻辑。
 
 4. **路径穿越防护不一致**: `get_note_detail()` 和 `get_note_content()` 做了 `".."` 检查，但新增的端点可能遗漏。建议提取为统一工具函数。
 
 5. **前端无 Vue Router**: 视图切换靠 `v-if` 加 `localStorage`。不要在 App.vue 中添加更复杂的视图逻辑，应该引入 Vue Router 重构。
 
 6. **包管理器不一致**: 项目历史遗留了 `pnpm-lock.yaml`，但 `Dockerfile.frontend` 用 `npm ci`。新依赖统一用 `npm install <pkg>`。
 
 7. **`requirements.txt` 中有重复 `httpx`**: 不要进一步增加重复。已在改进清单中。
 
 ---
 
 ## 代码审查标准
 
 审查代码时重点检查：
 
 - **Pydantic 模型**: 所有 API 输入输出必须有对应的 Pydantic schema，返回用 `response_model` 声明。
 - **路径安全**: 文件路径参数必须做 `".."` 和绝对路径校验。
 - **日志覆盖**: 关键操作（增删改索引）必须有 `logger.info()`，异常有 `logger.error()`。
 - **错误响应**: 所有 HTTP 错误用 `HTTPException` 抛出，并在路由装饰器的 `responses` 中声明。
 - **SSE 协议**: 保持 `event: metadata` → `data: <tokens>` → `data: [DONE]` 的事件流格式一致。
 - **前端类型**: API 返回类型定义必须与后端 Pydantic schema 同步，通过 `api/index.ts` 中的接口定义。
 - **无空 catch**: 前端 `catch {}` 至少要有日志或用户提示。
 - **配置读取**: 优先从 DB settings 表读取运行时参数，而不是直接引用 `config.py` 中的默认值。
 
 ---
 
 ## 相关文档
 
 - `README.md` — 项目介绍与快速开始
 - `Markdown-Brain-RAG 改进代做清单.md` — 已识别的 51 项改进项，按 P0/P1/P2 分级
 - `.env.example` — 环境变量模板
 - `docker-compose.yml` — Docker 编排
