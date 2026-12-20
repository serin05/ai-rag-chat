import { useState, useEffect, useRef } from "react";

const API_BASE = import.meta.env.VITE_API_BASE || "http://127.0.0.1:8000";

export default function App() {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [docsInfo, setDocsInfo] = useState({ total_chunks: 0, files: [] });
  const [loading, setLoading] = useState(false);
  const [uploadMsg, setUploadMsg] = useState("");
  const bottomRef = useRef(null);

  useEffect(() => {
    loadHistory();
    loadDocsStatus();
  }, []);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  async function loadHistory() {
    try {
      const res = await fetch(`${API_BASE}/history`);
      const data = await res.json();
      setMessages(data.messages || []);
    } catch {
      setUploadMsg("⚠️ 连不上后端，请确认 FastAPI 服务已启动（默认端口 8000）");
    }
  }

  async function loadDocsStatus() {
    try {
      const res = await fetch(`${API_BASE}/docs_status`);
      const data = await res.json();
      setDocsInfo(data);
    } catch {
      // Connection error already surfaced in loadHistory
    }
  }

  async function handleUpload(e) {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploadMsg("正在上传并切片解析...");
    const formData = new FormData();
    formData.append("file", file);
    try {
      const res = await fetch(`${API_BASE}/upload`, { method: "POST", body: formData });
      const data = await res.json();
      setUploadMsg(data.success ? `✅ 已导入 ${data.filename}（新增 ${data.added_chunks} 段）` : `❌ ${data.msg}`);
      loadDocsStatus();
    } catch {
      setUploadMsg("❌ 上传失败，请检查后端是否在线");
    }
    e.target.value = "";
  }

  async function handleClearDocs() {
    await fetch(`${API_BASE}/docs`, { method: "DELETE" });
    setUploadMsg("🗑️ 知识库已清空");
    loadDocsStatus();
  }

  async function handleClearHistory() {
    await fetch(`${API_BASE}/history`, { method: "DELETE" });
    setMessages([]);
  }

  async function handleSend() {
    const text = input.trim();
    if (!text || loading) return;

    setInput("");
    setLoading(true);

    setMessages((prev) => [
      ...prev,
      { role: "user", content: text },
      { role: "assistant", content: "" },
    ]);

    try {
      const res = await fetch(`${API_BASE}/chat/stream`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: text }),
      });

      const reader = res.body.getReader();
      const decoder = new TextDecoder("utf-8");
      let aiText = "";

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        aiText += decoder.decode(value, { stream: true });
        const latestText = aiText;
        setMessages((prev) => {
          const updated = [...prev];
          updated[updated.length - 1] = { role: "assistant", content: latestText };
          return updated;
        });
      }
    } catch {
      setMessages((prev) => {
        const updated = [...prev];
        updated[updated.length - 1] = { role: "assistant", content: "⚠️ 请求后端失败，请确认后端服务正在运行。" };
        return updated;
      });
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="flex h-screen bg-slate-950 text-slate-100">
      <aside className="w-72 border-r border-slate-800 bg-slate-900/70 p-5 flex flex-col gap-4">
        <div>
          <h1 className="text-lg font-bold text-white">📚 RAG 知识库</h1>
          <p className="text-xs text-slate-400 mt-1">React + Vite + FastAPI 全栈版</p>
        </div>

        <label className="cursor-pointer rounded-xl border border-dashed border-sky-500/60 bg-sky-500/10 p-4 text-center hover:bg-sky-500/20 transition">
          <div className="text-sm font-medium text-sky-300">+ 点击上传 PDF / TXT / MD</div>
          <input type="file" accept=".pdf,.txt,.md" onChange={handleUpload} className="hidden" />
        </label>

        {uploadMsg && (
          <div className="rounded-lg bg-slate-800 px-3 py-2 text-xs text-slate-200">{uploadMsg}</div>
        )}

        <div className="flex-1 overflow-y-auto rounded-xl bg-slate-950/60 p-3 border border-slate-800">
          <div className="text-xs text-slate-400 mb-2">
            当前已索引：<span className="text-sky-400 font-semibold">{docsInfo.total_chunks}</span> 个片段
          </div>
          {docsInfo.files.length === 0 ? (
            <p className="text-xs text-slate-500">暂未上传文档（普通对话模式）</p>
          ) : (
            <ul className="space-y-1.5 text-xs text-slate-300">
              {docsInfo.files.map((fname) => (
                <li key={fname} className="truncate rounded bg-slate-800/80 px-2 py-1">📄 {fname}</li>
              ))}
            </ul>
          )}
        </div>

        <button
          onClick={handleClearDocs}
          className="rounded-lg border border-slate-700 py-2 text-xs text-slate-300 hover:bg-slate-800 cursor-pointer"
        >
          清空知识库文档
        </button>
      </aside>

      <main className="flex-1 flex flex-col">
        <header className="flex items-center justify-between border-b border-slate-800 px-6 py-4">
          <span className="font-semibold text-slate-100">🤖 AI RAG Chat（React 流式知识库）</span>
          <button
            onClick={handleClearHistory}
            className="rounded-lg bg-rose-600/90 px-3.5 py-1.5 text-xs font-medium text-white hover:bg-rose-500 cursor-pointer"
          >
            清空对话
          </button>
        </header>

        <div className="flex-1 overflow-y-auto p-6 space-y-4">
          {messages.length === 0 && (
            <div className="text-center text-sm text-slate-500 mt-20">
              还没有聊天记录，在下方输入问题，或从左侧上传一份资料试试吧！
            </div>
          )}

          {messages.map((msg, idx) => (
            <div
              key={idx}
              className={`flex ${msg.role === "user" ? "justify-end" : "justify-start"}`}
            >
              <div
                className={`max-w-2xl whitespace-pre-wrap rounded-2xl px-4 py-3 text-sm leading-relaxed ${
                  msg.role === "user"
                    ? "bg-blue-600 text-white rounded-br-sm"
                    : "bg-slate-800 text-slate-100 rounded-bl-sm"
                }`}
              >
                {msg.content || (loading && idx === messages.length - 1 ? "思考中..." : "")}
              </div>
            </div>
          ))}
          <div ref={bottomRef} />
        </div>

        <div className="border-t border-slate-800 p-4">
          <div className="mx-auto flex max-w-4xl gap-3">
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter" && !e.nativeEvent.isComposing) handleSend();
              }}
              placeholder="输入你想问 AI 的内容，按回车或点发送..."
              className="flex-1 rounded-xl border border-slate-700 bg-slate-900 px-4 py-3 text-sm text-white placeholder-slate-500 focus:border-sky-500 focus:outline-none"
            />
            <button
              onClick={handleSend}
              disabled={loading}
              className="rounded-xl bg-blue-600 px-6 py-3 text-sm font-medium text-white hover:bg-blue-500 disabled:opacity-50 cursor-pointer"
            >
              {loading ? "回答中..." : "发送"}
            </button>
          </div>
        </div>
      </main>
    </div>
  );
}
