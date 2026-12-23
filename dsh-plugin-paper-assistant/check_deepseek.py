"""使用项目客户端测试一次真实的 DeepSeek JSON 调用。"""
import os
from model_client import AssistantError, ModelClient


def check():
    """只发送固定测试消息，不读取 PDF 或打印密钥。"""
    if os.getenv("MODEL_PROVIDER", "deepseek").strip().lower() != "deepseek":
        raise AssistantError("请先在 .env 中设置 MODEL_PROVIDER=deepseek。")
    client = ModelClient()
    if str(client.api.base_url).rstrip("/") != "https://api.deepseek.com":
        raise AssistantError("检测到非官方地址，已取消测试。请检查 BASE_URL 和 DEEPSEEK_BASE_URL。")
    client.api = client.api.with_options(max_retries=0)
    result = client.ask('只返回 JSON 对象 {"status":"ok"}。', {"message": "连接测试"})
    if result.get("status") != "ok":
        raise AssistantError("已收到模型回复，但内容与预期不符。")
    print("连接成功，DeepSeek 已返回预期结果。")


if __name__ == "__main__":
    try:
        check()
    except AssistantError as exc:
        print(exc)
        raise SystemExit(1)
