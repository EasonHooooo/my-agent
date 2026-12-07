# my-agent

个人 AI Agent 原型，使用 Streamlit 构建网页界面。

## 运行

```bash
uv sync
uv run streamlit run app.py
```

启动后打开“模型配置”页面，填写模型名称、可选的 OpenAI 兼容 API Base URL 和 API Key。配置会保存在项目根目录的 `.env` 文件中，聊天请求会使用最新保存的设置。
