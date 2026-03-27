from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from api.dependencies import get_db, get_current_user
from api.schemas.user import UserUpdate
from api.utils import get_password_hash, verify_password
from db.__models import Users

router = APIRouter(tags=["User Profile"])


@router.put("/me/update")
def update_user_profile(
        update_data: UserUpdate,
        db: Session = Depends(get_db),
        current_user: Users = Depends(get_current_user)
):
    if not verify_password(update_data.current_password, current_user.hashed_password):
        raise HTTPException(status_code=400, detail="Неверный текущий пароль")

    if update_data.new_email:
        current_user.email = update_data.new_email
    if update_data.new_password:
        current_user.hashed_password = get_password_hash(update_data.new_password)

    if update_data.kontur_login:
        current_user.kontur_login = update_data.kontur_login
    if update_data.kontur_password:
        current_user.kontur_password = update_data.kontur_password

    db.commit()
    return {"message": "Данные успешно обновлены"}