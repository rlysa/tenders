import os
from dataclasses import KW_ONLY
from datetime import date, timedelta, timezone
import traceback

import requests
from openai import OpenAI
from playwright.async_api import async_playwright, TimeoutError as PlaywrightTimeoutError
from config import AI_API_KEY, AI_BASE_URL
from db.db_load import add_tender, add_analyse, add_purchase_objects, add_document, add_record_about_run
from db.db_transform import *
from db.db_extract import *
from extract.docs import download_doc, extract_doc_text
from services.kontur import ensure_logged_in, page_links, page_inner_text
from services.llm_module import *
from config import PROJECT_ROOT
import asyncio


HEADLESS = True


async def run_templates(user_id: int = None):
    if not AI_API_KEY:
        raise SystemExit('Не задан ai_api_key')

    if user_id != 1:
        temps = get_templates_by_user_id(user_id)
    else:
        temps = get_templates()
    creds = get_kontur_credentials(user_id)
    if not creds or not creds["login"] or not creds["password"]:
        print(f"Не найдены логин/пароль для юзера {user_id}")
    for temp in temps:
        set_status('templates', temp, 'started')
        await run_for_template(temp, creds["login"], creds["password"])


async def run_for_template(temp_id, k_login, k_password):
    start_time = datetime.now(timezone(timedelta(hours=3)))
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(channel='chromium', headless=HEADLESS)
            context = await browser.new_context()
            page = await context.new_page()

            if get_success(temp_id):
                set_start_time(temp_id, start_time)
            set_status('templates', temp_id, 'searching')
            await get_links_by_temp(page, temp_id, k_login, k_password)
            set_status('templates', temp_id, 'links_found')
            set_status('templates', temp_id, 'processing')
            await processed_tenders(page, context, temp_id, k_login, k_password)
            set_status('templates', temp_id, 'finished')
            set_success('templates', temp_id, True)
            add_record_about_run(temp_id, start_time)
            set_last_scan_date_temp(temp_id)
            await browser.close()
    except Exception as e:
        set_success('templates', temp_id, False)
        set_status('templates', temp_id, 'error')
        add_record_about_run(temp_id, start_time)
        print(''.join(traceback.format_exc()))


async def get_links_by_temp(page, temp_id, k_login, k_password): # сбор ссылок на карточки
    await page.goto("https://auth.kontur.ru/", wait_until="domcontentloaded")
    await ensure_logged_in(page, k_login, k_password)

    temp_last_scan_date = get_last_scan_date_temp(temp_id)
    temp_url = get_url_temp(temp_id)
    if temp_last_scan_date:
        temp_url += f'&publishDateFrom={datetime.strptime(temp_last_scan_date, "%Y-%m-%d").strftime("%d.%m.%Y")}'
    temp_url += f'&applicationDeadlineFrom={datetime.strftime(date.today() + timedelta(days=7), "%d.%m.%Y")}&applicationDeadlineType=Period'

    await ensure_logged_in(page, k_login, k_password)
    await page.goto(temp_url, wait_until="domcontentloaded")
    await page.wait_for_timeout(6000)

    client = OpenAI(base_url=AI_BASE_URL, api_key=AI_API_KEY)
    grid_links = await page_links(page)
    tender_urls = await asyncio.to_thread(pick_link_tenders, client, grid_links, temp_id)
    for url in tender_urls:
        add_tender(url, temp_id)


async def processed_tenders(page, context, temp_id, k_login, k_password):
    tender_urls = get_links_on_tenders(temp_id)
    client = OpenAI(base_url=AI_BASE_URL, api_key=AI_API_KEY)

    await page.goto("https://auth.kontur.ru/", wait_until="domcontentloaded")
    playwright_cookies = await context.cookies()
    session = requests.Session()
    session.verify = False
    for c in playwright_cookies:
        session.cookies.set(c['name'], c['value'], domain=c['domain'])

    for idx, tender in enumerate(tender_urls, start=1):
        await ensure_logged_in(page, k_login, k_password)
        t_id, t_url = tender[0], tender[1]

        if get_status('tenders', t_id) == 'new':
            await ensure_logged_in(page, k_login, k_password)
            await page.goto(t_url, wait_until="domcontentloaded")
            await page.wait_for_timeout(4000)

            tender_text = await page_inner_text(page)
            tender_links = await page_links(page, only_documents=True)
            fields = await asyncio.to_thread(extract_tender_fields_with_llm, client, t_url, tender_text, temp_id)
            update_tender(fields['title'], fields['customer'], None if fields['initial_price'].lower() == 'сумма не задана' else fields['initial_price'], t_id, 'processed')
            if fields['purchase_objects']:
                add_purchase_objects(t_id, fields['purchase_objects'])

            doc_urls = await asyncio.to_thread(pick_documentation_links_with_llm, client, t_url, tender_text, tender_links, temp_id)
            if doc_urls == ["external"]:
                set_doc_site(t_id, False)
            else:
                add_document(t_id, doc_urls)
                set_doc_site(t_id, True)
            set_status('tenders', t_id, 'processed')
        if get_status('tenders', t_id) == 'processed':
            await ensure_logged_in(page, k_login, k_password)
            doc_urls = get_doc_urls(t_id)
            await download_doc(page, k_login, k_password, doc_urls)
            set_status('tenders', t_id, 'downloaded_docs')
        if get_status('tenders', t_id) == 'downloaded_docs':
            summaries = []
            title = get_tender_name(t_id)
            docs = get_docs_path(t_id)
            for d_i, d_path in enumerate(docs, start=1):
                doc_text = await asyncio.to_thread(extract_doc_text, d_path)
                if doc_text.strip():
                    summary = await asyncio.to_thread(summarize_doc_with_llm, client, title, doc_text, temp_id)
                    summaries.append(summary.strip())
                else:
                    print(f"Документ найден, но извлечь текст не удалось, {d_i}")
            documentation_summary = "\n\n".join(summaries).strip()
            add_analyse(t_id, documentation_summary)
            set_status('tenders', t_id, 'summarized')
        if get_status('tenders', t_id) == 'summarized':
            await ensure_logged_in(page, k_login, k_password)
            analyse_id, fields = get_tender_info(t_id)
            analysis = await asyncio.to_thread(check_tender_relevance_with_llm, client, fields, temp_id)

            set_tender_relevance(analyse_id, analysis['relevance_score'], analysis['is_match'], analysis['reason'])
            if analysis['is_match']:
                analysis2 = get_relevant_service_with_llm(client, fields, analysis['matching_services_id'], temp_id)
                update_tender_relevance(analyse_id, analysis2['matching_services_id'], analysis2['reason'])
            set_status('tenders', t_id, 'finished')
            for d_path in get_docs_path(t_id):
                d_path = os.path.join(PROJECT_ROOT, '_kontur_tmp', d_path)
                if os.path.exists(d_path) and d_path[-1] not in ['/', '\\']:
                    os.remove(d_path)


async def mark_relevant_tenders(tender_url, k_login, k_password): # оп оп оп добавляем в избранное
    async with async_playwright() as p:
        browser = await p.chromium.launch(channel='chromium', headless=HEADLESS)
        context = await browser.new_context()
        page = await context.new_page()
        await page.goto("https://auth.kontur.ru/", wait_until="domcontentloaded")
        try:
            await page.wait_for_load_state("networkidle", timeout=45000)
        except Exception as e:
            print(e)

        await ensure_logged_in(page, k_login, k_password)
        playwright_cookies = await context.cookies()
        session = requests.Session()
        session.verify = False
        for c in playwright_cookies:
            session.cookies.set(c['name'], c['value'], domain=c['domain'])

        tender_urls = []
        tender_urls.append(tender_url)
        for idx, t_url in enumerate(tender_urls, start=1):
            await page.goto(t_url, wait_until="domcontentloaded")
            try:
                await page.wait_for_load_state("networkidle", timeout=45000)
            except Exception as e:
                print(e)

            await page.wait_for_timeout(3000)
            try:
                button = page.locator("text=Добавить в избранное")
                if await button.count() > 0:
                    await button.first.click()
                    await page.wait_for_timeout(1000)
                    await page.locator("text=Интересно").first.click()
                    await page.wait_for_timeout(1500)
                    print("Добавлено в избранное")
                await page.wait_for_timeout(45000)

            except Exception as e:
                print("Не удалось добавить в избранное:", e)
        await browser.close()
