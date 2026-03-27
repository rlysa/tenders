from openai import OpenAI
import requests

from config import PROJECT_ROOT
from db.db_transform import set_doc_site, set_doc_name
from .text_from_docs import *
from services.kontur import ensure_logged_in
from services.kontur import extract_text_from_html


def detect_kind(url: str, content_type: str) -> str: # Определение типа файла: PDF, DOCX, ZIP, RAR или “неизвестно”
    u = (url or "").lower()
    ct = (content_type or "").lower()

    if "application/pdf" in ct:
        return "pdf"
    if "application/zip" in ct or "application/x-zip-compressed" in ct:
        return "zip"
    if "application/vnd.openxmlformats-officedocument.wordprocessingml.document" in ct:
        return "docx"
    if "application/x-rar-compressed" in ct or "application/vnd.rar" in ct:
        return "rar"
    if u.endswith(".pdf"):
        return "pdf"
    if u.endswith(".docx"):
        return "docx"
    if u.endswith(".zip"):
        return "zip"
    if u.endswith(".rar"):
        return "rar"
    return "unknown"


async def download_doc(page, k_login, k_password, doc_urls, timeout: int = 40): # Скачивание документа (с авторизацией через cookies), определение типа
    for d_id, url in doc_urls:
        await ensure_logged_in(page, k_login, k_password)

        async with page.expect_download() as download_info:
            await page.evaluate(f'''() => {{window.location.href = "{url}";}}''')

        download = await download_info.value
        suggested_filename = download.suggested_filename or "unknown_file"
        kind = detect_kind(suggested_filename, None)
        if kind in ("pdf", "docx", "zip", "rar"):
            suffix = "." + kind
            with tempfile.NamedTemporaryFile(delete=False, suffix=suffix, dir=str(PERSIST_TMP_DIR)) as f:
                await download.save_as(f.name)
            set_doc_name(d_id, f.name, kind)
        else:
            set_doc_name(d_id, None, 'unknown')
        # РАСПАКОВКА АРХИВА И СКАЧИВАНИЕ ДОКОВ ПО ОТДЕЛЬНОСТИ С ОБРАБОТКОЙ (КАКИЕ ИЗ ФАЙЛОВ БРАТЬ)


def extract_doc_text(file_path): # извлечение текста
    if file_path.endswith(".pdf"):
        return extract_text_from_pdf(file_path)
    if file_path.endswith(".docx"):
        return extract_text_from_docx(file_path)
    return ""
# ДОБАВИТЬ ОБРАБОТКУ DOC ИЗ TENDERS_T
