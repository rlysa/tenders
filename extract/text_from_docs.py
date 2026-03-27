import fitz  # pymupdf
from docx import Document
import tempfile
import zipfile
import os
from openai import OpenAI

from config import PDF_FIRST_PAGES, DOCX_MAX_PARAGRAPHS, PERSIST_TMP_DIR
from services.llm_module import llm_pick_files_in_archive


def extract_text_from_pdf(path: str) -> str: # Текст из pdf
    doc = fitz.open(path)
    out = []
    for i in range(min(PDF_FIRST_PAGES, doc.page_count)):
        out.append(doc.load_page(i).get_text("text"))
    doc.close()
    text = "\n".join(out).strip()
    return text


def extract_text_from_docx(path: str) -> str: # Текст из docx
    d = Document(path)
    parts = []
    for p in d.paragraphs[:DOCX_MAX_PARAGRAPHS]:
        t = (p.text or "").strip()
        if t:
            parts.append(t)
    text = "\n".join(parts).strip()
    return text


def extract_from_zip_and_read(client: OpenAI, archive_path: str, meta: dict, temp_id): # Распаковка ZIP с поиском PDF/DOCX, выбор файлов с ТЗ через ИИ, извлечение текста
    tmpdir = tempfile.mkdtemp(prefix="zipdocs-", dir=str(PERSIST_TMP_DIR))
    extracted = []

    try:
        with zipfile.ZipFile(archive_path, "r") as z:
            z.extractall(tmpdir)
            extracted = z.namelist()
    except Exception as e:
        meta["skipped"] = True
        meta["reason"] = f"ZIP не удалось распаковать: {e}"
        return "", meta

    # оставляем только pdf/docx
    filtered = [x for x in extracted if x.lower().endswith((".pdf", ".docx"))]
    meta["archive"]["extracted_files"] = filtered[:200]
    if not filtered:
        meta["skipped"] = True
        meta["reason"] = "В ZIP нет PDF/DOCX (читаем только их)"
        return "", meta

    chosen = llm_pick_files_in_archive(client, filtered, temp_id, limit=2)
    meta["archive"]["chosen_files"] = chosen

    texts = []
    for name in chosen:
        path = os.path.join(tmpdir, name)
        if not os.path.exists(path):
            candidates = []
            for root, _, files in os.walk(tmpdir):
                for fn in files:
                    rel = os.path.relpath(os.path.join(root, fn), tmpdir)
                    if rel == name or rel.replace("\\", "/") == name:
                        candidates.append(os.path.join(root, fn))
            if candidates:
                path = candidates[0]

        try:
            if name.lower().endswith(".pdf"):
                texts.append(extract_text_from_pdf(path))
            elif name.lower().endswith(".docx"):
                texts.append(extract_text_from_docx(path))
        except Exception as e:
            pass

    combined = "\n\n".join([t for t in texts if t.strip()]).strip()
    return combined, meta


def extract_from_rar_and_read(client: OpenAI, archive_path: str, meta: dict, temp_id): # То же самое, что в ZIP но для RAR
    # RAR требует rarfile + доступный unrar/bsdtar
    try:
        import rarfile
    except Exception:
        meta["skipped"] = True
        meta["reason"] = "RAR пропущен: не установлен пакет rarfile (pip install rarfile)"
        return "", meta

    tmpdir = tempfile.mkdtemp(prefix="rardocs-", dir=str(PERSIST_TMP_DIR))

    try:
        rf = rarfile.RarFile(archive_path)
        rf.extractall(tmpdir)
        extracted = rf.namelist()
        rf.close()
    except Exception as e:
        meta["skipped"] = True
        meta["reason"] = f"RAR не удалось распаковать (возможна нехватка unrar/bsdtar): {e}"
        return "", meta

    filtered = [x for x in extracted if x.lower().endswith((".pdf", ".docx"))]
    meta["archive"]["extracted_files"] = filtered[:200]
    if not filtered:
        meta["skipped"] = True
        meta["reason"] = "В RAR нет PDF/DOCX (читаем только их)"
        return "", meta

    chosen = llm_pick_files_in_archive(client, filtered, temp_id, limit=2)
    meta["archive"]["chosen_files"] = chosen

    texts = []
    for name in chosen:
        path = os.path.join(tmpdir, name)
        if not os.path.exists(path):
            for root, _, files in os.walk(tmpdir):
                for fn in files:
                    rel = os.path.relpath(os.path.join(root, fn), tmpdir)
                    if rel == name or rel.replace("\\", "/") == name:
                        path = os.path.join(root, fn)
                        break

        try:
            if name.lower().endswith(".pdf"):
                texts.append(extract_text_from_pdf(path))
            elif name.lower().endswith(".docx"):
                texts.append(extract_text_from_docx(path))
        except Exception as e:
            pass

    combined = "\n\n".join([t for t in texts if t.strip()]).strip()
    return combined, meta
