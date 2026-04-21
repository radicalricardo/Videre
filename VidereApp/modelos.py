"""Modelos ORM (SQLAlchemy 2.x) para a base de dados Videre."""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import ForeignKey, Integer, String, DateTime, Float, JSON
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class Utilizador(Base):
    __tablename__ = "utilizadores"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    password: Mapped[str] = mapped_column(String(128), nullable=False)

    frames: Mapped[list["Frame"]] = relationship(back_populates="utilizador", cascade="all, delete")
    videos: Mapped[list["Video"]] = relationship(back_populates="utilizador", cascade="all, delete")
    streams: Mapped[list["StreamURL"]] = relationship(back_populates="utilizador", cascade="all, delete")


class StreamURL(Base):
    __tablename__ = "stream_urls"

    user_id: Mapped[int] = mapped_column(ForeignKey("utilizadores.id"), primary_key=True)
    videre_url: Mapped[str] = mapped_column(String(64), primary_key=True)

    utilizador: Mapped[Utilizador] = relationship(back_populates="streams")


class Frame(Base):
    __tablename__ = "frames"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    user_id: Mapped[int] = mapped_column(ForeignKey("utilizadores.id"), nullable=False)
    frame_path: Mapped[str] = mapped_column(String(256), nullable=False)

    utilizador: Mapped[Utilizador] = relationship(back_populates="frames")
    objetos: Mapped[list["ObjetoDetetado"]] = relationship(
        back_populates="frame", cascade="all, delete-orphan"
    )


class ObjetoDetetado(Base):
    __tablename__ = "objetos_detetados"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    frame_id: Mapped[int] = mapped_column(ForeignKey("frames.id", ondelete="CASCADE"), nullable=False)
    object_id: Mapped[int] = mapped_column(Integer, nullable=False)
    confianca: Mapped[float] = mapped_column(Float, nullable=False)
    top_left: Mapped[list[int]] = mapped_column(JSON, nullable=False)
    bottom_right: Mapped[list[int]] = mapped_column(JSON, nullable=False)

    frame: Mapped[Frame] = relationship(back_populates="objetos")


class Video(Base):
    __tablename__ = "videos"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    user_id: Mapped[int] = mapped_column(ForeignKey("utilizadores.id"), nullable=False)
    frame_path: Mapped[str] = mapped_column(String(256), nullable=False)

    utilizador: Mapped[Utilizador] = relationship(back_populates="videos")
    objetos: Mapped[list["ObjetoVideo"]] = relationship(
        back_populates="video", cascade="all, delete-orphan"
    )


class ObjetoVideo(Base):
    __tablename__ = "objetos_video"

    video_id: Mapped[int] = mapped_column(ForeignKey("videos.id", ondelete="CASCADE"), primary_key=True)
    object_id: Mapped[int] = mapped_column(Integer, primary_key=True)

    video: Mapped[Video] = relationship(back_populates="objetos")
