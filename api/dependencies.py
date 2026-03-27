import sqlalchemy
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from sqlalchemy.orm import Session
import sqlalchemy.orm as orm
from db.__models import Users
from config import SECRET_KEY, ALGORITHM, DB_NAME

connection_str = f'sqlite:///{DB_NAME.strip()}?check_same_thread=False'
engine = sqlalchemy.create_engine(connection_str)
SessionLocal = orm.sessionmaker(bind=engine)
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

async def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    exc = HTTPException(status_code=401, detail="Invalid token")
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        if user_id is None: raise exc
    except JWTError:
        raise exc

    user = db.query(Users).filter(
        (Users.email == user_id) | (Users.tg_id == user_id)
    ).first()

    if user is None: raise exc
    return user