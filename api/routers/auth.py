from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from api.dependencies import get_db, get_current_user
from api.schemas.user import UserRegister, Token
from api.utils import get_password_hash, verify_password, create_access_token
from db.__models import Users

router = APIRouter(tags=["Auth"])


@router.post("/register", response_model=Token)
def register(
        user_in: UserRegister,
        db: Session = Depends(get_db),
        current_user: Users = Depends(get_current_user)
):
    if current_user.role != 1:
        raise HTTPException(status_code=403, detail="Only admins can register users")

    if db.query(Users).filter(Users.email == user_in.email).first():
        raise HTTPException(status_code=400, detail="Email already registered")

    new_user = Users(
        email=user_in.email,
        hashed_password=get_password_hash(user_in.password),
        role=2,
        access=1
    )
    db.add(new_user)
    db.commit()
    return {"access_token": create_access_token({"sub": new_user.email}), "token_type": "bearer"}


@router.post("/login", response_model=Token)
async def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(Users).filter(
        (Users.email == form_data.username) | (Users.tg_id == form_data.username)
    ).first()

    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    sub_val = user.email if user.email else str(user.tg_id)
    return {"access_token": create_access_token({"sub": sub_val}), "token_type": "bearer"}