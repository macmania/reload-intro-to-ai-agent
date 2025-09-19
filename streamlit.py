import streamlit as st
import uuid
from agent import build_graph
from langchain_core.runnables import RunnableConfig

st.set_page_config(page_title="Energy Chat", page_icon="⚡")

st.write(
    "Streamlit loves LLMs! 🤖 "
    "[Build your own chat app](https://docs.streamlit.io/develop/tutorials/llms/build-conversational-apps)."
)

# ---------- session state ----------
if "messages" not in st.session_state:
    st.session_state.messages = [{"role": "assistant", "content": "Let's start chatting! 👇"}]
if "thread_id" not in st.session_state:
    st.session_state.thread_id = str(uuid.uuid4())

# ---------- cache the graph (avoids rebuild every run) ----------
@st.cache_resource
def _get_graph():
    return build_graph()

agent_graph = _get_graph()

# ---------- render history ----------
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

if prompt := st.chat_input("Ask me anything about your energy usage?"):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        assistant_placeholder = st.empty()
        status_placeholder = st.empty()

        full_response = ""
        config = {"thread_id": st.session_state.thread_id}
        initial_state = {"messages": [("user", prompt)], "user_input": prompt}

        try:
            for mode, chunk in agent_graph.stream(
                initial_state,
                RunnableConfig(configurable=config),
                stream_mode=["custom", "updates"],
            ):
                if mode == "custom":
                    msg = chunk.get("message")
                    if msg:
                        # replace-style status updates
                        status_placeholder.markdown(msg)
                elif mode == "updates" and chunk.get("chatbot"):
                    latest = chunk["chatbot"]["messages"][-1].content or ""
                    if latest != full_response:
                        full_response = latest
                        assistant_placeholder.markdown(full_response)
        finally:
            # clear the “Thinking…” (or any status) once streaming ends
            status_placeholder.empty()

    # persist final assistant text only (no status text is saved)
    st.session_state.messages.append({"role": "assistant", "content": full_response})