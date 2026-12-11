"""Isoquant (OpenAI-compatible) client used to mark student work.

Site config:
    bench --site <site> set-config isoquant_api_key <key>
    bench --site <site> set-config isoquant_model <model>      # optional
"""

import frappe
import requests

BASE_URL = "https://api.isoquant.ai/v1"
MODEL = "deepseek-v4.1-flash-1017-fast"
TIMEOUT_S = 150


class AIError(Exception):
    pass


def complete(system: str, user: str, max_tokens: int = 12000) -> str:
    key = frappe.conf.get("isoquant_api_key")
    if not key:
        raise AIError("isoquant_api_key is not set in the site config")
    body = {
        "model": frappe.conf.get("isoquant_model") or MODEL,
        "temperature": 0,
        "max_tokens": max_tokens,  # reasoning and answer share it
        "reasoning_effort": "low",
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
    }
    try:
        r = requests.post(
            (frappe.conf.get("isoquant_base_url") or BASE_URL).rstrip("/") + "/chat/completions",
            headers={"Authorization": f"Bearer {key}"}, json=body, timeout=TIMEOUT_S,
        )
    except requests.RequestException as exc:
        raise AIError("could not reach Isoquant") from exc
    if r.status_code >= 400:
        raise AIError(f"Isoquant returned HTTP {r.status_code}: {r.text[:300]}")
    content = ((r.json().get("choices") or [{}])[0].get("message") or {}).get("content")
    if not content:
        raise AIError("Isoquant returned an empty answer")
    return content
