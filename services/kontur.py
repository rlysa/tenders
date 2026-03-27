import requests
import re
from bs4 import BeautifulSoup

from transform.utils import _host_allowed_for_auth
#from config import KONTUR_PASSWORD, KONTUR_LOGIN


async def ensure_logged_in(page, kontur_login, kontur_password): # попытки авторизоваться
    if not kontur_login or not kontur_password:
        return

    try:
        if not _host_allowed_for_auth(page.url):
            return
    except Exception as e:
        return

    async def looks_like_login():
        u = (page.url or "").lower()
        if "auth.kontur.ru" in u or "login" in u or "signin" in u:
            return True
        t = (await page_inner_text(page) or "").lower()
        return ("войти" in t and "парол" in t) or ("вход" in t and "парол" in t)

    if not await looks_like_login():
        return
    if not await looks_like_login():
        return

    try:
        password_tab_selectors = [
            "[role='tab']:has-text('Пароль')",
            "button:has-text('Пароль')",
            "a:has-text('Пароль')",
        ]
        switched = False
        for sel in password_tab_selectors:
            loc = page.locator(sel)
            if await loc.count() > 0:
                await loc.first.click()
                switched = True
                break

        if switched:
            await page.wait_for_timeout(800)
        if await page.locator("input[type='password']").count() == 0:
            return
    except Exception as e:
        pass

    candidates_login = [
        "input[name='login']",
        "input[name='username']",
        "input[autocomplete='username']",
        "input[type='email']",
        "input[type='text'][name]",
    ]
    candidates_pass = [
        "input[name='password']",
        "input[type='password']",
    ]
    candidates_submit = [
        "button:has-text('Войти')",
        "button:has-text('Вход')",
        "button[type='submit']",
        "input[type='submit']",
    ]

    filled = False
    for sel in candidates_login:
        try:
            if await page.locator(sel).count() > 0:
                await page.locator(sel).first.fill(kontur_login)
                filled = True
                break
        except Exception as e:
            pass

    if not filled:
        return

    for sel in candidates_pass:
        try:
            if await page.locator(sel).count() > 0:
                await page.locator(sel).first.fill(kontur_password)
                break
        except Exception as e:
            pass

    for sel in candidates_submit:
        try:
            if await page.locator(sel).count() > 0:
                await page.locator(sel).first.click()
                break
        except Exception as e:
            pass

    try:
        await page.wait_for_load_state('networkidle', timeout=45000)
        await page.wait_for_timeout(1200)

        if await page.locator("input[type='password']").count() > 0:
            return
    except Exception as e:
        pass


async def page_inner_text(page) -> str: # Берет весь видимый текст со страницы браузера (через document.body.innerText)
    try:
        txt = await page.evaluate("() => document.body ? document.body.innerText : ''")
        return txt or ""
    except Exception:
        return ""


async def page_links(page, only_documents: bool = False) -> list[dict]: # Сбор ссылок <a> со страницы
    js_all = """() => Array.from(document.querySelectorAll('a'))
        .map(a => ({text: (a.innerText || '').trim(), href: a.href || ''}))
        .filter(x => x.href && x.href.startsWith('http'))"""

    js_docs = """() => {
        const norm = s => (s || '').trim().toLowerCase();
        const nodes = Array.from(document.querySelectorAll('h1,h2,h3,h4,h5,div,span'));
        const title = nodes.find(el => norm(el.innerText) === 'документы');
        let root = null;

        if (title) {
          root = title.closest('section, article, div') || title.parentElement;
        }

        const scope = root || document;
        return Array.from(scope.querySelectorAll('a'))
          .map(a => ({text: (a.innerText || '').trim(), href: a.href || ''}))
          .filter(x => x.href && x.href.startsWith('http'));
    }"""

    try:
        links = await page.evaluate(js_docs if only_documents else js_all)
        if only_documents and (not links or len(links) < 2):
            links = await page.evaluate(js_all)
    except Exception:
        links = []

    out, seen = [], set()
    for x in links:
        href = (x.get("href") or "").strip()
        text = (x.get("text") or "").strip()
        if not href or href in seen:
            continue
        seen.add(href)
        out.append({"text": text[:140], "href": href})
    return out


async def build_requests_session_from_playwright(context, user_agent: str) -> requests.Session: # Создаёт requests.Session() и переносит туда cookies из Playwright-браузера
    s = requests.Session()
    s.headers.update({"User-Agent": user_agent})
    cookies = await context.cookies()

    cookie_names = []
    cookie_domains = []
    for c in cookies:
        if c.get("name"):
            cookie_names.append(c["name"])
        if c.get("domain"):
            cookie_domains.append(c["domain"])

    for c in cookies:
        kwargs = {}
        if c.get("domain"):
            kwargs["domain"] = c["domain"]
        if c.get("path"):
            kwargs["path"] = c["path"]
        s.cookies.set(c["name"], c["value"], **kwargs)
    return s


def extract_text_from_html(html: str) -> str: # HTML-страница в чистый текст
    soup = BeautifulSoup(html, "lxml")
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    text = soup.get_text("\n")
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = text.strip()
    return text
