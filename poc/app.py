"""Chat screen with a live view of what each component did. Run: streamlit run app.py"""
import uuid

import streamlit as st

from rawaj import config, db, ingestion
from rawaj.assistant import Assistant
from rawaj.embedding import EmbeddingService
from rawaj.llm_gateway import LLMGateway, ModelUnavailable
from rawaj.search import Search

st.set_page_config(page_title="Rawaj assistant", layout="wide")


@st.cache_resource(show_spinner="Loading the embedding model and the index (first run downloads about 220 MB)")
def build():
    embedder = EmbeddingService()
    stats = ingestion.run(embedder)
    return Assistant(LLMGateway(), Search(embedder)), stats


try:
    assistant, stats = build()
except ModelUnavailable as err:
    st.error(str(err))
    st.stop()

if "chat" not in st.session_state:
    st.session_state.update(chat=str(uuid.uuid4()), log=[])


def new_chat():
    st.session_state.update(chat=str(uuid.uuid4()), log=[])


with st.sidebar:
    st.header("Demo controls")
    people = {"Sara (C-1001)": "C-1001", "Omar (C-1002)": "C-1002"}
    customer = people[st.selectbox("Logged-in customer", list(people), on_change=new_chat)]
    st.button("New chat", on_click=new_chat)
    st.subheader("Simulate an outage")
    assistant.gateway.simulate_answer_outage = st.toggle("Answer model down")
    assistant.gateway.simulate_full_outage = st.toggle("All models down")
    assistant.search.simulate_outage = st.toggle("Vector search down")
    st.caption(f"Index: {stats['total']} items, {stats['embedded']} embedded at start. "
               f"Answers: {config.ANSWER_MODEL}. Gate: {config.GATE_MODEL}. All data is fictional.")

st.title("Rawaj customer assistant")
chat, inside = st.columns([3, 2], gap="large")

with chat:
    box = st.container(height=520)
    message = st.chat_input("Ask about a policy, an order, or a scent")
    if message:
        with st.spinner("Working"):
            reply = assistant.reply(st.session_state.chat, customer, message)
        st.session_state.log.append((message, reply))
    with box:
        if not st.session_state.log:
            st.info("Try: Can I return a perfume I opened?  ·  Where is my order?  ·  "
                    "Something woody under 300 SAR, no musk")
        for question, reply in st.session_state.log:
            st.chat_message("user").write(question)
            st.chat_message("assistant").write(reply.text)

with inside:
    trace, card, inbox, saved = st.tabs(["What happened", "Preference card", "Agent inbox", "Saved turns"])
    last = st.session_state.log[-1][1] if st.session_state.log else None
    with trace:
        if last:
            a, b, c = st.columns(3)
            a.metric("Route", last.route)
            b.metric("Time", f"{last.ms / 1000:.1f} s")
            c.metric("Tokens", f"{last.tokens:,}")
            for i, (name, note) in enumerate(last.steps, 1):
                st.markdown(f"**{i}. {name}**")
                st.text(note)
            st.markdown("**Sources behind this reply** (saved with the turn, not shown to the customer)")
            st.text(", ".join(last.sources) or "none: fixed reply or handoff")
            if last.results:
                with st.expander("Retrieved sources"):
                    for r in last.results:
                        st.markdown(f"**{r['id']}** · {r['title']} (v{r['version']})")
                        st.caption(r["body"])
        else:
            st.caption("Each step of the last reply appears here.")
    with card:
        st.json(last.card if last else {})
    with inbox:
        with db.connect() as con:
            rows = con.execute("SELECT * FROM handoffs ORDER BY id DESC LIMIT 10").fetchall()
        for row in rows:
            st.markdown(f"**#{row['id']} · {row['customer_id']}** · {row['reason']}")
            st.text(row["summary"])
        if not rows:
            st.caption("No handoffs yet.")
    with saved:
        with db.connect() as con:
            rows = con.execute("SELECT n, route, sources, user, assistant FROM turns WHERE conversation_id=? ORDER BY n DESC",
                               (st.session_state.chat,)).fetchall()
        if rows:
            st.dataframe([dict(r) for r in rows], hide_index=True)
        else:
            st.caption("Each turn of this chat is saved here, with its sources.")
