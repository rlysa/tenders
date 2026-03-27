from datetime import datetime, timedelta, timezone

import sqlalchemy
from .session import SqlAlchemyBase
from sqlalchemy import ForeignKey
from sqlalchemy.orm import relationship


class Users(SqlAlchemyBase):
    __tablename__ = 'users'

    ADMIN = 1
    USER = 2
    HAVE_ACCESS = 1
    DONT_HAVE_ACCESS = 0

    id = sqlalchemy.Column(sqlalchemy.Integer, primary_key=True, autoincrement=True, nullable=False)
    tg_id =  sqlalchemy.Column(sqlalchemy.BigInteger, unique=True, nullable=True)
    role = sqlalchemy.Column(sqlalchemy.Integer, default=USER, nullable=False)
    access = sqlalchemy.Column(sqlalchemy.Integer, default=DONT_HAVE_ACCESS, nullable=False)
    email = sqlalchemy.Column(sqlalchemy.String(255), unique=True, nullable=True)
    hashed_password = sqlalchemy.Column(sqlalchemy.String, nullable=True)
    kontur_login = sqlalchemy.Column(sqlalchemy.String(255), nullable=True)
    kontur_password = sqlalchemy.Column(sqlalchemy.String(255), nullable=True)

    templates = relationship("Templates", back_populates="user", cascade="all, delete-orphan")


class Templates(SqlAlchemyBase):
    __tablename__ = 'templates'

    id = sqlalchemy.Column(sqlalchemy.Integer, primary_key=True, autoincrement=True)
    name = sqlalchemy.Column(sqlalchemy.String(255), nullable=False)
    url = sqlalchemy.Column(sqlalchemy.String(1024), nullable=False)
    user_id = sqlalchemy.Column(sqlalchemy.Integer, ForeignKey('users.id'), nullable=False)
    create_date = sqlalchemy.Column(sqlalchemy.DateTime)
    last_scan_date = sqlalchemy.Column(sqlalchemy.DateTime)
    start_at = sqlalchemy.Column(sqlalchemy.DateTime)
    status = sqlalchemy.Column(sqlalchemy.String(50), index=True)
    success = sqlalchemy.Column(sqlalchemy.Boolean)

    user = relationship("Users", back_populates="templates")
    tenders = relationship("Tenders", back_populates="template", cascade="all, delete-orphan")
    llm_usages = relationship("LLMUsages", back_populates="template", cascade="all, delete-orphan")


class Categories(SqlAlchemyBase):
    __tablename__ = 'categories'

    id = sqlalchemy.Column(sqlalchemy.Integer, primary_key=True, autoincrement=True)
    name = sqlalchemy.Column(sqlalchemy.String(255), nullable=False, unique=True)
    description = sqlalchemy.Column(sqlalchemy.Text)

    services = relationship("Services", back_populates="category", cascade="all, delete-orphan")


class Services(SqlAlchemyBase):
    __tablename__ = 'services'

    id = sqlalchemy.Column(sqlalchemy.Integer, primary_key=True, autoincrement=True)
    name = sqlalchemy.Column(sqlalchemy.String(255), nullable=False)
    description = sqlalchemy.Column(sqlalchemy.Text)
    category_id = sqlalchemy.Column(sqlalchemy.Integer, ForeignKey('categories.id'), nullable=False)

    category = relationship("Categories", back_populates="services")
    # analysis = relationship("Analysis", back_populates="service")


class Tenders(SqlAlchemyBase):
    __tablename__ = 'tenders'

    id = sqlalchemy.Column(sqlalchemy.Integer, primary_key=True, autoincrement=True)
    url = sqlalchemy.Column(sqlalchemy.String(1024), nullable=False)
    name = sqlalchemy.Column(sqlalchemy.Text)
    customer = sqlalchemy.Column(sqlalchemy.String(255))
    cost = sqlalchemy.Column(sqlalchemy.Float)
    template_id = sqlalchemy.Column(sqlalchemy.Integer, ForeignKey('templates.id'), nullable=False)
    status = sqlalchemy.Column(sqlalchemy.String(50), index=True)
    doc_site = sqlalchemy.Column(sqlalchemy.Boolean)  # true - внутренняя, false - внешняя
    extract_at = sqlalchemy.Column(sqlalchemy.DateTime(timezone=True))

    template = relationship("Templates", back_populates="tenders")
    analysis = relationship("Analysis", back_populates="tender", cascade="all, delete-orphan")
    # llm_usages = relationship("LLMUsages", back_populates="tender", cascade="all, delete-orphan")
    purchase_objects = relationship("PurchaseObjects", back_populates="tender", cascade="all, delete-orphan")
    documents = relationship("Documents", back_populates="tender", cascade="all, delete-orphan")


class PurchaseObjects(SqlAlchemyBase):
    __tablename__ = 'purchase_objects'

    id = sqlalchemy.Column(sqlalchemy.Integer, primary_key=True, autoincrement=True)
    tender_id = sqlalchemy.Column(sqlalchemy.Integer, ForeignKey('tenders.id'), index=True, nullable=False)
    data = sqlalchemy.Column(sqlalchemy.Text)

    tender = relationship("Tenders", back_populates="purchase_objects")


class Documents(SqlAlchemyBase):
    __tablename__ = 'documents'

    id = sqlalchemy.Column(sqlalchemy.Integer, primary_key=True, autoincrement=True)
    name = sqlalchemy.Column(sqlalchemy.Text)
    url = sqlalchemy.Column(sqlalchemy.String(1024), nullable=False)
    tender_id = sqlalchemy.Column(sqlalchemy.Integer, ForeignKey('tenders.id'), index=True, nullable=False)
    type = sqlalchemy.Column(sqlalchemy.String(50))

    tender = relationship("Tenders", back_populates="documents")


class Analysis(SqlAlchemyBase):
    __tablename__ = 'analysis'

    id = sqlalchemy.Column(sqlalchemy.Integer, primary_key=True, autoincrement=True)
    tender_id = sqlalchemy.Column(sqlalchemy.Integer, ForeignKey('tenders.id'), index=True, nullable=False)
    doc_summary = sqlalchemy.Column(sqlalchemy.Text)
    relevance = sqlalchemy.Column(sqlalchemy.Float)
    match_service_id = sqlalchemy.Column(sqlalchemy.String(255), index=True)
    verdict = sqlalchemy.Column(sqlalchemy.Boolean)
    reason = sqlalchemy.Column(sqlalchemy.Text)

    tender = relationship("Tenders", back_populates="analysis")


class LLMUsages(SqlAlchemyBase):
    __tablename__ = 'llm_usages'

    id = sqlalchemy.Column(sqlalchemy.Integer, primary_key=True, autoincrement=True)
    template_id = sqlalchemy.Column(sqlalchemy.Integer, ForeignKey('templates.id'), nullable=False)
    prompt_tokens = sqlalchemy.Column(sqlalchemy.Integer, nullable=False)
    completion_tokens = sqlalchemy.Column(sqlalchemy.Integer, nullable=False)
    cost_usd = sqlalchemy.Column(sqlalchemy.Numeric(10, 6), nullable=False)
    created_at = sqlalchemy.Column(sqlalchemy.DateTime, default=datetime.utcnow, index=True)

    template = relationship("Templates", back_populates="llm_usages")


class RunHistory(SqlAlchemyBase):
    __tablename__ = 'run_history'
    id = sqlalchemy.Column(sqlalchemy.Integer, primary_key=True, autoincrement=True)
    template_id = sqlalchemy.Column(sqlalchemy.Integer, ForeignKey('templates.id'), nullable=False)
    start_at = sqlalchemy.Column(sqlalchemy.DateTime, default=datetime.utcnow)
    end_at = sqlalchemy.Column(sqlalchemy.DateTime, default=datetime.utcnow)
    found = sqlalchemy.Column(sqlalchemy.Integer)
    relevant = sqlalchemy.Column(sqlalchemy.Integer)
    cost = sqlalchemy.Column(sqlalchemy.Numeric(10, 6))
