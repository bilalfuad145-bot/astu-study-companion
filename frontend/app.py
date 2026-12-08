"""Professional Streamlit interface for the ASTU Gemini document assistant."""
from __future__ import annotations

import html
import os
import uuid
from datetime import datetime

import httpx
import streamlit as st

st.set_page_config(
    page_title="ASTU Study Companion",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="expanded",
)

API_URL = os.getenv("BACKEND_URL", "http://127.0.0.1:8000").rstrip("/")
SUPPORTED_TYPES = ["pdf", "docx", "txt", "md", "csv", "pptx", "xlsx"]


# ---------- API helpers ----------
def api_request(method: str, path: str, **kwargs):
    try:
        with httpx.Client(timeout=240.0) as client:
            response = client.request(method, f"{API_URL}{path}", **kwargs)
        response.raise_for_status()
        return response.json(), None
    except httpx.HTTPStatusError as exc:
        try:
            detail = exc.response.json().get("detail", exc.response.text)
        except Exception:
            detail = exc.response.text
        return None, str(detail)
    except httpx.HTTPError as exc:
        return None, (
            f"Cannot connect to the backend at {API_URL}. Start the FastAPI server first. "
            f"Details: {exc}"
        )


def new_conversation() -> str:
    conversation_id = str(uuid.uuid4())
    st.session_state.conversations[conversation_id] = {
        "title": "New conversation",
        "messages": [],
        "created_at": datetime.now().strftime("%b %d, %H:%M"),
    }
    st.session_state.active_conversation_id = conversation_id
    return conversation_id


def current_conversation() -> dict:
    conversation_id = st.session_state.active_conversation_id
    return st.session_state.conversations[conversation_id]


def render_sources(sources: list[dict]) -> None:
    if not sources:
        return
    with st.expander(f"📚 Sources used ({len(sources)})", expanded=False):
        for source in sources:
            page = source.get("page_number")
            location = source.get("location") or (f"Page {page}" if page else "Location unavailable")
            citation = source.get("citation", "?")
            st.markdown(f"**[{citation}] {source.get('file_name', 'Unknown file')}** · {location}")
            excerpt = (source.get("excerpt") or "").strip()
            if excerpt:
                st.caption(excerpt[:900] + ("…" if len(excerpt) > 900 else ""))
            if source is not sources[-1]:
                st.divider()


def render_message(message: dict, index: int = 0) -> None:
    """Render a full-width message row with explicit left/right alignment.

    Streamlit's built-in chat_message has an avatar/content grid which can
    visually center the assistant text. Keyed containers give us stable,
    explicit row classes so the assistant row starts at the left edge and the
    user bubble is pushed to the far right.
    """
    role = message.get("role", "assistant")
    message_id = message.get("id") or f"{index}-{uuid.uuid4().hex[:8]}"
    row_key = f"msg-row-{role}-{message_id}"
    created_at = message.get("created_at", "")

    with st.container(key=row_key):
        if role == "user":
            safe_text = html.escape(message.get("content", "")).replace("\n", "<br>")
            safe_time = html.escape(created_at)
            st.markdown(
                f"<div class='message-user-bubble'>{safe_text}</div>"
                f"<div class='message-user-time'>{safe_time}</div>",
                unsafe_allow_html=True,
            )
            return

        st.markdown(
            "<div class='assistant-message-heading'>"
            "<span class='assistant-mark'>✦</span>"
            "<span>ASTU Study Companion</span>"
            "<span class='assistant-time'>" + html.escape(created_at) + "</span>"
            "</div>",
            unsafe_allow_html=True,
        )
        st.markdown(message.get("content", ""))
        render_sources(message.get("sources", []))
        mode = message.get("answer_mode")
        if mode == "retrieval-only":
            st.caption("Evidence retrieval mode · Gemini answer generation is not configured")
        elif mode == "small-talk":
            st.caption("Friendly conversation · no document search required")
        elif mode == "error":
            st.caption("The request could not be completed")

        if message.get("content"):
            st.download_button(
                "Download answer",
                data=message["content"],
                file_name="astu_answer.md",
                mime="text/markdown",
                key=f"download_answer_{message_id}",
            )


# ---------- Session state ----------
if "conversations" not in st.session_state:
    st.session_state.conversations = {}
if "active_conversation_id" not in st.session_state or st.session_state.active_conversation_id not in st.session_state.conversations:
    new_conversation()
if "pending_prompt" not in st.session_state:
    st.session_state.pending_prompt = None


# ---------- Visual design ----------
st.markdown(
    """
    <style>
      :root { --astu-accent:#526fe8; --astu-ink:#1e293b; --astu-muted:#718096; }
      .stApp { background:#f7f8fc; color:var(--astu-ink); }
      [data-testid="stSidebar"] { background:#f0f2f8; border-right:1px solid #e3e7f0; }
      [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p { color:#354052; }
      .main .block-container { max-width:1240px; padding-top:1.25rem; padding-bottom:7rem; }
      .brand-row { display:flex; align-items:center; gap:12px; margin-bottom:4px; }
      .brand-icon { width:42px; height:42px; display:flex; align-items:center; justify-content:center;
        border-radius:14px; background:linear-gradient(135deg,#4e6fe8,#829cff); color:white; font-size:22px; }
      .brand-title { font-size:1.55rem; font-weight:750; color:#182235; letter-spacing:-.035em; }
      .brand-subtitle { color:#7b8495; font-size:.92rem; margin:2px 0 1.35rem 54px; }
      .welcome-panel { border:1px solid #e6eaf3; background:linear-gradient(135deg,#fff,#f4f6ff);
        border-radius:22px; padding:28px 30px; margin:1.1rem 0 1rem; box-shadow:0 8px 28px rgba(24,39,75,.04); }
      .welcome-panel h2 { color:#202b40; font-size:1.6rem; margin:0 0 7px 0; }
      .welcome-panel p { color:#687386; margin:0; }

      /* Every keyed message row takes the full transcript width. */
      div[class*="st-key-msg-row-assistant"],
      div[class*="st-key-msg-row-user"] {
        width:100% !important; max-width:100% !important; box-sizing:border-box !important;
        margin:0 !important; padding:14px 0 !important; border:0 !important;
        background:transparent !important;
      }
      /* Assistant: force every widget inside the row to start at the far left. */
      div[class*="st-key-msg-row-assistant"] [data-testid="stVerticalBlock"] {
        width:100% !important; max-width:100% !important; display:flex !important;
        flex-direction:column !important; align-items:flex-start !important;
        gap:.35rem !important;
      }
      div[class*="st-key-msg-row-assistant"] [data-testid="stElementContainer"] {
        width:100% !important; max-width:100% !important; align-self:flex-start !important;
        margin-left:0 !important; margin-right:auto !important;
      }
      div[class*="st-key-msg-row-assistant"] [data-testid="stMarkdownContainer"] {
        width:100% !important; max-width:100% !important; margin:0 !important;
        text-align:left !important; justify-content:flex-start !important;
      }
      div[class*="st-key-msg-row-assistant"] p,
      div[class*="st-key-msg-row-assistant"] li { text-align:left !important; }
      .assistant-message-heading { display:flex; align-items:center; gap:9px; width:100%;
        color:#536176; font-size:.82rem; font-weight:650; margin:0 0 .25rem 0; }
      .assistant-mark { width:26px; height:26px; display:inline-flex; align-items:center; justify-content:center;
        border-radius:9px; background:#e8edff; color:#526fe8; font-size:15px; }
      .assistant-time { color:#9aa3b2; font-size:.74rem; font-weight:400; margin-left:4px; }

      /* User: full-width row, with the actual bubble at the far right. */
      div[class*="st-key-msg-row-user"] [data-testid="stVerticalBlock"] {
        width:100% !important; max-width:100% !important; display:flex !important;
        flex-direction:column !important; align-items:flex-end !important;
      }
      div[class*="st-key-msg-row-user"] [data-testid="stElementContainer"] {
        width:100% !important; max-width:100% !important; align-self:flex-end !important;
        margin-left:auto !important; margin-right:0 !important;
      }
      div[class*="st-key-msg-row-user"] [data-testid="stMarkdownContainer"] {
        width:100% !important; display:flex !important; flex-direction:column !important;
        align-items:flex-end !important; text-align:right !important;
      }
      .message-user-bubble { display:block; width:fit-content; max-width:min(82%,780px);
        margin-left:auto; padding:12px 17px; border:1px solid #d7e2ff;
        border-radius:18px 18px 5px 18px; background:#eaf0ff; color:#22304a;
        text-align:left; line-height:1.55; overflow-wrap:anywhere; box-shadow:0 2px 8px rgba(53,87,170,.04); }
      .message-user-time { width:100%; text-align:right; color:#9aa3b2; font-size:.72rem; margin-top:4px; padding-right:4px; }
      [data-testid="stChatInput"] textarea { border-radius:18px; }
      [data-testid="stChatInput"] { border-radius:20px; }
      div.stButton > button, div[data-testid="stDownloadButton"] button { border-radius:12px; font-weight:600; }
      .sidebar-label { color:#7a8496; font-size:.75rem; font-weight:700; text-transform:uppercase; letter-spacing:.08em; }
      .status-dot { display:inline-block; width:8px; height:8px; border-radius:50%; background:#24a06b; margin-right:7px; }
      @media (max-width:700px) {
        .main .block-container { padding:.85rem .75rem 6rem; }
        .brand-title { font-size:1.25rem; }
        .welcome-panel { padding:19px; }
        .message-user-bubble { max-width:92%; }
      }
    </style>
    """,
    unsafe_allow_html=True,
)


# ---------- Sidebar ----------
with st.sidebar:
    st.markdown("<div class='brand-row'><div class='brand-icon'>📚</div><div><b>ASTU Study Companion</b><br><small>Document-aware AI assistant</small></div></div>", unsafe_allow_html=True)
    st.divider()

    if st.button("＋  New chat", type="primary", use_container_width=True):
        new_conversation()
        st.rerun()

    st.markdown("<div class='sidebar-label'>Recent conversations</div>", unsafe_allow_html=True)
    # This history is intentionally scoped to the current Streamlit browser session.
    for conversation_id, conversation in reversed(list(st.session_state.conversations.items())):
        if not conversation["messages"] and conversation_id != st.session_state.active_conversation_id:
            continue
        label = conversation["title"]
        if len(label) > 29:
            label = label[:26] + "…"
        is_active = conversation_id == st.session_state.active_conversation_id
        if st.button(("●  " if is_active else "　 ") + label, key=f"open_{conversation_id}", use_container_width=True):
            st.session_state.active_conversation_id = conversation_id
            st.rerun()

    st.divider()
    st.markdown("<div class='sidebar-label'>Your document library</div>", unsafe_allow_html=True)
    health, health_error = api_request("GET", "/health")
    if health_error:
        st.error("Backend offline")
        st.caption(health_error)
    else:
        st.markdown("<span class='status-dot'></span>Backend connected", unsafe_allow_html=True)
        if not health.get("gemini_answer_generation"):
            st.warning("Gemini is not configured. Add your key to `.env` and restart the backend.")
        else:
            st.caption("Gemini answer generation is enabled")

    uploads = st.file_uploader(
        "Upload study materials",
        type=SUPPORTED_TYPES,
        accept_multiple_files=True,
        help="PDF, DOCX, TXT, MD, CSV, PPTX and XLSX · 25 MB per file by default.",
    )
    if st.button("Upload and index files", use_container_width=True, disabled=not uploads):
        multipart = [
            ("files", (file.name, file.getvalue(), file.type or "application/octet-stream"))
            for file in uploads
        ]
        with st.spinner("Reading files and building the search index…"):
            result, error = api_request("POST", "/documents/upload", files=multipart)
        if error:
            st.error(error)
        else:
            for item in result.get("uploaded", []):
                st.success(f"Indexed {item['file_name']} · {item['chunk_count']} text chunks")
            for item in result.get("failed", []):
                st.error(f"{item['file_name']}: {item['error']}")
            st.rerun()

    documents, docs_error = api_request("GET", "/documents")
    if docs_error:
        st.caption("Connect the backend to manage files.")
    elif not documents:
        st.caption("No documents indexed yet. Upload a file to start asking questions.")
    else:
        st.caption(f"{len(documents)} indexed document(s)")
        for document in documents:
            with st.container(border=True):
                st.markdown(f"**{document['file_name']}**")
                st.caption(f"{document['chunk_count']} chunks · {document['size_bytes'] / 1024:.1f} KB")
                if st.button("Remove document", key=f"remove_{document['file_id']}", use_container_width=True):
                    _, error = api_request("DELETE", f"/documents/{document['file_id']}")
                    if error:
                        st.error(error)
                    else:
                        st.toast("Document and its indexed passages removed.")
                        st.rerun()

    st.divider()
    conversation = current_conversation()
    if conversation["messages"]:
        export_text = ["# ASTU Study Companion conversation", ""]
        for item in conversation["messages"]:
            speaker = "You" if item["role"] == "user" else "ASTU Study Companion"
            export_text.extend([f"## {speaker}", item["content"], ""])
        st.download_button(
            "⇩  Export conversation (.md)",
            data="\n".join(export_text),
            file_name="astu_conversation.md",
            mime="text/markdown",
            use_container_width=True,
        )
        if st.button("Clear this conversation", use_container_width=True):
            conversation["messages"].clear()
            conversation["title"] = "New conversation"
            st.rerun()
    st.caption("Your uploads and vector index stay in this project's local `data/` folder. Chat history is kept for this browser session.")


# ---------- Main chat ----------
st.markdown(
    "<div class='brand-row'><div class='brand-icon'>✦</div><div class='brand-title'>ASTU Study Companion</div></div>"
    "<div class='brand-subtitle'>A helpful study partner for the documents you upload</div>",
    unsafe_allow_html=True,
)

conversation = current_conversation()
messages = conversation["messages"]
if not messages:
    st.markdown(
        "<div class='welcome-panel'><h2>What would you like to explore today?</h2>"
        "<p>Ask naturally. I can search your study materials, explain concepts, and point you to the exact source passages.</p></div>",
        unsafe_allow_html=True,
    )
    st.markdown("**Try one of these**")
    suggestions = [
        "Summarize the main ideas in my document",
        "Explain the most important concepts simply",
        "Find key definitions and their sources",
    ]
    cols = st.columns(len(suggestions))
    for col, suggestion in zip(cols, suggestions):
        with col:
            if st.button(suggestion, key=f"suggest_{suggestion}", use_container_width=True):
                st.session_state.pending_prompt = suggestion
                st.rerun()
else:
    for message_index, message in enumerate(messages):
        render_message(message, message_index)

question = st.chat_input("Message ASTU Study Companion…  (Enter to send · Shift+Enter for a new line)")
if st.session_state.pending_prompt:
    question = st.session_state.pending_prompt
    st.session_state.pending_prompt = None

if question and question.strip():
    question = question.strip()
    now = datetime.now().strftime("%H:%M")
    user_message = {
        "id": uuid.uuid4().hex,
        "role": "user",
        "content": question,
        "created_at": now,
    }
    messages.append(user_message)
    if conversation["title"] == "New conversation":
        conversation["title"] = question[:42] + ("…" if len(question) > 42 else "")

    render_message(user_message, len(messages) - 1)
    prior_history = [
        {"role": item["role"], "content": item["content"]}
        for item in messages[:-1][-8:]
    ]
    with st.spinner("Thinking and checking your documents…"):
        result, error = api_request(
            "POST",
            "/chat",
            json={"question": question, "history": prior_history, "top_k": 5},
        )

    if error:
        answer = f"I couldn't complete that request. {error}"
        sources = []
        answer_mode = "error"
    else:
        answer = result.get("answer", "I wasn't able to create an answer.")
        sources = [source for source in result.get("sources", [])]
        answer_mode = result.get("answer_mode", "gemini")

    assistant_message = {
        "id": uuid.uuid4().hex,
        "role": "assistant",
        "content": answer,
        "sources": sources,
        "answer_mode": answer_mode,
        "created_at": datetime.now().strftime("%H:%M"),
    }
    messages.append(assistant_message)
    render_message(assistant_message, len(messages) - 1)
