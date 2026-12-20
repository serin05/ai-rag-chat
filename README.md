# AI RAG Chat — 全栈流式知识库 AI 助手

一个轻量、现代、前后端分离的 **全栈 AI（RAG 知识库）** 对话工作台，基于 **FastAPI + SQLite + React 19 (Vite + Tailwind CSS) + DeepSeek API + Docker** 构建。

## ✨ 核心特性

- **流式打字机对话（SSE）**：后端开启 DeepSeek `stream=True` + FastAPI `StreamingResponse`，前端通过 `ReadableStream` + `TextDecoder` 实时逐字渲染，告别长等待。
- **上传本地文档即问即答（RAG）**：支持上传 `.txt`、`.md`、`.pdf` 文档，采用滑动窗口切块（`chunk_size=300, overlap=50`）与 Top-K 多段检索（2-gram 词组 + 单字混合打分），回答自动附带文件来源引用。
- **现代前端 + 轻量单页双版本**：
  - `frontend/`：**React 19 + Vite 6 + Tailwind CSS v4** 工程化前端（支持 `VITE_API_BASE` 环境变量配置，开箱支持 Vercel 云端部署）。
  - `index.html`：零构建依赖的单文件原生前端，双击即可快速试用。
- **SQLite 双表持久化存储**：对话历史（`messages`）与知识库切片（`doc_chunks`）永久落盘，重启服务不丢失记忆。
- **容器化与密钥安全**：内置 `Dockerfile.backend`、`Dockerfile.frontend` 与 `docker-compose.yml` 一键编排；采用 `.env` + `.gitignore` + `.dockerignore` 严格隔离 API Key。

## 🏗️ 系统架构

```text
React + Vite + Tailwind 前端 (frontend/，开发 5173 / Docker 8080 / 云端 Vercel)
    │  fetch() 流式接收 / 上传文档 / 历史与知识库管理
    ▼  HTTP + JSON / Streaming
FastAPI 后端 (server.py，端口 8000)
    ├── POST   /upload       ──► 解析 TXT/MD/PDF -> 滑动窗口切块 -> 存入 SQLite
    ├── GET    /docs_status  ──► 查看知识库文件与切片统计
    ├── DELETE /docs         ──► 清空知识库
    ├── GET    /history      ──► 读取历史聊天记录
    ├── DELETE /history      ──► 清空历史记录
    └── POST   /chat/stream  ──► Top-3 检索知识库 -> 拼接 Prompt -> DeepSeek 流式输出 -> 写入 SQLite
    │                                          │
    ▼                                          ▼
SQLite 数据库 (rag_app.db)           DeepSeek Chat API
```

## 🚀 快速启动

### 方式一：本地前后端开发启动

#### 1. 配置 API Key
复制 `.env.example` 为 `.env`，填入你的 DeepSeek API Key：
```env
DEEPSEEK_API_KEY=sk-你的密钥
```

#### 2. 启动 Python FastAPI 后端（端口 8000）
```bash
pip install -r requirements.txt
uvicorn server:app --reload
```

#### 3. 启动 React 现代前端（端口 5173）
```bash
cd frontend
npm install
npm run dev
```
在浏览器打开 `http://localhost:5173` 即可使用！（也可以直接双击根目录 `index.html` 体验零依赖轻量版。）

---

### 方式二：Docker Compose 一键启动 🐳

配置好根目录 `.env` 后，一条命令同时构建并启动前后端容器：
```bash
docker compose up -d --build
```
启动后在浏览器访问 `http://localhost:8080` 即可！

---

### 方式三：云端免费部署（Vercel + Render）

1. **后端部署至 Render / Zeabur**：连接本仓库，启动命令设为 `uvicorn server:app --host 0.0.0.0 --port $PORT`，在云平台后台设置环境变量 `DEEPSEEK_API_KEY`。
2. **前端部署至 Vercel**：将 Root Directory 设为 `frontend`，在环境变量中添加 `VITE_API_BASE=https://你的公网后端域名`。

## 📂 目录结构

```text
.
├── server.py            # FastAPI 后端路由、CORS 与流式 RAG 对话
├── rag_engine.py        # 文档解析、滑动窗口切块、SQLite 存储与 Top-K 检索
├── index.html           # 零构建依赖的轻量原生前端页面
├── frontend/            # 现代工程前端（React 19 + Vite 6 + Tailwind CSS v4）
│   ├── src/App.jsx      # 核心聊天与知识库管理组件
│   ├── package.json
│   └── vite.config.js
├── Dockerfile.backend   # FastAPI 后端容器镜像配方
├── Dockerfile.frontend  # React 两阶段构建 + Nginx 托管配方
├── docker-compose.yml   # 前后端一键编排配置
├── requirements.txt     # Python 依赖清单
├── .env.example         # 环境变量配置模板
├── .dockerignore        # Docker 构建忽略清单
└── .gitignore           # Git 忽略清单（保护 .env、数据库与 node_modules）
```
