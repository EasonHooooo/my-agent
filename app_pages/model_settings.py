import streamlit as st

from model_config import get_model_config, save_model_config

settings = get_model_config()

st.title("模型配置", icon=":material/settings:")
st.caption("设置对话使用的模型服务。保存后，后续请求会立即使用新配置。")

if settings["api_key"]:
    st.success("API Key 已配置。密钥不会显示在页面中。")
else:
    st.info("尚未配置 API Key。保存密钥后才能调用模型。")

with st.form("model-settings"):
    model_name = st.text_input(
        "模型名称",
        value=settings["model_name"],
        help="填写模型服务商支持的模型 ID，例如 qwen-plus。",
    )
    base_url = st.text_input(
        "API Base URL",
        value=settings["base_url"],
        placeholder="留空时使用 OpenAI 默认接口地址",
        help="使用 OpenAI 兼容接口时，填写服务商提供的 Base URL。",
    )
    api_key = st.text_input(
        "API Key",
        value="",
        type="password",
        placeholder=(
            "留空以保留当前密钥"
            if settings["api_key"]
            else "输入服务商提供的 API Key"
        ),
        help="新输入的密钥会保存在项目根目录的 .env 文件中。",
    )
    clear_api_key = st.checkbox("清除已保存的 API Key")
    submitted = st.form_submit_button("保存配置", type="primary")

if submitted:
    if not model_name.strip():
        st.error("模型名称不能为空。")
    else:
        try:
            save_model_config(
                model_name=model_name,
                base_url=base_url,
                api_key=api_key,
                clear_api_key=clear_api_key,
            )
        except OSError as exc:
            st.error(f"保存配置失败：{exc}")
        else:
            st.success("配置已保存，后续对话将使用新设置。")

st.caption("本地 .env 文件已加入 Git 忽略规则，不会随代码提交。")
