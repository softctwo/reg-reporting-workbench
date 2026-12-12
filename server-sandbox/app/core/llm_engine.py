from __future__ import annotations

import json
from typing import Any, Callable, Dict, List, Optional
import httpx


class DualModeLlmEngine:
    """Supports built-in deterministic domain reasoning + OpenAI-compatible multi-turn Tool Calling."""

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

    def run_tool_calling_loop(
        self,
        system_prompt: str,
        user_goal: str,
        tool_schemas: List[Dict[str, Any]],
        tool_executor: Callable[[str, Dict[str, Any]], Dict[str, Any]],
        max_turns: int = 3,
    ) -> Optional[Dict[str, Any]]:
        """Executes a real OpenAI-compatible multi-turn Function Calling loop when configured."""
        if self.mode != "openai_compatible" or not self.api_key or not tool_schemas:
            return None

        messages: List[Dict[str, Any]] = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_goal},
        ]
        trace: List[Dict[str, Any]] = []
        try:
            with httpx.Client(timeout=25.0) as client:
                for _ in range(max_turns):
                    resp = client.post(
                        f"{self.base_url}/chat/completions",
                        headers={
                            "Authorization": f"Bearer {self.api_key}",
                            "Content-Type": "application/json",
                        },
                        json={
                            "model": self.model,
                            "temperature": 0.1,
                            "messages": messages,
                            "tools": tool_schemas,
                            "tool_choice": "auto",
                        },
                    )
                    resp.raise_for_status()
                    msg = resp.json()["choices"][0]["message"]
                    messages.append(msg)
                    tool_calls = msg.get("tool_calls") or []
                    if not tool_calls:
                        return {"content": msg.get("content", ""), "trace": trace}

                    for tc in tool_calls:
                        fn_name = tc["function"]["name"]
                        fn_args = json.loads(tc["function"].get("arguments") or "{}")
                        obs = tool_executor(fn_name, fn_args)
                        trace.append({"tool": fn_name, "args": fn_args, "observation": obs})
                        messages.append(
                            {
                                "role": "tool",
                                "tool_call_id": tc["id"],
                                "content": json.dumps(obs, ensure_ascii=False)[:3000],
                            }
                        )
            return {"content": messages[-1].get("content", ""), "trace": trace}
        except Exception:
            return None

