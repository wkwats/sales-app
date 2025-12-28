
import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime
from app.db import Base

class Company(Base):
    __tablename__ = "companies"
    id: Mapped[str] = mapped_column(sa.Text, primary_key=True)  # use UUID string from your platform
    name: Mapped[str] = mapped_column(sa.Text, default="")
    qbo_realm_id: Mapped[str | None] = mapped_column(sa.Text, nullable=True, unique=True)
    created_at: Mapped[datetime] = mapped_column(sa.DateTime(timezone=True), server_default=sa.func.now())

class QboToken(Base):
    __tablename__ = "qbo_tokens"
    company_id: Mapped[str] = mapped_column(sa.Text, sa.ForeignKey("companies.id"), primary_key=True)

    access_token_enc: Mapped[str] = mapped_column(sa.Text)
    refresh_token_enc: Mapped[str] = mapped_column(sa.Text)

    expires_at: Mapped[datetime] = mapped_column(sa.DateTime(timezone=True))
    scope: Mapped[str] = mapped_column(sa.Text, default="")
    token_type: Mapped[str] = mapped_column(sa.Text, default="bearer")

    updated_at: Mapped[datetime] = mapped_column(sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now())
