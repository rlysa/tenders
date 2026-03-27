import sqlite3
from datetime import datetime

from config import DB_NAME


def change_access(user_id):
    connection = sqlite3.connect(DB_NAME)
    cursor = connection.cursor()
    cursor.execute('''UPDATE users SET access = 1 WHERE id = ?''', (user_id,))
    connection.commit()
    connection.close()


def set_status(table, id_line, status):
    connection = sqlite3.connect(DB_NAME)
    cursor = connection.cursor()
    cursor.execute(f'''UPDATE {table} SET status = ? WHERE id = ? ''', (status, id_line))
    connection.commit()
    connection.close()


def set_success(table, id_line, status):
    connection = sqlite3.connect(DB_NAME)
    cursor = connection.cursor()
    cursor.execute(f'''UPDATE {table} SET success = ? WHERE id = ? ''', (status, id_line))
    connection.commit()
    connection.close()


def set_start_time(temp_id, time):
    connection = sqlite3.connect(DB_NAME)
    cursor = connection.cursor()
    cursor.execute(f'''UPDATE templates SET start_at = ?, success = 0 WHERE id = ? ''', (time, temp_id))
    connection.commit()
    connection.close()


def set_last_scan_date_temp(temp_id):
    connection = sqlite3.connect(DB_NAME)
    cursor = connection.cursor()
    cursor.execute(f'''UPDATE templates SET last_scan_date = ? WHERE id = ? ''', (datetime.today().date().isoformat(), temp_id, ))
    connection.commit()
    connection.close()


def set_doc_name(doc_id, doc_name, type):
    connection = sqlite3.connect(DB_NAME)
    cursor = connection.cursor()
    cursor.execute('''UPDATE documents SET name = ?, type = ? WHERE id = ? ''', (doc_name, type, doc_id))
    connection.commit()
    connection.close()


def set_tender_relevance(analyse_id, relevance, verdict, reason):
    connection = sqlite3.connect(DB_NAME)
    cursor = connection.cursor()
    cursor.execute(f'''UPDATE analysis SET relevance = ?, verdict = ?, reason = ? WHERE id = ?''',(relevance, verdict, reason, analyse_id))
    connection.commit()
    connection.close()


def update_tender(name, customer, cost, tender_id, status):
    connection = sqlite3.connect(DB_NAME)
    cursor = connection.cursor()
    if cost:
        cost = cost.replace('₽', '').replace(' ', '').replace(',', '.')
    cursor.execute('''UPDATE tenders SET name = ?, customer = ?, cost = ?, status = ? WHERE id = ?''',(name, customer, cost, status, tender_id))
    connection.commit()
    connection.close()


def update_tender_relevance(aid, match, reason):
    connection = sqlite3.connect(DB_NAME)
    cursor = connection.cursor()
    reason_old = cursor.execute('''SELECT reason FROM analysis WHERE id = ?''', (aid, )).fetchone()
    if reason_old:
        reason = reason_old[0] + '\n\n' + reason
    cursor.execute('''UPDATE analysis SET match_service_id = ?, reason = ? WHERE id = ?''', (', '.join(match), reason, aid))
    connection.commit()
    connection.close()


def delete_docs_for_temp(tender_id):
    connection = sqlite3.connect(DB_NAME)
    cursor = connection.cursor()
    cursor.execute('''DELETE FROM documents WHERE tender_id = ?''', (tender_id,))
    connection.commit()
    connection.close()


def set_doc_site(tender_id, doc_site):
    connection = sqlite3.connect(DB_NAME)
    cursor = connection.cursor()
    cursor.execute('''UPDATE tenders SET doc_site = ? WHERE id = ?''', (doc_site, tender_id))
    connection.commit()
    connection.close()
