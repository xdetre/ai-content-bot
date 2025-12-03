from datetime import datetime
from sqlalchemy import func, BigInteger
from sqlalchemy.orm import Mapped, mapped_column
from backend.app.db import Base


class User(Base):
    __tablename__ = 'users'

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    telegram_id: Mapped[int] = mapped_column(BigInteger, unique=True)
    api_key: Mapped[str] = mapped_column()
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())

