import streamlit as st

from session_store import initialize

st.set_page_config(page_title="Agent Studio", page_icon="🤖", layout="wide")
initialize()

page = st.navigation(
    [
        st.Page(
            "app_pages/chat.py",
            title="对话",
            icon=":material/chat:",
            help="与本地 Agent 对话，查看和管理已保存的会话。",
        ),
        st.Page(
            "app_pages/model_settings.py",
            title="模型配置",
            icon=":material/settings:",
            help="配置模型服务地址、模型名称和 API Key，保存后用于后续对话。",
        ),
    ],
    position="top",
)
page.run()
