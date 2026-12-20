# AI RAG Chat — 全栈流式知识库 AI 助手

一个轻量、零重型框架依赖的 **全栈 + AI（RAG 知识库）** 个人对话工作台，基于 **FastAPI + SQLite + 原生流式前端 + DeepSeek API** 构建。

## ✨ 核心特性

- **流式打字机对话（SSE）**：后端开启 DeepSeek `stream=True` + FastAPI `StreamingResponse`，前端实时逐字渲染，告别长等待。
- **上传本地文档即问即答（RAG）**：支持直接上传 `.txt`、`.md`、`.pdf` 文档，采用滑动窗口切块（`chunk_size=300, overlap=50`）与 Top-K 多段检索（2-gram 词组 + 单字混合打分），回答附带文件来源引用。
- **SQLite 双表持久化存储**：对话历史（`messages`）与知识库切片（`doc_chunks`）永久落盘，重启服务不丢失记忆。
- **模块化可插拔设计**：检索核心独立封装于 `rag_engine.py`，可无缝升级为 Embedding 向量数据库（Chroma / Qdrant）。
- **安全密钥隔离**：通过 `.env` + `.gitignore` 管理 API Key，杜绝密钥泄露。

## 🏗️ 系统架构

```text
前端网页 (index.html)
   │  fetch() 流式接收 / 上传文件 / 历史管理
   ▼
FastAPI 后端 (server.py)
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

### 1. 安装依赖
```bash
pip install -r requirements.txt
```

### 2. 配置 API Key
复制 `.env.example` 为 `.env`，并填入你的 DeepSeek API Key：
```env
DEEPSEEK_API_KEY=sk-你的密钥
```

### 3. 启动后端并打开前端
```bash
uvicorn server:app --reload
```
服务启动后（默认 `http://127.0.0.1:8000`），直接用浏览器打开 `index.html` 即可开始上传文档与流式对话！

## 📂 目录结构

```text
.
├── server.py         # FastAPI 后端路由、CORS 与流式 RAG 对话
├── rag_engine.py     # 文档解析、滑动窗口切块、SQLite 存储与 Top-K 检索
├── index.html        # 暗黑风格流式聊天与文档上传前端页面
├── requirements.txt  # Python 依赖清单
├── .env.example      # 环境变量配置模板
└── .gitignore        # Git 忽略清单（保护 .env 与本地数据库）
```
