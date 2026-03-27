import sqlite3
from datetime import datetime

from config import DB_NAME


def get_users():
    connection = sqlite3.connect(DB_NAME)
    cursor = connection.cursor()
    users = cursor.execute('''SELECT tg_id FROM users''').fetchall()
    connection.close()
    return [user[0] for user in users]


def get_admins():
    connection = sqlite3.connect(DB_NAME)
    cursor = connection.cursor()
    users = cursor.execute('''SELECT tg_id FROM users WHERE role = 1''').fetchall()
    connection.close()
    return [user[0] for user in users]


def is_new(user_id):
    get_users()
    if user_id not in get_users():
        return True
    return False


def get_users_with_access():
    connection = sqlite3.connect(DB_NAME)
    cursor = connection.cursor()
    users = cursor.execute('''SELECT tg_id FROM users WHERE access=1''').fetchall()
    connection.close()
    return [user[0] for user in users]


def get_user_id(tg_id):
    connection = sqlite3.connect(DB_NAME)
    cursor = connection.cursor()
    user_id = cursor.execute('''SELECT id FROM users WHERE tg_id = ?''', (tg_id, )).fetchone()
    connection.close()
    return user_id[0]


def get_templates():
    connection = sqlite3.connect(DB_NAME)
    cursor = connection.cursor()
    templates = cursor.execute('''SELECT id FROM templates''').fetchall()
    connection.close()
    return [templates[0][0] for template in templates]


def get_status(table, id_line):
    connection = sqlite3.connect(DB_NAME)
    cursor = connection.cursor()
    status = cursor.execute(f'''SELECT status FROM {table} WHERE id = ? ''', (id_line,)).fetchone()
    connection.close()
    return status[0]


def get_success(id_line):
    connection = sqlite3.connect(DB_NAME)
    cursor = connection.cursor()
    success = cursor.execute('''SELECT success FROM templates WHERE id = ? ''', (id_line,)).fetchone()
    connection.close()
    return success[0]


def get_url_temp(temp_id):
    connection = sqlite3.connect(DB_NAME)
    cursor = connection.cursor()
    url = cursor.execute('''SELECT url FROM templates WHERE id = ? ''', (temp_id, )).fetchone()
    connection.close()
    return url[0]


def get_last_scan_date_temp(temp_id):
    connection = sqlite3.connect(DB_NAME)
    cursor = connection.cursor()
    last_scan_date = cursor.execute('''SELECT last_scan_date FROM templates WHERE id = ? ''', (temp_id, )).fetchone()
    connection.close()
    return last_scan_date[0] if last_scan_date else None


def get_new_tenders(time, temp_id):
    connection = sqlite3.connect(DB_NAME)
    cursor = connection.cursor()
    tenders = cursor.execute('''SELECT id, url, name, customer, cost FROM tenders WHERE template_id = ? AND extract_at >= ? ''', (temp_id, time)).fetchall()
    connection.close()
    return tenders


def get_analyse(tender_id):
    connection = sqlite3.connect(DB_NAME)
    cursor = connection.cursor()
    tender = cursor.execute('''SELECT relevance, verdict, reason FROM analysis WHERE tender_id = ? ''', (tender_id, )).fetchone()
    connection.close()
    return tender


def get_links_on_tenders(temp_id):
    connection = sqlite3.connect(DB_NAME)
    cursor = connection.cursor()
    start_at = cursor.execute('''SELECT start_at FROM templates WHERE id = ?''', (temp_id, )).fetchone()[0]
    cards_links = cursor.execute('''SELECT id, url, name, customer, cost FROM tenders WHERE template_id = ? AND extract_at >= ? ''', (temp_id, start_at)).fetchall()
    connection.close()
    return cards_links


def get_doc_urls(tender_id):
    connection = sqlite3.connect(DB_NAME)
    cursor = connection.cursor()
    doc_urls = cursor.execute('''SELECT id, url FROM documents WHERE tender_id = ?''', (tender_id, )).fetchall()
    connection.close()
    return doc_urls


def get_tender_name(tender_id):
    connection = sqlite3.connect(DB_NAME)
    cursor = connection.cursor()
    name = cursor.execute('''SELECT name FROM tenders WHERE id = ?''', (tender_id, )).fetchone()
    connection.close()
    return name[0]



def get_tender_info(tender_id):
    connection = sqlite3.connect(DB_NAME)
    cursor = connection.cursor()
    analyse = cursor.execute('''SELECT id, doc_summary FROM analysis WHERE tender_id = ?''', (tender_id, )).fetchone()
    fields = cursor.execute('''SELECT data FROM purchase_objects WHERE tender_id = ? ''', (tender_id,)).fetchall()
    connection.close()
    return analyse[0] if analyse else '', {'summary': analyse[1], 'purchase_objects': [field[0] for field in fields]}


def get_services_categories():
    connection = sqlite3.connect(DB_NAME)
    cursor = connection.cursor()
    services = cursor.execute('''SELECT * FROM categories WHERE name NOT LIKE 'Бизнес-решения:%' ''').fetchall()
    connection.close()
    return '\n\n'.join([f'{i[0]}. {i[1]}\n{i[2]}' for i in services])


def get_services_description(category_ids):
    connection = sqlite3.connect(DB_NAME)
    cursor = connection.cursor()
    name_cat = cursor.execute(f'''SELECT name FROM categories WHERE id IN ({", ".join([str(i) for i in category_ids])}) ''').fetchall()
    if any(i for i in name_cat if 'Бизнес-решения ' in i[0]):
        category_ids += [i[0] for i in cursor.execute('''SELECT id FROM categories WHERE name LIKE 'Бизнес-решения:%' ''').fetchall()]
    services = cursor.execute(f'''SELECT * FROM services WHERE category_id IN ({", ".join([str(i) for i in category_ids])}) ''').fetchall()
    connection.close()
    return '\n'.join([f'{i[0]}. {i[1]}\n{i[2]}' for i in services if i != []])


def get_docs_path(tender_id):
    connection = sqlite3.connect(DB_NAME)
    cursor = connection.cursor()
    paths = cursor.execute('''SELECT name FROM documents WHERE tender_id = ?''', (tender_id,)).fetchall()
    connection.close()
    return [i[0] for i in paths if i[0]]


def get_cost_llm_usage(temp_id):
    connection = sqlite3.connect(DB_NAME)
    cursor = connection.cursor()
    start = cursor.execute('''SELECT start_at FROM templates WHERE id = ?''', (temp_id, )).fetchone()[0]
    cost = cursor.execute('''SELECT SUM(cost_usd) FROM llm_usages WHERE template_id = ? AND created_at >= ?''', (temp_id, start)).fetchone()[0]
    connection.close()
    return round(cost * 80, 2) if cost else 0


def get_all_cost_llm_usage(temp_id):
    connection = sqlite3.connect(DB_NAME)
    cursor = connection.cursor()
    cost = cursor.execute('''SELECT SUM(cost_usd) FROM llm_usages WHERE template_id = ?''', (temp_id, )).fetchone()[0]
    connection.close()
    return round(cost * 80, 2) if cost else 0


def get_all_tenders(temp_id):
    connection = sqlite3.connect(DB_NAME)
    cursor = connection.cursor()
    name, start_at = [i for i in cursor.execute('''SELECT name, start_at FROM templates WHERE id = ?''', (temp_id, )).fetchone()]
    tenders = cursor.execute('''SELECT t.name, t.url, t.customer, t.cost, a.relevance, a.verdict, a. match_service_id, a.reason, a.doc_summary FROM tenders t JOIN analysis a ON t.id = a.tender_id WHERE t.template_id = ? AND t.extract_at >= ? ''', (temp_id, start_at)).fetchall()
    result_true = []
    result_false = []
    for t in tenders:
        text = f'''Название: {t[0]}\nЗаказчик: {t[2]}\nЦена: {t[3] if t[3] else 0}₽\nСсылка: {t[1]}\nРезюме документов: {t[-1].replace('\n\n', '\n')}\nБалл: {t[4]}'''
        if t[5]:
            services = cursor.execute(f'''SELECT s.name, c.name FROM services s JOIN categories c ON c.id = s.category_id WHERE s.id IN ({t[6]})''').fetchall()
            result_true.append(f'{text}\nПодходящие услуги: {", ".join([f"{i[0]} ({i[1]})" for i in services])}\nОбоснование: {t[7].replace('\n\n', '\n')}')
        else:
            result_false.append(f'{text}\nОбоснование: {t[7]}')
    result = f'Отчет. Поиск тендеров по шаблону "{name}"\nДата генерации: {datetime.now().strftime('%d.%m.%Y %H.%M')}\n\n{"=" * 100}\n\n🟢 РЕЛЕВАНТНЫЕ ТЕНДЕРЫ\n'
    result += f'\n{"-" * 100}\n'.join(result_true) if result_true else 'Нет подходящих карточек'
    result += f'\n\n{"=" * 100}\n\n🔴 НЕРЕЛЕВАНТНЫЕ ТЕНДЕРЫ\n'
    result += f'\n{"-" * 100}\n'.join(result_false) if result_false else 'Нет неподходящих карточек'
    connection.close()
    return name, result, len(result_true), len(result_true) + len(result_false)


def get_relevance_tender(tender_id):
    connection = sqlite3.connect(DB_NAME)
    cursor = connection.cursor()
    relevance = cursor.execute('''SELECT verdict FROM analysis WHERE tender_id = ?''', (tender_id, )).fetchone()
    connection.close()
    return relevance[0]


def get_kontur_credentials(user_id):
    connection = sqlite3.connect(DB_NAME)
    cursor = connection.cursor()
    res = cursor.execute('''SELECT kontur_login, kontur_password FROM users WHERE id = ?''', (user_id,)).fetchone()
    connection.close()
    if res:
        return {"login": res[0], "password": res[1]}
    return None


def get_templates_by_user_id(user_id):
    connection = sqlite3.connect(DB_NAME)
    cursor = connection.cursor()
    # Возвращаем только те шаблоны, которые принадлежат юзеру
    templates = cursor.execute('SELECT * FROM templates WHERE user_id = ?', (user_id,)).fetchall()
    connection.close()
    return templates
