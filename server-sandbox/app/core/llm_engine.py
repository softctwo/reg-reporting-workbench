from __future__ import annotations

import json
from typing import Any, Dict, Optional
import httpx


class DualModeLlmEngine:
    """Supports built-in deterministic domain reasoning + optional real OpenAI-compatible LLM enhancement."""

    def __init__(self) -> None:
        self.mode: str = "builtin_domain"  # builtin_domain | openai_compatible
        self.base_url: str = "https://api.openai.com/v1"
        self.api_key: str = ""
        self.model: str = "gpt-4o-mini"

    def configure(
        self,
        mode: str,
        base_url: Optional[str] = None,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
    ) -> Dict[str, Any]:
        if mode not in ("builtin_domain", "openai_compatible"):
            raise ValueError(f"Unsupported LLM mode: {mode}")
        self.mode = mode
        if base_url:
            self.base_url = base_url.rstrip("/")
        if api_key is not None:
            self.api_key = api_key
        if model:
            self.model = model
        return self.get_status()

    def get_status(self) -> Dict[str, Any]:
        return {
            "mode": self.mode,
            "base_url": self.base_url,
            "model": self.model,
            "has_api_key": bool(self.api_key),
        }

    def synthesize_conclusion(
        self,
        system_prompt: str,
        user_goal: str,
        sandbox_observation: Dict[str, Any],
        fallback_summary: str,
    ) -> str:
        if self.mode != "openai_compatible" or not self.api_key:
            return fallback_summary
        try:
            obs_text = json.dumps(sandbox_observation, ensure_ascii=False)[:4000]
            with httpx.Client(timeout=20.0) as client:
                resp = client.post(
                    f"{self.base_url}/chat/completions",
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": self.model,
                        "temperature": 0.2,
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {
                                "role": "user",
                                "content": (
                                    f"任务目标：{user_goal}\n\n"
                                    f"服务端沙箱真实执行观测结果：\n{obs_text}\n\n"
                                    "请基于上述真实沙箱结果，用简洁专业的中文给出监管报送实施结论与下一步行动建议。"
                                ),
                            },
                        ],
                    },
                )
                resp.raise_for_status()
                data = resp.json()
                content = data["choices"][0]["message"]["content"]
                return content.strip() or fallback_summary
        except Exception:
            return f"{fallback_summary}\n\n（注：外部 LLM 接口调用超时或鉴权失败，已自动降级为内置高保真领域推演结论）"
