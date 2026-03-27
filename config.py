import os
from dotenv import load_dotenv


load_dotenv()


# пути в проекте
PROJECT_ROOT = os.path.dirname(__file__)
DB_NAME = os.path.join(PROJECT_ROOT, 'db', 'db', os.getenv('DB_NAME', 'db.sqlite'))
PERSIST_TMP_DIR = os.path.join(PROJECT_ROOT, "_kontur_tmp")
os.makedirs(PERSIST_TMP_DIR, exist_ok=True)


# доступ к контору
KONTUR_LOGIN = os.getenv('KONTUR_LOGIN', 'login')
KONTUR_PASSWORD = os.getenv('KONTUR_PASSWORD', 'pswd')


# бот
BOT_TOKEN = os.getenv('BOT_TOKEN', '')
ADMIN = os.getenv('ADMIN', '').split(',')
ADMIN_USERNAME = os.getenv('ADMIN_USERNAME', '').split(',')


# подключение к llm
AI_BASE_URL = os.getenv('AI_BASE_URL')
AI_API_KEY = os.getenv('AI_API_KEY', '')
AI_MODEL = os.getenv('AI_MODEL', 'gpt-4o-mini')


# ограничения
MAX_PAGE_TEXT_CHARS = 18000
MAX_DOC_TEXT_CHARS = 22000
PDF_FIRST_PAGES = 3
DOCX_MAX_PARAGRAPHS = 140

# веб
SECRET_KEY = os.getenv('SECRET_KEY')
ALGORITHM = os.getenv('ALGORITHM')
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24

ADMIN_WEB_LOGIN = os.getenv('ADMIN_WEB_LOGIN')
ADMIN_WEB_PASSWORD = os.getenv('ADMIN_WEB_PASSWORD')