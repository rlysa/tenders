from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List
from api.dependencies import get_db, get_current_user
from api.schemas.template import TemplateResponse, TemplateBase, TemplateUpdate
from api.schemas.tender import TenderResponse, StatusUpdate
from db.__models import Users, Templates, Tenders, Analysis
from db.db_extract import get_kontur_credentials, get_cost_llm_usage, get_all_cost_llm_usage
from run_pipeline import run_for_template, run_templates, mark_relevant_tenders

router = APIRouter()


@router.get("/templates", response_model=List[TemplateResponse])
def read_templates(db: Session = Depends(get_db), current_user: Users = Depends(get_current_user)):
    if current_user.role == 1:
        templates = db.query(Templates).all()
    else:
        templates = db.query(Templates).filter(Templates.user_id == current_user.id).all()

    for template in templates:
        template.last_run_cost = get_cost_llm_usage(template.id)
        template.run_cost = get_all_cost_llm_usage(template.id)

    return templates


# 2. Создать новый шаблон
@router.post("/templates", response_model=TemplateResponse)
def create_new_template(template: TemplateBase, db: Session = Depends(get_db), current_user: Users = Depends(get_current_user)):
    db_template = Templates(
        name=template.name,
        url=template.url,
        user_id=current_user.id,
        create_date=datetime.now(),
        status="created"
    )
    db.add(db_template)
    db.commit()
    db.refresh(db_template)
    return db_template


@router.put("/templates/{template_id}", response_model=TemplateResponse)
def update_template(
        template_id: int,
        updated_data: TemplateUpdate,
        db: Session = Depends(get_db),
        current_user: Users = Depends(get_current_user)
):
    """Обновить существующий шаблон"""
    db_template = db.query(Templates).filter(Templates.id == template_id).first()

    if not db_template:
        raise HTTPException(status_code=404, detail="Template not found")

    # Обновляем поля
    db_template.name = updated_data.name
    db_template.url = updated_data.url
    db_template.user_id = updated_data.user_id  # Или оставляем прежним

    db.commit()
    db.refresh(db_template)
    return db_template


@router.delete("/templates/{template_id}")
def delete_template(template_id: int, db: Session = Depends(get_db), current_user: Users = Depends(get_current_user)):
    """Удалить шаблон (на всякий случай, тоже пригодится для веба)"""
    db_template = db.query(Templates).filter(Templates.id == template_id).first()
    if not db_template:
        raise HTTPException(status_code=404, detail="Template not found")

    db.delete(db_template)
    db.commit()
    return {"status": "deleted", "id": template_id}

# 3. Запустить пайплайн для конкретного шаблона
@router.post("/templates/{template_id}/run")
async def run_pipeline_endpoint(
        template_id: int,
        background_tasks: BackgroundTasks,
        db: Session = Depends(get_db),
        current_user: Users = Depends(get_current_user)
):
    template = db.query(Templates).filter(Templates.id == template_id).first()

    if not template:
        raise HTTPException(status_code=404, detail="Template not found")

    # Запускать пайплайн можно только для своего шаблона (или админу)
    if current_user.role != 1 and template.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Вы не можете запускать чужой шаблон")

    creds = get_kontur_credentials(template.user_id)
    if not creds or not creds["login"] or not creds["password"]:
        raise HTTPException(status_code=400, detail="В профиле не указаны логин/пароль от Контура")

    background_tasks.add_task(
        run_for_template,
        temp_id=template_id,
        k_login=creds["login"],
        k_password=creds["password"]
    )
    return {"message": f"Пайплайн для шаблона {template_id} запущен"}


# 4. Получить результаты (тендеры) по шаблону
@router.get("/templates/{template_id}/tenders", response_model=List[TenderResponse])
def get_template_tenders(
        template_id: int,
        db: Session = Depends(get_db),
        current_user: Users = Depends(get_current_user)
):
    # Сначала проверяем, существует ли шаблон и имеет ли к нему доступ юзер
    template = db.query(Templates).filter(Templates.id == template_id).first()

    if not template:
        raise HTTPException(status_code=404, detail="Шаблон не найден")

    # Проверка доступа: если не админ и шаблон чужой — 403
    if current_user.role != 1 and template.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Нет доступа к этому шаблону")

    tenders = db.query(Tenders).filter(Tenders.template_id == template_id).all()
    return tenders


# 5. Детальный анализ конкретного тендера
@router.get("/tenders/{tender_id}/analysis")
def get_tender_analysis(tender_id: int, db: Session = Depends(get_db), current_user: Users = Depends(get_current_user)):
    analysis = db.query(Analysis).filter(Analysis.tender_id == tender_id).first()
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found")
    return {
        "relevance": analysis.relevance,
        "verdict": analysis.verdict,
        "reason": analysis.reason,
        "summary": analysis.doc_summary
    }


@router.post("/templates/run-all")
async def run_all_templates_endpoint(
        background_tasks: BackgroundTasks,
        current_user: Users = Depends(get_current_user)
):
    """
    Запуск сканирования по всем шаблонам текущего пользователя.
    Если админ — запускаем всё в системе.
    """

    # Если это админ, можем оставить user_id=None, чтобы запустились ВООБЩЕ все
    # Если обычный юзер, передаем его ID
    run_uid = 1 if current_user.role == 1 else current_user.id

    background_tasks.add_task(run_templates, user_id=run_uid)

    scope = "всех существующих" if run_uid is None else "ваших"
    return {"message": f"Запущен фоновый процесс сканирования {scope} шаблонов"}


@router.post("/tenders/{tender_id}/favorite")
async def mark_single_favorite_endpoint(
        tender_id: int,
        background_tasks: BackgroundTasks,
        db: Session = Depends(get_db),
        current_user: Users = Depends(get_current_user)
):
    # 1. Ищем тендер в базе
    tender = db.query(Tenders).filter(Tenders.id == tender_id).first()
    if not tender:
        raise HTTPException(status_code=404, detail="Тендер не найден")

    # 2. Проверяем права через шаблон, к которому привязан тендер
    template = tender.template
    if current_user.role != 1 and template.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Нет прав доступа")

    # 3. Достаем логин/пароль владельца шаблона
    creds = get_kontur_credentials(template.user_id)
    if not creds or not creds["login"] or not creds["password"]:
        raise HTTPException(status_code=400, detail="Креды Контура не найдены")

    # 4. Запускаем фоновую задачу, передавая URL тендера
    background_tasks.add_task(
        mark_relevant_tenders,
        tender_url=tender.url,  # Передаем конкретный URL
        k_login=creds["login"],
        k_password=creds["password"]
    )

    return {"message": "Процесс добавления в избранное запущен"}


@router.patch("/tenders/{tender_id}/status")
def update_tender_status(
        tender_id: int,
        status_data: StatusUpdate,
        db: Session = Depends(get_db),
        current_user: Users = Depends(get_current_user)
):
    # 1. Ищем тендер
    db_tender = db.query(Tenders).filter(Tenders.id == tender_id).first()

    if not db_tender:
        raise HTTPException(status_code=404, detail="Тендер не найден")

    # 2. Проверка прав (только владелец шаблона или админ)
    # Предполагаем, что у Tenders есть связь с Templates (как в методе favorite)
    if current_user.role != 1 and db_tender.template.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Нет прав для редактирования этого тендера")

    # 3. Обновляем статус
    db_tender.status = status_data.status

    db.commit()
    db.refresh(db_tender)

    return {"status": "updated", "tender_id": tender_id, "new_status": db_tender.status}