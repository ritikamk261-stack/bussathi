from datetime import datetime
from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column
from .db import Base

class Stop(Base):
    __tablename__ = "stops"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120), index=True)
    name_en: Mapped[str | None] = mapped_column(String(120), nullable=True)
    name_kn: Mapped[str | None] = mapped_column(String(120), nullable=True)
    name_hi: Mapped[str | None] = mapped_column(String(120), nullable=True)
    lat: Mapped[float] = mapped_column(Float, index=True)
    lon: Mapped[float] = mapped_column(Float, index=True)
    wheelchair_accessible: Mapped[bool] = mapped_column(Boolean, default=False)
    sample_data: Mapped[bool] = mapped_column(Boolean, default=True)

class Route(Base):
    __tablename__ = "routes"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    short_name: Mapped[str] = mapped_column(String(16), index=True)
    long_name: Mapped[str] = mapped_column(String(160))
    long_name_en: Mapped[str | None] = mapped_column(String(160), nullable=True)
    long_name_kn: Mapped[str | None] = mapped_column(String(160), nullable=True)
    long_name_hi: Mapped[str | None] = mapped_column(String(160), nullable=True)
    colour: Mapped[str] = mapped_column(String(7))
    frequency_minutes: Mapped[int] = mapped_column(Integer, default=20)
    first_departure: Mapped[str] = mapped_column(String(5), default="06:00")
    last_departure: Mapped[str] = mapped_column(String(5), default="21:00")
    sample_data: Mapped[bool] = mapped_column(Boolean, default=True)

class RouteStop(Base):
    __tablename__ = "route_stops"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    route_id: Mapped[int] = mapped_column(ForeignKey("routes.id"), index=True)
    stop_id: Mapped[int] = mapped_column(ForeignKey("stops.id"), index=True)
    sequence: Mapped[int] = mapped_column(Integer)
    scheduled_offset: Mapped[int] = mapped_column(Integer, default=0)

class Fare(Base):
    __tablename__ = "fares"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    route_id: Mapped[int] = mapped_column(ForeignKey("routes.id"), index=True)
    category: Mapped[str] = mapped_column(String(24), default="ordinary")
    from_stage: Mapped[int] = mapped_column(Integer, default=1)
    to_stage: Mapped[int] = mapped_column(Integer, default=10)
    amount: Mapped[float] = mapped_column(Float)

class CrowdReport(Base):
    __tablename__ = "crowd_reports"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    route_id: Mapped[int] = mapped_column(ForeignKey("routes.id"), index=True)
    stop_id: Mapped[int] = mapped_column(ForeignKey("stops.id"), index=True)
    hour: Mapped[int] = mapped_column(Integer)
    rating: Mapped[str] = mapped_column(String(24))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)

class Alert(Base):
    __tablename__ = "alerts"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name_en: Mapped[str] = mapped_column(String(160))
    name_kn: Mapped[str | None] = mapped_column(String(160), nullable=True)
    name_hi: Mapped[str | None] = mapped_column(String(160), nullable=True)
    message_en: Mapped[str] = mapped_column(String(500))
    message_kn: Mapped[str | None] = mapped_column(String(500), nullable=True)
    message_hi: Mapped[str | None] = mapped_column(String(500), nullable=True)
    route_id: Mapped[int | None] = mapped_column(ForeignKey("routes.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

class AssistantFeedback(Base):
    __tablename__ = "assistant_feedback"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    session_id: Mapped[str] = mapped_column(String(80), index=True)
    question: Mapped[str] = mapped_column(String(500))
    helpful: Mapped[bool] = mapped_column(Boolean)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

class AssistantUnanswered(Base):
    __tablename__ = "assistant_unanswered"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    session_id: Mapped[str] = mapped_column(String(80), index=True)
    question: Mapped[str] = mapped_column(String(500))
    language: Mapped[str] = mapped_column(String(8), default="en")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
