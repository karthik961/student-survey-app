import React, { useEffect, useMemo, useRef, useState } from "react";
import { sendAgentQuery, resetAgentSession } from "../services/agentApi";

const WELCOME = `Hi! I'm your AI Survey Assistant.

I can help you **create**, **search**, **update**, and **delete** student surveys using plain English.

**Tips for creating a survey**
Mention as much as you can in one message:
- full name, address, phone, email
- survey date (YYYY-MM-DD)
- what the student liked most (Students / Location / Campus / Atmosphere / Dorm Rooms / Sports)
- how they heard about the university (Friends / Television / Internet / Other)
- their recommendation likelihood (Very Likely / Likely / Neutral / Unlikely / Very Unlikely)

I'll always ask for the missing pieces and confirm before writing anything to the database.`;

const EXAMPLE_PROMPTS = [
  {
    label: "Create",
    prompt:
      'Create a survey for Jane Smith. She lives at 12 Main St, Boston, MA 02118. Phone 617-555-0101, email jane@example.com. Survey date 2026-04-20. She liked atmosphere and sports, heard about us from friends, very likely to recommend.',
  },
  {
    label: "Read",
    prompt: "Show me all surveys where students liked dorms.",
  },
  {
    label: "Count",
    prompt: "How many students are unlikely to recommend the school?",
  },
  {
    label: "Update",
    prompt: "Change John Doe's recommendation to Likely.",
  },
  {
    label: "Delete",
    prompt: "Delete John Doe's survey.",
  },
];

function genSessionId() {
  return (
    "sess-" +
    Math.random().toString(36).slice(2, 9) +
    "-" +
    Date.now().toString(36)
  );
}

function renderMessageContent(text) {
  // Very small markdown-ish renderer: code blocks, **bold**, *italic*
  if (!text) return null;

  const blocks = [];
  const parts = text.split(/```/);
  parts.forEach((chunk, idx) => {
    if (idx % 2 === 1) {
      blocks.push(
        <pre key={`code-${idx}`} className="chat-code">
          <code>{chunk.replace(/^\w+\n/, "")}</code>
        </pre>
      );
    } else {
      chunk.split("\n").forEach((line, lineIdx) => {
        blocks.push(
          <p key={`l-${idx}-${lineIdx}`} className="chat-line">
            {renderInline(line)}
          </p>
        );
      });
    }
  });
  return blocks;
}

function renderInline(line) {
  const nodes = [];
  let remaining = line;
  let key = 0;
  const boldRe = /\*\*([^*]+)\*\*/;
  const italicRe = /\*([^*]+)\*/;
  while (remaining.length) {
    const bMatch = remaining.match(boldRe);
    const iMatch = remaining.match(italicRe);
    let pick = null;
    if (bMatch && (!iMatch || bMatch.index <= iMatch.index)) pick = { m: bMatch, tag: "b" };
    else if (iMatch) pick = { m: iMatch, tag: "i" };
    if (!pick) {
      nodes.push(<span key={key++}>{remaining}</span>);
      break;
    }
    const before = remaining.slice(0, pick.m.index);
    if (before) nodes.push(<span key={key++}>{before}</span>);
    if (pick.tag === "b") nodes.push(<strong key={key++}>{pick.m[1]}</strong>);
    else nodes.push(<em key={key++}>{pick.m[1]}</em>);
    remaining = remaining.slice(pick.m.index + pick.m[0].length);
  }
  return nodes;
}

export default function ChatAssistant() {
  const [sessionId, setSessionId] = useState(() => genSessionId());
  const [messages, setMessages] = useState(() => [
    { role: "assistant", content: WELCOME },
  ]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [pending, setPending] = useState(null);
  const listRef = useRef(null);

  useEffect(() => {
    if (listRef.current) {
      listRef.current.scrollTop = listRef.current.scrollHeight;
    }
  }, [messages, busy]);

  const placeholder = useMemo(() => {
    if (pending?.action === "create") return "Type yes to create, no to cancel";
    if (pending?.action === "update") return "Type yes to apply the update, no to cancel";
    if (pending?.action === "delete") return "Type yes to delete, no to cancel";
    return "Ask me to create, find, update, or delete a survey...";
  }, [pending]);

  async function submit(text) {
    if (!text.trim() || busy) return;
    const userMsg = { role: "user", content: text };
    setMessages((m) => [...m, userMsg]);
    setInput("");
    setBusy(true);
    try {
      const data = await sendAgentQuery(sessionId, text);
      setMessages((m) => [
        ...m,
        { role: "assistant", content: data.response, meta: data },
      ]);
      setPending(data.pending_action || null);
    } catch (err) {
      setMessages((m) => [
        ...m,
        {
          role: "assistant",
          content:
            "⚠️ I couldn't reach the agent service. Please make sure it's running and try again.\n\n" +
            (err?.message || ""),
        },
      ]);
    } finally {
      setBusy(false);
    }
  }

  function handleSubmit(e) {
    e.preventDefault();
    submit(input);
  }

  async function handleReset() {
    try {
      await resetAgentSession(sessionId);
    } catch (_) {
      // ignore
    }
    setSessionId(genSessionId());
    setPending(null);
    setMessages([{ role: "assistant", content: WELCOME }]);
  }

  return (
    <div className="chat-card">
      <div className="chat-header">
        <div>
          <h2 className="card-title" style={{ margin: 0 }}>
            AI Survey Assistant
          </h2>
          <p className="card-subtitle" style={{ margin: "4px 0 0" }}>
            Natural-language CRUD powered by LangGraph + MCP
          </p>
        </div>
        <button className="btn btn-secondary" onClick={handleReset}>
          New conversation
        </button>
      </div>

      <div className="chat-body">
        <aside className="chat-sidebar">
          <h3 className="chat-sidebar-title">Example prompts</h3>
          <ul className="chat-examples">
            {EXAMPLE_PROMPTS.map((p) => (
              <li key={p.label}>
                <button
                  className="chat-example-btn"
                  onClick={() => submit(p.prompt)}
                  disabled={busy}
                  title={p.prompt}
                >
                  <span className="chat-example-label">{p.label}</span>
                  <span className="chat-example-text">{p.prompt}</span>
                </button>
              </li>
            ))}
          </ul>
          {pending && (
            <div className="chat-pending">
              <div className="chat-pending-title">Awaiting confirmation</div>
              <div className="chat-pending-sub">{pending.action?.toUpperCase()}</div>
              <div className="chat-pending-actions">
                <button
                  className="btn btn-primary"
                  onClick={() => submit("yes")}
                  disabled={busy}
                >
                  Yes
                </button>
                <button
                  className="btn btn-secondary"
                  onClick={() => submit("no")}
                  disabled={busy}
                >
                  No
                </button>
              </div>
            </div>
          )}
        </aside>

        <section className="chat-main">
          <div ref={listRef} className="chat-messages">
            {messages.map((m, idx) => (
              <div
                key={idx}
                className={m.role === "user" ? "chat-msg user" : "chat-msg agent"}
              >
                <div className="chat-bubble">{renderMessageContent(m.content)}</div>
              </div>
            ))}
            {busy && (
              <div className="chat-msg agent">
                <div className="chat-bubble chat-typing">Thinking…</div>
              </div>
            )}
          </div>

          <form className="chat-input-row" onSubmit={handleSubmit}>
            <input
              className="chat-input"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder={placeholder}
              disabled={busy}
              autoFocus
            />
            <button
              type="submit"
              className="btn btn-primary"
              disabled={busy || !input.trim()}
            >
              Send
            </button>
          </form>
        </section>
      </div>
    </div>
  );
}
