import streamlit as st

from demo_agent import run_agent_turn
from session_store import (
    add_message,
    create_session,
    delete_session,
    get_messages,
    initialize,
    list_sessions,
    rename_session,
)

st.set_page_config(page_title="Agent Studio", page_icon="🤖", layout="wide")
initialize()

if "active_session" not in st.session_state:
    sessions = list_sessions()
    st.session_state.active_session = sessions[0]["id"] if sessions else create_session()

st.title("🤖 Agent Studio")
st.caption("本地 AI Agent · 对话自动保存在当前 Mac")

with st.sidebar:
    st.subheader("会话")
    if st.button("＋ 新建会话", use_container_width=True):
        st.session_state.active_session = create_session()
        st.session_state.pop("confirm_delete", None)
        st.rerun()

    sessions = list_sessions()
    for session in sessions:
        if st.button(
            session["title"] or "新会话",
            key=f"open-{session['id']}",
            use_container_width=True,
            type="primary" if session["id"] == st.session_state.active_session else "secondary",
        ):
            st.session_state.active_session = session["id"]
            st.session_state.pop("confirm_delete", None)
            st.rerun()

    current = next((s for s in sessions if s["id"] == st.session_state.active_session), None)
    if current is None:
        st.session_state.active_session = create_session()
        st.rerun()

    with st.expander("管理当前会话"):
        with st.form("rename-session"):
            new_title = st.text_input("会话名称", value=current["title"])
            if st.form_submit_button("重命名", use_container_width=True):
                rename_session(current["id"], new_title)
                st.rerun()
        if st.button("删除当前会话", use_container_width=True):
            st.session_state.confirm_delete = True
        if st.session_state.get("confirm_delete"):
            st.warning("删除后，该会话的本地对话记录也会清除。")
            yes, no = st.columns(2)
            if yes.button("确认删除", type="primary", use_container_width=True):
                delete_session(current["id"])
                st.session_state.pop("confirm_delete", None)
                remaining = list_sessions()
                st.session_state.active_session = remaining[0]["id"] if remaining else create_session()
                st.rerun()
            if no.button("取消", use_container_width=True):
                st.session_state.pop("confirm_delete", None)
                st.rerun()

current = next(s for s in list_sessions() if s["id"] == st.session_state.active_session)
st.subheader(current["title"])
messages = get_messages(current["id"])

for message in messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

prompt = st.chat_input("输入你希望 Agent 完成的任务…")
if prompt:
    if not messages:
        title = prompt.strip().replace("\n", " ")[:24]
        rename_session(current["id"], title or "新会话")
    add_message(current["id"], "user", prompt)
    messages = get_messages(current["id"])
    with st.chat_message("user"):
        st.markdown(prompt)
    with st.chat_message("assistant"):
        with st.spinner("Agent 正在思考并调用工具…"):
            try:
                answer, events = run_agent_turn(messages)
                for event in events:
                    st.caption(event)
                st.markdown(answer)
                add_message(current["id"], "assistant", answer)
            except Exception as exc:
                st.error(f"Agent 调用失败：{exc}")
