"""统一的 OpenAI 兼容 JSON 客户端。"""
import json
import math
import os
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI, APIError, APIConnectionError, APITimeoutError, APIStatusError

load_dotenv(Path(__file__).with_name(".env"))


class AssistantError(Exception):
    """可直接展示给用户的错误。"""


class ModelClient:
    """按供应商分别选择密钥、模型和地址。"""

    def __init__(self):
        """检查配置，限制超时并启用 SDK 瞬时错误重试。"""
        provider = os.getenv("MODEL_PROVIDER", "deepseek").strip().upper()
        defaults = {"DEEPSEEK": ("https://api.deepseek.com", "deepseek-flash"),
                    "OPENAI": ("https://api.openai.com/v1", "gpt-4o-mini")}
        if provider not in defaults:
            raise AssistantError("MODEL_PROVIDER 请选择 deepseek 或 openai。")
        url, model = defaults[provider]
        key = os.getenv(provider + "_API_KEY", "").strip()
        if not key:
            raise AssistantError(f"请在 .env 设置 {provider}_API_KEY 并重启。")
        try:
            timeout = float(os.getenv("API_TIMEOUT", "90"))
            if timeout <= 0 or not math.isfinite(timeout):
                raise ValueError
        except ValueError as exc:
            raise AssistantError("API_TIMEOUT 必须为正数（秒）。") from exc
        self.model = os.getenv(provider + "_MODEL") or model
        base = os.getenv("BASE_URL") or os.getenv(provider + "_BASE_URL") or url
        try:
            self.api = OpenAI(api_key=key, base_url=base, timeout=timeout, max_retries=2)
        except Exception as exc:
            raise AssistantError("模型客户端初始化失败，请检查地址及代理。") from exc

    def ask(self, prompt, payload):
        """将材料作为不可信 JSON 传入，拒绝空响应和截断的 JSON。"""
        try:
            response = self.api.chat.completions.create(
                model=self.model, response_format={"type": "json_object"},
                messages=[{"role": "system", "content": prompt},
                          {"role": "user", "content": json.dumps(payload, ensure_ascii=False)}])
            choice = response.choices[0]
            if choice.finish_reason == "length":
                raise AssistantError("模型输出被截断，请缩小任务范围。")
            data = json.loads(choice.message.content)
            if not isinstance(data, dict):
                raise ValueError
            return data
        except APITimeoutError as exc:
            raise AssistantError("模型请求超时，请重试或增大 API_TIMEOUT。") from exc
        except APIConnectionError as exc:
            raise AssistantError("无法连接模型，请检查网络和 BASE_URL。") from exc
        except APIStatusError as exc:
            hints = {401: "检查 API 密钥", 402: "检查账户余额", 429: "请稍后重试"}
            raise AssistantError(f"模型 HTTP {exc.status_code}，" +
                                 hints.get(exc.status_code, "检查模型名、地址与服务状态")) from exc
        except (APIError, ValueError, TypeError, AttributeError, IndexError) as exc:
            raise AssistantError("模型未返回有效 JSON，请检查模型配置并重试。") from exc
