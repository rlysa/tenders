from openai import OpenAI
import time
import json
from urllib.parse import urlsplit, urlunsplit

from config import AI_MODEL, MAX_PAGE_TEXT_CHARS, MAX_DOC_TEXT_CHARS
from transform.utils import _safe_json_loads, _clip, _is_internal_kontur_url
from db.db_extract import get_services_categories, get_services_description
from db.db_load import add_record_llm_use
from .prompts import *


def llm_json(client: OpenAI, prompt: str, temp_id, max_retries: int = 2): # ответит ИИ строго JSON.
    last_err = None
    for attempt in range(max_retries + 1):
        try:
            resp = client.chat.completions.create(
                model=AI_MODEL,
                messages=[
                    {"role": "system", "content": "Отвечай строго валидным JSON без markdown и без пояснений."},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.2,
            )
            content = resp.choices[0].message.content or ""
            parsed = _safe_json_loads(content)
            add_record_llm_use(temp_id, resp.usage)
            return parsed
        except Exception as e:
            last_err = e
            time.sleep(0.6)
    raise RuntimeError(f"LLM JSON parse failed: {last_err}")


def llm_text(client: OpenAI, prompt: str, temp_id, max_retries: int = 2) -> str: # Ответ ИИ - короткий текст (2–4 абзаца)
    last_err = None
    for attempt in range(max_retries + 1):
        try:
            resp = client.chat.completions.create(
                model=AI_MODEL,
                messages=[
                    {"role": "system", "content": "Пиши по-русски, кратко, 2–4 абзаца обычным текстом."},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.3,
            )
            out = (resp.choices[0].message.content or "").strip()
            add_record_llm_use(temp_id, resp.usage)
            return out
        except Exception as e:
            last_err = e
            time.sleep(0.6)
    raise RuntimeError(f"LLM text failed: {last_err}")


def llm_pick_files_in_archive(client: OpenAI, filenames: list[str], temp_id, limit: int = 2) -> list[str]:  # Выбор 1–2 самых похожих на ТЗ файлов (и только PDF/DOCX)
    prompt = prompt_choose_files.replace('//Заменить1//', f'{limit}').replace('//Заменить2//', f'{json.dumps(filenames[:120], ensure_ascii=False)}')
    data = llm_json(client, prompt, temp_id)
    chosen = data.get("chosen", [])
    out, seen = [], set()
    for x in chosen:
        if isinstance(x, str):
            x = x.strip()
            if x and x.lower().endswith((".pdf", ".docx")) and x not in seen:
                out.append(x)
                seen.add(x)
    return out[:limit]


def extract_tender_fields_with_llm(client: OpenAI, tender_url: str, tender_text: str, temp_id) -> dict: # Получение нужных полей из карточки: название, заказчика, цену, объекты закупки
    tender_text = str(_clip(tender_text, MAX_PAGE_TEXT_CHARS))
    prompt = prompt_get_info_from_card.replace('//Заменить1//', str(tender_url)).replace('//Заменить2//', tender_text)
    return llm_json(client, prompt, temp_id)


def pick_documentation_links_with_llm(client: OpenAI, tender_url: str, tender_text: str, links: list[dict], temp_id) -> list[str]: # Выбор ссылок на документацию из списка ссылок карточк
    tender_text = _clip(tender_text, 6000)
    prompt = prompt_get_doc_links.replace('//Заменить1//', str(tender_url)).replace('//Заменить2//', str(tender_text)).replace('//Заменить3//', json.dumps(links[:160], ensure_ascii=False))
    data = llm_json(client, prompt, temp_id)
    urls = data.get("doc_urls", [])
    if urls == ["external"] or urls == "external":
        return ["external"]
    out, seen = [], set()
    for u in urls:
        if isinstance(u, str):
            u = u.strip()
            if u and u not in seen:
                out.append(u)
                seen.add(u)
    return out[:2]


def summarize_doc_with_llm(client: OpenAI, tender_title: str, doc_text: str, temp_id) -> str: # Короткое резюме по документации: что надо сделать/поставить, какие требования, что может быть стоп-фактором
    doc_text = _clip(doc_text, MAX_DOC_TEXT_CHARS)
    prompt = prompt_summarize_doc.replace('//Заменить1//', tender_title).replace('//Заменить2//', doc_text)
    return llm_text(client, prompt, temp_id)


def check_tender_relevance_with_llm(client: OpenAI, tender_data: dict, temp_id) -> dict: # Определение релевантности карточки
    tender_description = f"Название: {tender_data.get('title', '')}\n"
    if tender_data.get('purchase_objects'):
        tender_description += f"Объекты закупки: {', '.join(tender_data['purchase_objects'])}\n"
    if tender_data.get('summary'):
        tender_description += f"Краткое описание ТЗ: {tender_data['summary']}\n"
    services_list = get_services_categories()
    prompt = prompt_determine_relevance.replace('//Заменить1//', services_list).replace('//Заменить2//', tender_description)
    return llm_json(client, prompt, temp_id)


def get_relevant_service_with_llm(client: OpenAI, tender_data: dict, category_ids, temp_id) -> dict: # Определение релевантной услуги карточки
    tender_description = f"Название: {tender_data.get('title', '')}\n"
    if tender_data.get('purchase_objects'):
        tender_description += f"Объекты закупки: {', '.join(tender_data['purchase_objects'])}\n"
    if tender_data.get('summary'):
        tender_description += f"Краткое описание ТЗ: {tender_data['summary']}\n"
    services_list = get_services_description(category_ids)
    prompt = prompt_determine_relevance.replace('//Заменить1//', services_list).replace('//Заменить2//', tender_description)
    return llm_json(client, prompt, temp_id)


def pick_link_tenders(client: "OpenAI", links: list[dict], temp_id) -> list[str]: # выбирает ссылки карточки тендеров.
    FORBIDDEN_FIRST_SEGMENTS = {
        "grid",
        "registration",
        "login",
        "activation",
        "favorites",
        "analysis",
        "carousel",
        "site",
        "price",
        "emailverification",
        "subscriptionsettings",
        "procedures",
    }

    def normalize_soft(u: str) -> str | None:
        u = (u or "").strip()
        if not u:
            return None

        try:
            s = urlsplit(u)
        except Exception:
            return None

        if not (s.scheme in ("http", "https") and s.netloc):
            return None
        if not _is_internal_kontur_url(u):
            return None
        path = (s.path or "").strip()
        if not path or path == "/":
            return None

        first_seg = path.lstrip("/").split("/", 1)[0].lower()
        if first_seg in FORBIDDEN_FIRST_SEGMENTS:
            return None

        low = u.lower()
        if "grid/templates" in low or "templates=" in low:
            return None

        return urlunsplit((s.scheme if s.scheme else "https", s.netloc, s.path, "", ""))

    def looks_like_tender_hint(u: str) -> bool:
        if not u:
            return False
        if not _is_internal_kontur_url(u):
            return False
        low = u.lower()
        if "grid/templates" in low or "templates=" in low:
            return False
        try:
            s = urlsplit(u)
            first_seg = (s.path or "").lstrip("/").split("/", 1)[0].lower()
        except Exception:
            return False
        if first_seg in FORBIDDEN_FIRST_SEGMENTS:
            return False
        return True

    limited = links
    items_for_llm = [
        {
            "i": i,
            "text": (x.get("text") or "").strip(),
            "href": (x.get("href") or "").strip(),
            "hint": bool(looks_like_tender_hint((x.get("href") or "").strip())),
        }
        for i, x in enumerate(limited)
    ]

    def select_with_llm(previous_bad: list[dict] | None = None) -> list[int]:
        bad_block = ""
        if previous_bad:
            bad_block = (
                "\n\nРанее ты выбрал элементы, которые НЕ являются карточками и их нельзя выбирать:\n"
                + json.dumps(previous_bad, ensure_ascii=False)
                + "\nВыбери ДРУГИЕ индексы."
            )

        prompt = prompt_get_links.replace('//Заменить1//', bad_block).replace('//Заменить2//', json.dumps(items_for_llm, ensure_ascii=False))
        data = llm_json(client, prompt, temp_id)
        idxs = data.get("indexes", [])
        out = []
        for v in idxs:
            if isinstance(v, int) and 0 <= v < len(limited):
                out.append(v)
        return out

    def materialize_and_filter(idxs: list[int]) -> tuple[list[str], list[dict]]:
        out: list[str] = []
        seen: set[str] = set()
        bad: list[dict] = []

        for i in idxs:
            raw = (limited[i].get("href") or "").strip()
            norm = normalize_soft(raw)

            if not norm:
                bad.append({"i": i, "href": raw, "reason": "not_a_tender_card_or_navigation"})
                continue
            if norm in seen:
                continue
            out.append(norm)
            seen.add(norm)

        return out, bad

    idxs1 = select_with_llm(previous_bad=None)
    urls1, bad1 = materialize_and_filter(idxs1)

    return urls1
