# LearnFlow Agent 核心文件与清理边界

这份文档回答两个维护问题：

1. 哪些核心文件分别实现了哪些功能
2. 哪些目录或文件只是构建产物、缓存、临时物，可以安全清理

如果你的目标是理解项目后做瘦身，先看这 4 个入口：

- 前端页面入口：`frontend/app/page.tsx`
- 前端主工作台：`frontend/components/demo/mvp-demo-workbench.tsx`
- 后端运行入口：`backend/main.py`
- 后端应用装配入口：`backend/app/main.py`

如果你要改主链路功能，通常先看这些文件：

- QA：`backend/app/api/routes/qa.py`、`backend/app/workflows/qa_workflow.py`、`backend/app/services/retrieval_service.py`
- Learning Path：`backend/app/api/routes/learning_paths.py`、`backend/app/workflows/learning_path_workflow.py`、`backend/app/services/learning_path_service.py`
- Lesson：`backend/app/api/routes/lessons.py`、`backend/app/services/lesson_service.py`
- Quiz / Attempt / Mastery：`backend/app/api/routes/quizzes.py`、`backend/app/services/quiz_service.py`、`backend/app/repositories/quiz_repository.py`

如果你只想先清理明显的产物或缓存，可以优先处理这些目录：

- `frontend/.next/`
- `frontend/node_modules/`
- `backend/app/**/__pycache__/`
- 本地日志、临时导出、运行时生成的中间文件

## 1. 项目分层总览

### `frontend/`

前端单页 MVP Workbench。负责把 Step 1 到 Step 9 串成一条可演示链路，包括表单输入、按钮 gate、结果展示、学习路径节点选择、lesson markdown 渲染、quiz 提交结果展示。

重点子层：

- `frontend/app/`
  - Next.js App Router 入口、全局样式、前端 API 代理
- `frontend/components/demo/`
  - Workbench 主界面与分步 UI
- `frontend/lib/api/`
  - typed API client，统一调用后端
- `frontend/lib/store/`
  - Zustand 跨步骤状态

### `backend/`

FastAPI + SQLAlchemy async + LangGraph 的主实现。负责知识库 CRUD、文档上传与处理、embedding、检索、QA、learning path、lesson、quiz、attempt、mastery 更新。

重点子层：

- `backend/main.py`
  - 实际运行入口，处理 Windows 事件循环和代理环境
- `backend/app/api/routes/`
  - HTTP 接口层
- `backend/app/services/`
  - 业务服务、provider 封装、retrieval、parser、prompt builder
- `backend/app/workflows/`
  - LangGraph 工作流主链路
- `backend/app/models/`
  - ORM 模型
- `backend/app/schemas/`
  - API 输入输出契约
- `backend/app/repositories/`
  - 持久化访问封装
- `backend/app/core/`
  - 配置、数据库、基础设施

### `scripts/`

本地开发入口和辅助脚本。当前最重要的是：

- `scripts/dev-oneclick.ps1`
  - 一键拉起 Docker、backend、frontend，并做基本检查

### `docs/`

项目文档层。职责不是运行代码，而是帮助理解产品、架构、接口、前端结构、当前 demo 输出。

关键文档：

- `README.md`
  - 作品集评审入口
- `ARCHITECTURE.md`
  - 系统设计总览
- `docs/frontend-guide.md`
  - 前端 Workbench 改动指引
- `docs/workbench-current-state.md`
  - 当前 demo 页面结果快照
- `docs/API_CONTRACT.md`
  - API 契约
- `docs/AGENT_WORKFLOWS.md`
  - workflow 说明

### `Reference/`

工程参考资料，不是当前产品源码主链路的一部分。可以用于对照旧实现思路，但不应当被当作当前功能入口，也不建议在未确认用途前删除。

## 2. 核心功能到文件映射

这一节按 Step 1 到 Step 9 组织，而不是按目录树平铺。

### Step 1. 创建知识库

功能：创建、列出、选择知识库，作为后续所有步骤的上下文根节点。

- 前端
  - `frontend/app/page.tsx`
    - 首页只装载 Workbench
  - `frontend/components/demo/mvp-demo-workbench.tsx`
    - Step 1 表单、知识库列表、创建成功后的上下文切换
  - `frontend/lib/api/client.ts`
    - `listKnowledgeBases`、`createKnowledgeBase`
  - `frontend/lib/store/demo-store.ts`
    - 保存当前 `knowledgeBaseId`，并在切换知识库时清空下游步骤状态
- 后端
  - `backend/app/api/routes/knowledge_bases.py`
    - HTTP 入口
  - `backend/app/services/knowledge_base_service.py`
    - 业务逻辑
  - `backend/app/models/knowledge_base.py`
    - ORM 模型
  - `backend/app/schemas/knowledge_base.py`
    - 请求与响应 schema

### Step 2. 上传文档

功能：把 PDF / Markdown / TXT 等学习资料挂到某个知识库下。

- 前端
  - `frontend/components/demo/mvp-demo-workbench.tsx`
    - 文件选择、上传动作、文档列表、当前文档选择
  - `frontend/lib/api/client.ts`
    - `listDocuments`、`uploadDocument`
  - `frontend/app/api/learnflow/[...path]/route.ts`
    - same-origin 代理到 backend
- 后端
  - `backend/app/api/routes/documents.py`
    - 上传和文档处理相关接口
  - `backend/app/services/document_service.py`
    - 文档元数据与状态管理
  - `backend/app/services/storage_service.py`
    - MinIO / S3-compatible 对象存储交互
  - `backend/app/models/knowledge.py`
    - 文档与 chunk 相关实体
  - `backend/app/repositories/document_repository.py`
    - 文档持久化访问
  - `backend/app/schemas/document.py`
    - 文档接口 schema

### Step 3. 解析与切块

功能：读取上传文件内容，解析文本并切成可检索 chunk。

- 前端
  - `frontend/components/demo/mvp-demo-workbench.tsx`
    - Process 按钮、结果展示、状态刷新
- 后端
  - `backend/app/api/routes/documents.py`
    - 触发 `process`
  - `backend/app/services/parser_service.py`
    - 文件解析
  - `backend/app/services/chunking_service.py`
    - 文本切块
  - `backend/app/services/document_service.py`
    - 更新文档状态与 chunk 数
  - `backend/app/repositories/document_chunk_repository.py`
    - chunk 持久化写入
  - `backend/app/models/knowledge.py`
    - chunk ORM 结构

### Step 4. 生成 embedding 并入库

功能：为 chunk 生成向量，并写入 PostgreSQL / pgvector。

- 前端
  - `frontend/components/demo/mvp-demo-workbench.tsx`
    - Embed 按钮与结果展示
  - `frontend/lib/api/client.ts`
    - `embedDocument`
- 后端
  - `backend/app/api/routes/documents.py`
    - 触发 `embed`
  - `backend/app/services/document_embedding_service.py`
    - embedding 主业务流程
  - `backend/app/services/embedding_provider.py`
    - OpenAI-compatible embedding provider 封装
  - `backend/app/services/document_service.py`
    - 文档状态更新
  - `backend/app/core/config.py`
    - embedding 相关环境变量
  - `backend/app/core/database.py`
    - async engine / session 与 pgvector 依赖环境

### Step 5. QA 检索与回答

功能：基于已嵌入知识库做 retrieval + answer + sources。

- 前端
  - `frontend/components/demo/mvp-demo-workbench.tsx`
    - QA 输入、提交、答案与 sources 展示
  - `frontend/lib/api/client.ts`
    - `askQuestion`
- 后端
  - `backend/app/api/routes/qa.py`
    - QA HTTP 接口
  - `backend/app/workflows/qa_workflow.py`
    - LangGraph QA 主链路
  - `backend/app/services/rag_service.py`
    - 组织检索与生成
  - `backend/app/services/retrieval_service.py`
    - 向量检索
  - `backend/app/services/qa_prompt_builder.py`
    - QA prompt
  - `backend/app/services/llm_provider.py`
    - LLM 调用封装
  - `backend/app/schemas/qa.py`
    - QA schema

### Step 6. 创建 Learning Goal

功能：定义学习目标、目标水平、学习周期和背景。

- 前端
  - `frontend/components/demo/mvp-demo-workbench.tsx`
    - Step 6 表单与结果显示
  - `frontend/lib/store/demo-store.ts`
    - 保存 `learningGoalId`
  - `frontend/lib/api/client.ts`
    - `createLearningGoal`
- 后端
  - `backend/app/api/routes/learning_paths.py`
    - learning goal 与 learning path 接口入口
  - `backend/app/services/learning_path_service.py`
    - 创建 learning goal
  - `backend/app/repositories/learning_repository.py`
    - 持久化访问
  - `backend/app/models/learning.py`
    - goal / path / node 相关 ORM
  - `backend/app/schemas/learning.py`
    - learning goal / path schema

### Step 7. 生成 Learning Path

功能：从学习目标和知识库内容生成路径节点，并选中一个 node 进入 lesson。

- 前端
  - `frontend/components/demo/mvp-demo-workbench.tsx`
    - Step 7 生成按钮、路径结果展示、节点选择
  - `frontend/components/demo/workbench/learning-path-visualization.tsx`
    - 路径节点可视化
  - `frontend/lib/api/client.ts`
    - `generateLearningPath`、`getLearningPath`
  - `frontend/lib/store/demo-store.ts`
    - 保存 `learningPathId`、`learningPathNodeId`
- 后端
  - `backend/app/api/routes/learning_paths.py`
    - HTTP 接口
  - `backend/app/workflows/learning_path_workflow.py`
    - LangGraph learning path 主链路
  - `backend/app/services/learning_path_service.py`
    - 路径持久化与结果组织
  - `backend/app/services/learning_path_prompt_builder.py`
    - 路径生成 prompt
  - `backend/app/services/retrieval_service.py`
    - 为路径生成提供知识上下文
  - `backend/app/services/llm_provider.py`
    - 路径生成模型调用

### Step 8. 生成 Lesson

功能：基于选中的 learning path node 生成 lesson markdown、summary 和 citations。

- 前端
  - `frontend/components/demo/mvp-demo-workbench.tsx`
    - Step 8 结果渲染
  - `react-markdown` 使用点在 `mvp-demo-workbench.tsx`
    - 把 lesson markdown 直接渲染到页面
  - `frontend/lib/api/client.ts`
    - `generateLesson`、`getLesson`
- 后端
  - `backend/app/api/routes/lessons.py`
    - lesson 相关接口
  - `backend/app/services/lesson_service.py`
    - lesson 主业务
  - `backend/app/services/lesson_prompt_builder.py`
    - lesson prompt
  - `backend/app/services/retrieval_service.py`
    - 提供 citation 上下文
  - `backend/app/services/llm_provider.py`
    - lesson 生成模型调用
  - `backend/app/schemas/lesson.py`
    - lesson schema

### Step 9. 生成 Quiz、提交 Attempt、更新 Mastery

功能：为 lesson 生成 quiz，提交答案，返回分数、feedback 和 updated mastery。

- 前端
  - `frontend/components/demo/mvp-demo-workbench.tsx`
    - quiz 生成、选项选择、提交 attempt、展示 score / feedback / updated mastery
  - `frontend/lib/api/client.ts`
    - `generateQuiz`、`submitQuizAttempt`
  - `frontend/lib/store/demo-store.ts`
    - 保存 `quizId`
- 后端
  - `backend/app/api/routes/quizzes.py`
    - quiz 与 attempt 接口
  - `backend/app/services/quiz_service.py`
    - quiz 生成与评分主业务
  - `backend/app/services/quiz_prompt_builder.py`
    - quiz prompt
  - `backend/app/repositories/quiz_repository.py`
    - quiz / question / attempt / mastery 持久化访问
  - `backend/app/models/quiz.py`
    - quiz / attempt / mastery ORM
  - `backend/app/schemas/quiz.py`
    - quiz 与 attempt schema

## 3. 关键入口文件

这一节只列你维护时最先应该打开的文件。

### 前端关键入口

- `frontend/app/page.tsx`
  - 首页入口，当前只渲染 `MVPDemoWorkbench`
- `frontend/components/demo/mvp-demo-workbench.tsx`
  - 前端主中枢
  - 同时包含 9 个步骤 UI、React Query 调用、step gate、结果面板、局部状态
- `frontend/lib/api/client.ts`
  - 前端所有后端调用都应该优先从这里入手
- `frontend/lib/store/demo-store.ts`
  - 跨步骤 ID 状态源头，决定后续步骤是否能解锁
- `frontend/app/api/learnflow/[...path]/route.ts`
  - 浏览器请求先经过这里，再转发到 backend
- `frontend/app/globals.css`
  - 全局样式与 Tailwind 入口

### 后端关键入口

- `backend/main.py`
  - 真正的 backend 启动入口
  - 负责 Windows SelectorEventLoop 和代理环境清理
- `backend/app/main.py`
  - FastAPI app 装配点，注册所有 router
- `backend/app/core/config.py`
  - 环境变量与配置来源
- `backend/app/core/database.py`
  - async engine / session 生命周期
- `backend/app/api/routes/*.py`
  - 查接口从这里开始
- `backend/app/workflows/*.py`
  - 查 LangGraph 主链路从这里开始
- `backend/app/services/*.py`
  - 查业务逻辑与 provider 行为从这里开始

## 4. 支撑但非业务核心的文件

这些文件有用，但不是主功能最核心的实现点。

### 前端支撑层

- `frontend/components/demo/workbench/demo-shell.tsx`
  - 页面壳层和布局
- `frontend/components/demo/workbench/step-card.tsx`
  - 每一步的统一视觉容器
- `frontend/components/demo/workbench/context-summary.tsx`
  - 右侧 demo context 摘要
- `frontend/components/demo/workbench/flow-progress.tsx`
  - 当前进度显示
- `frontend/components/demo/workbench/ui-state.tsx`
  - 状态展示面板
- `frontend/components/ui/*`
  - button、card、badge、input、textarea 等基础 UI primitive
- `frontend/components/providers.tsx`
  - provider 装配，属于应用支撑层

### 后端支撑层

- `backend/app/services/status_store.py`
  - 状态记录辅助
- `backend/app/api/routes/health.py`
  - 健康检查
- `backend/app/api/routes/search.py`
  - 搜索辅助接口，不是当前 Step 1~9 主工作台核心
- `backend/app/models/base.py`
  - ORM 基础类
- `backend/app/models/user.py`
  - 用户占位实体，当前不是产品主亮点
- `backend/app/services/embedding_provider.py`
  - provider 封装本身重要，但它是基础设施，不是业务步骤 UI 入口
- `backend/app/services/llm_provider.py`
  - 同上

### 文档支撑层

- `README.md`
  - 适合给评审快速看项目价值，不适合拿来找文件职责
- `ARCHITECTURE.md`
  - 讲系统设计，不替代文件地图
- `docs/frontend-guide.md`
  - 适合前端改 UI 或排查按钮 gate
- `docs/workbench-current-state.md`
  - 适合看当前 demo 输出，不适合做源码入口索引

## 5. 可清理内容边界

这里故意只列“明显可删”的内容，不做激进删减建议。

### 可以优先清理

- `frontend/.next/`
  - Next.js 构建产物，可重建
- `frontend/node_modules/`
  - 前端依赖目录，可通过 `npm install` 重建
- `backend/app/**/__pycache__/`
  - Python 字节码缓存，可重建
- `backend/tmp/` 或同类临时日志目录
  - 仅当里面是运行日志、启动日志、调试输出时可清理
- 本地临时导出文件
  - 例如排障时生成的日志、截图、一次性中间文件

### 当前不要因为“不常改”就删掉

- `scripts/dev-oneclick.ps1`
  - 本地启动入口，排障时也依赖它
- `ARCHITECTURE.md`
  - 系统设计说明
- `docs/API_CONTRACT.md`
  - API 契约
- `docs/AGENT_WORKFLOWS.md`
  - workflow 说明
- `docs/frontend-guide.md`
  - 前端维护说明
- `docs/workbench-current-state.md`
  - demo 运行证据
- `Reference/`
  - 工程参考资料，虽然不是主链路源码，但删之前应先确认后续是否还需要参考旧实现

### 这份文档不直接判定可删的内容

这些内容可能冗余，也可能仍然有维护价值。本轮不建议直接删除，除非你逐个复核：

- `docs/` 中的历史说明文档
- `backend/tests/` 与 `frontend` 相关验证脚本
- 非主路径的 route / service / schema 文件
- 根目录下的说明性 Markdown、迁移文件、配置文件

## 6. 快速定位建议

如果你后面要继续整理项目，可以按下面的顺序排查：

1. 先区分“源码主链路”和“构建缓存”
   - 先清 `frontend/.next/`、`node_modules/`、`__pycache__`
2. 再区分“入口文件”和“支撑文件”
   - 先保留 `page.tsx`、`mvp-demo-workbench.tsx`、`client.ts`、`demo-store.ts`、`backend/main.py`、`backend/app/main.py`
3. 再区分“当前 Step 1~9 用到的文件”和“非主链路文件”
   - QA、learning path、lesson、quiz 相关 route / service / workflow 优先保留
4. 最后才去审视疑似低价值文件
   - 但这一轮不要直接删源码，只先做标记和复核

配套文档建议一起看：

- `README.md`
- `ARCHITECTURE.md`
- `docs/frontend-guide.md`
- `docs/workbench-current-state.md`
