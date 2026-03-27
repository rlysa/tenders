import sqlite3
from datetime import datetime, timedelta, timezone

from config import DB_NAME
from extract.services_json import load_json


def add_user(user_tg_id, role=2, access=0):
    connection = sqlite3.connect(DB_NAME)
    cursor = connection.cursor()
    cursor.execute('''INSERT OR REPLACE INTO users (tg_id, role, access) VALUES (?, ?, ?)''', (user_tg_id, role, access))
    connection.commit()
    connection.close()


def add_services():
    connection = sqlite3.connect(DB_NAME)
    cursor = connection.cursor()

    data = load_json()
    for category in data:
        cat_id = cursor.execute('INSERT OR IGNORE INTO categories (name, description) VALUES (?, ?) RETURNING id',(category['name'], category['description'])).fetchone()
        if cat_id:
            cat_id = cat_id[0]
        for service in category['services']:
            cursor.execute('''INSERT OR IGNORE INTO services (category_id, name, description) VALUES (?, ?, ?)''', (cat_id, service['name'], service['description']))

    connection.commit()
    connection.close()


def create_temp(name, url, user_id):
    connection = sqlite3.connect(DB_NAME)
    cursor = connection.cursor()
    cursor.execute('''INSERT INTO templates (name, url, user_id, create_date, status) VALUES (?, ?, ?, ?, ?)''', (name, url, user_id, datetime.now().isoformat(), 'created'))
    connection.commit()
    connection.close()


def add_tender(url, temp_id):
    connection = sqlite3.connect(DB_NAME)
    cursor = connection.cursor()
    tenders_temp = cursor.execute('''SELECT id FROM tenders WHERE template_id = ? AND url = ?''', (temp_id, url)).fetchone()
    if tenders_temp:
        return
    cursor.execute('''INSERT INTO tenders (url, template_id, status, extract_at) VALUES (?, ?, ?, ?)''',(url, temp_id, 'new', datetime.now().isoformat()))
    connection.commit()
    connection.close()


def add_analyse(tender_id, doc_summary):
    connection = sqlite3.connect(DB_NAME)
    cursor = connection.cursor()
    aid = cursor.execute("UPDATE analysis SET doc_summary = ? WHERE tender_id = ? RETURNING id", (doc_summary, tender_id)).fetchone()
    if not aid:
        aid = cursor.execute('''INSERT INTO analysis (tender_id, doc_summary) VALUES (?, ?)  RETURNING id''', (tender_id, doc_summary)).fetchone()[0]
    else:
        aid = aid[0]
    connection.commit()
    connection.close()
    return aid


def add_purchase_objects(tender_id, objects):
    connection = sqlite3.connect(DB_NAME)
    cursor = connection.cursor()
    for obj in objects:
        cursor.execute('''INSERT OR REPLACE INTO purchase_objects (tender_id, data) VALUES (?, ?)''', (tender_id, obj))
        connection.commit()
    connection.close()


def add_document(tender_id, docs):
    connection = sqlite3.connect(DB_NAME)
    cursor = connection.cursor()
    for doc in docs:
        cursor.execute('''INSERT INTO documents (name, url, tender_id, type) VALUES (?, ?, ?, ?)''', (None, doc, tender_id, None))
        connection.commit()
    connection.close()


def add_record_llm_use(temp_id, resp):
    COST_INPUT = 0.00015  # 0.15 за 1K токенов ввода
    COST_OUTPUT = 0.0006  # 0.60 за 1K токенов вывода

    input_tokens = resp.prompt_tokens
    output_tokens = resp.completion_tokens
    cost = (input_tokens / 1000 * COST_INPUT) + (output_tokens / 1000 * COST_OUTPUT)

    connection = sqlite3.connect(DB_NAME)
    cursor = connection.cursor()
    cursor.execute('''INSERT INTO llm_usages (template_id, prompt_tokens, completion_tokens, cost_usd, created_at) VALUES (?, ?, ?, ?, ?)''', (temp_id, input_tokens, output_tokens, cost, datetime.now().isoformat()))
    connection.commit()
    connection.close()


def add_record_about_run(temp_id, start_time):
    connection = sqlite3.connect(DB_NAME)
    cursor = connection.cursor()
    start_at = cursor.execute('''SELECT start_at FROM templates WHERE id = ?''', (temp_id,)).fetchone()[0]
    cost = cursor.execute('''SELECT SUM(cost_usd) FROM llm_usages WHERE template_id = ? AND created_at >= ?''', (temp_id, start_at)).fetchone()[0]
    cost = round(cost * 80, 2) if cost else 0
    end_at = datetime.now(timezone(timedelta(hours=3)))
    found = cursor.execute('''SELECT id FROM tenders WHERE template_id = ? AND status = "finished" AND extract_at >= ?''', (temp_id, start_at)).fetchall()
    found = [i[0] for i in found]
    f = ','.join(['?'] * len(found))

    relevant = cursor.execute(f'''SELECT COUNT(id) FROM analysis WHERE verdict = TRUE AND tender_id IN ({f})''', found).fetchone()[0]
    cursor.execute('INSERT INTO run_history (template_id, start_at, end_at, found, relevant, cost) VALUES (?, ?, ?, ?, ?, ?)', (temp_id, start_time, end_at, len(found), relevant, cost))
    connection.commit()
    connection.close()
