# 阶段 4 · 第 2 关（模块 2）：全栈流式 RAG 知识库后端
# 启动命令（在 PyCharm 终端 Alt+F12 中运行）：
#   cd 阶段4_AI工程_RAG与Agent/rag_app
#   uvicorn server:app --reload

import json
import os
from dotenv import load_dotenv
import requests
from fastapi import FastAPI, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from rag_engine import (
    init_db, load_messages, save_message, clear_messages,
    extract_text, split_text, save_chunks, load_all_chunks, clear_docs, search_top_k
)

app = FastAPI(title="全栈流式 RAG 知识库 AI 助手")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

init_db()

# 从本地 .env 文件安全加载密钥（.env 已加入 .gitignore，绝不上传 GitHub！）
load_dotenv()
API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
DEEPSEEK_URL = "https://api.deepseek.com/chat/completions"
HEADERS = {
    "Authorization": f"Bearer {API_KEY}",
    "Content-Type": "application/json"
}


class ChatInput(BaseModel):
    message: str


# === 接口 1：上传文档（支持 .txt / .md / .pdf）===
@app.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    raw_bytes = await file.read()
    text = extract_text(file.filename, raw_bytes)
    chunks = split_text(text)
    if not chunks:
        return {"success": False, "msg": "未能从文件中提取到有效文字（请检查 split_text 是否已写好）"}
    save_chunks(file.filename, chunks)
    total = len(load_all_chunks())
    return {
        "success": True,
        "filename": file.filename,
        "added_chunks": len(chunks),
        "total_chunks": total
    }


# === 接口 2：查询 & 清空知识库状态 ===
@app.get("/docs_status")
def docs_status():
    all_chunks = load_all_chunks()
    filenames = sorted({c["filename"] for c in all_chunks})
    return {"total_chunks": len(all_chunks), "files": filenames}


@app.delete("/docs")
def delete_docs():
    clear_docs()
    return {"success": True, "msg": "知识库已清空"}


# === 接口 3：全栈流式 RAG 对话接口 ===
@app.post("/chat/stream")
def chat_stream(req: ChatInput):
    # 1. 读取历史聊天记录
    db_rows = load_messages()
    all_chunks = load_all_chunks()

    # === TODO 2（只需 5～6 行！）：把 RAG 检索接入对话 ===
    # 思路：
    #   1) 调用 hits = search_top_k(req.message, all_chunks, top_k=3) 检索最相关的前 3 段资料
    #   2) 决定本次发给 DeepSeek 的最终用户消息 user_prompt：
    #      - 如果 hits 不为空（if hits:）：
    #          先拼出参考资料文本：
    #            context = "\n\n".join(f"[来源:{h['filename']}] {h['content']}" for h in hits)
    #          再把 system_prompt 设为严格知识库模式，并让：
    #            user_prompt = f"【参考资料】\n{context}\n\n【用户问题】\n{req.message}"
    #      - 否则（知识库为空或没命中资料）：
    #          走普通友好助手模式，user_prompt = req.message
    user_prompt = req.message
    # 请在下面写出 TODO 2（覆盖上面的 system_prompt 和 user_prompt）：
    hits = search_top_k(req.message, all_chunks, top_k=3)
    if hits:
        system_prompt = "你是一个严谨的知识库助手，请优先根据【参考资料】回答，并注明参考的文件来源。"
        context = "\n\n".join(f"[来源:{h['filename']}] {h['content']}" for h in hits)
        user_prompt = f"[参考资料]\n{context}\n\n[用户问题]\n{req.message}"
    else:
        system_prompt = "你是一个简洁友好的 AI 助手。"
        user_prompt = req.message




    messages = [{"role": "system", "content": system_prompt}]
    for row in db_rows[-10:]:   # 最多带最近 10 条历史，省 Token 又不忘事！
        messages.append({"role": row["role"], "content": row["content"]})
    messages.append({"role": "user", "content": user_prompt})

    def generate():
        payload = {"model": "deepseek-chat", "messages": messages, "stream": True}
        full_reply = ""
        try:
            with requests.post(
                DEEPSEEK_URL, headers=HEADERS, json=payload, stream=True, timeout=60
            ) as res:
                if res.status_code != 200:
                    yield f"⚠️ DeepSeek 返回错误，状态码：{res.status_code}"
                    return
                for line in res.iter_lines(decode_unicode=True):
                    if not line or not line.startswith("data: "):
                        continue
                    chunk_str = line[6:].strip()
                    if chunk_str == "[DONE]":
                        break
                    chunk_data = json.loads(chunk_str)
                    piece = chunk_data["choices"][0].get("delta", {}).get("content") or ""
                    if piece:
                        full_reply += piece
                        yield piece

            if full_reply:
                save_message("user", req.message)
                save_message("assistant", full_reply)
        except requests.RequestException:
            yield "\n⚠️ 网络请求出错，请检查网络！"

    return StreamingResponse(generate(), media_type="text/plain; charset=utf-8")


@app.get("/history")
def history():
    db_rows = load_messages()
    return {"count": len(db_rows), "messages": db_rows}


@app.delete("/history")
def delete_history():
    clear_messages()
    return {"success": True, "msg": "对话记录已清空"}
