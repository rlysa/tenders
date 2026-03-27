import sqlalchemy
import sqlalchemy.orm as orm
from sqlalchemy.orm import declarative_base
import os

from api.utils import pwd_context
from config import DB_NAME, ADMIN_WEB_PASSWORD, ADMIN_WEB_LOGIN

SqlAlchemyBase = declarative_base()


def init_db():
    if not os.path.exists(DB_NAME):
        with open(DB_NAME, 'x'):
            pass

    connection_str = f'sqlite:///{DB_NAME.strip()}?check_same_thread=False'

    engine = sqlalchemy.create_engine(connection_str, echo=False)
    session_local = orm.sessionmaker(bind=engine)

    from .__models import Users, Templates, Categories, Services, Tenders, PurchaseObjects, Documents, Analysis, LLMUsages
    SqlAlchemyBase.metadata.create_all(engine)

    db = session_local()
    try:
        if db.query(Users).count() == 0:

            admin_password = ADMIN_WEB_PASSWORD
            hashed_pw = pwd_context.hash(admin_password[:71])

            default_admin = Users(
                email=ADMIN_WEB_LOGIN,
                hashed_password=hashed_pw,
                role=1,
                access=1,
                tg_id=1
            )

            db.add(default_admin)
            db.commit()
    except Exception as e:
        print(f"Ошибка при создании админа: {e}")
        db.rollback()
    finally:
        db.close()
