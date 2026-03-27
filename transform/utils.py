import re
import json
from urllib.parse import urlparse


def _safe_json_loads(text: str): # чистый JSON из ответа ИИ
    text = (text or "").strip()
    m = re.search(r"```(?:json)?\s*(\{.*?\}|\[.*?\])\s*```", text, re.S)
    if m:
        text = m.group(1).strip()

    if not (text.startswith("{") or text.startswith("[")):
        m2 = re.search(r"(\{.*\}|\[.*?\])", text, re.S)
        if m2:
            text = m2.group(1).strip()

    return json.loads(text)


def _clip(s: str, n: int) -> str: # Ограничивает длинный текст до n символов
    s = s or ""
    return s[:n]


def _is_internal_kontur_url(url: str) -> bool: # Проверяет, что ссылка ведёт именно на домен zakupki.kontur.ru.
    ALLOWED_INTERNAL_HOST_SUFFIXES = (
        "zakupki.kontur.ru",
        "api.kontur.ru",
    )

    try:
        p = urlparse(url)
        host = (p.hostname or "").lower()  # hostname = без порта
        return any(host == s or host.endswith("." + s) for s in ALLOWED_INTERNAL_HOST_SUFFIXES)
    except Exception:
        return False


def _host_allowed_for_auth(url: str) -> bool: # Проверяет, что текущий домен относится к Контур-авторизации (whitelist).
    ALLOWED_AUTH_HOST_SUFFIXES = (
        "zakupki.kontur.ru",
        "auth.kontur.ru",
    )

    try:
        host = (urlparse(url).netloc or "").lower()
        return any(host == s or host.endswith("." + s) for s in ALLOWED_AUTH_HOST_SUFFIXES)
    except Exception:
        return False
