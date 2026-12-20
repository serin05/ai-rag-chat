# 阶段 4 · 第 2 关（模块 1）：RAG 知识库核心引擎
# 职责：解析 TXT/MD/PDF 文档 -> 滑动窗口切块 -> 存入 SQLite -> Top-K 检索相关段落

import io
import sqlite3
from pypdf import PdfReader

DB_FILE = "rag_app.db"


def init_db():
    """初始化两张表：messages（聊天记忆）和 doc_chunks（上传文档切片）"""
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            role TEXT NOT NULL,
            content TEXT NOT NULL
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS doc_chunks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            filename TEXT NOT NULL,
            content TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()


# === 聊天记录读写（复用阶段 2 的熟悉逻辑）===
def load_messages():
    conn = sqlite3.connect(DB_FILE)
    rows = conn.execute("SELECT id, role, content FROM messages ORDER BY id ASC").fetchall()
    conn.close()
    return [{"id": r[0], "role": r[1], "content": r[2]} for r in rows]


def save_message(role, content):
    conn = sqlite3.connect(DB_FILE)
    conn.execute("INSERT INTO messages (role, content) VALUES (?, ?)", (role, content))
    conn.commit()
    conn.close()


def clear_messages():
    conn = sqlite3.connect(DB_FILE)
    conn.execute("DELETE FROM messages")
    conn.commit()
    conn.close()


# === 知识库文档解析与读写 ===
def extract_text(filename, raw_bytes):
    """根据文件后缀，把上传的字节内容提取成纯文本"""
    lower = filename.lower()
    if lower.endswith(".pdf"):
        reader = PdfReader(io.BytesIO(raw_bytes))
        pages = [page.extract_text() or "" for page in reader.pages]
        return "\n".join(pages)
    # 默认按 UTF-8 文本读取（.txt / .md 等）
    return raw_bytes.decode("utf-8", errors="ignore")


# === TODO 1（纯 Python 核心练习，约 7 行！）：实现 RAG 滑动窗口切块 ===
# 为什么不用之前的 split("\n\n")？因为很多 PDF 根本没有规范的空行，或者某一段特别长！
# 真实 RAG 工程做法：按固定字数切（如每块 300 字），而且相邻两块重叠 50 字（overlap），防止把一句话硬生生从中间切断！
#
# 请你实现 split_text(text, chunk_size=300, overlap=50)：
#   1. 先准备一个空列表 chunks = []，以及起点位置 start = 0
#   2. 用 while start < len(text): 循环切片：
#      - 切出一块：piece = text[start : start + chunk_size].strip()
#      - 如果 piece 不为空（if piece:），就追加进 chunks
#      - 起点往后滑动一步：start += chunk_size - overlap
#   3. 循环结束后 return chunks
def split_text(text, chunk_size=300, overlap=50):
    # 在这里写出上面的滑动窗口切块代码（写完记得把下面这行 pass 删掉！）
    chunks = []
    start = 0
    while start < len(text):
        piece = text[start : start + chunk_size].strip()
        if piece:
            chunks.append(piece)
        start += chunk_size-overlap

    return chunks


def save_chunks(filename, chunks):
    conn = sqlite3.connect(DB_FILE)
    for chunk in chunks:
        conn.execute(
            "INSERT INTO doc_chunks (filename, content) VALUES (?, ?)",
            (filename, chunk)
        )
    conn.commit()
    conn.close()


def load_all_chunks():
    conn = sqlite3.connect(DB_FILE)
    rows = conn.execute("SELECT id, filename, content FROM doc_chunks ORDER BY id ASC").fetchall()
    conn.close()
    return [{"id": r[0], "filename": r[1], "content": r[2]} for r in rows]


def clear_docs():
    conn = sqlite3.connect(DB_FILE)
    conn.execute("DELETE FROM doc_chunks")
    conn.commit()
    conn.close()


# === 升级版检索引擎：双字词组(2-gram) + 单字混合打分，返回最相关的 Top-K 段 ===
# （未来做更大项目时，只需把这 1 个函数替换成 Embedding 向量数据库检索，其他代码一行不用改！）
def search_top_k(question, chunks, top_k=3):
    if not chunks:
        return []

    stop_words = set("的是了吗呢啊吧呀在有和与就都而及？?！!，,。.")
    q_clean = "".join(ch for ch in question.lower() if ch not in stop_words and not ch.isspace())
    q_chars = set(q_clean)
    # 抽出连续 2 个字的词组（如 "报销"、"密码"、"例会"），命中词组权重更高！
    q_bigrams = {q_clean[i : i + 2] for i in range(len(q_clean) - 1)}

    scored = []
    for item in chunks:
        text_lower = item["content"].lower()
        score = 0
        for bg in q_bigrams:
            if bg in text_lower:
                score += 3   # 命中 2 字词组加 3 分
        for ch in q_chars:
            if ch in text_lower:
                score += 1   # 命中单字加 1 分
        if score > 0:
            scored.append((score, item))

    # 按得分从高到低排序，取前 top_k 段
    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [item for _, item in scored[:top_k]]
