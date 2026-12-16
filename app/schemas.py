import re
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator


class RegisterIn(BaseModel):
    username: str = Field(min_length=3, max_length=32)
    password: str = Field(min_length=4, max_length=128)

    @field_validator("username")
    @classmethod
    def normalize_username(cls, value: str) -> str:
        cleaned = value.strip().lower()
        if not re.fullmatch(r"[a-z0-9_\-]{3,32}", cleaned):
            raise ValueError("имя: только латиница, цифры, _ и -, от 3 до 32 символов")
        return cleaned


class LoginIn(BaseModel):
    username: str
    password: str

    @field_validator("username")
    @classmethod
    def normalize_username(cls, value: str) -> str:
        return value.strip().lower()


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserOut(BaseModel):
    id: int
    username: str


class MediaOut(BaseModel):
    id: int
    external_id: str
    title: str
    year: str | None
    type: str
    runtime_minutes: int | None
    episode_count: int | None
    avg_episode_minutes: int | None
    poster: str | None


class SearchHit(BaseModel):
    external_id: str
    title: str
    year: str | None
    type: str
    poster: str | None = None


class QueueCreate(BaseModel):
    external_id: str | None = None
    title: str | None = Field(default=None, max_length=300)
    year: str | None = Field(default=None, max_length=16)
    type: Literal["movie", "series"] | None = None
    runtime_minutes: int | None = Field(default=None, ge=1, le=20000)
    episode_count: int | None = Field(default=None, ge=1, le=20000)
    avg_episode_minutes: int | None = Field(default=None, ge=1, le=1000)

    @model_validator(mode="after")
    def check_source(self):
        if self.external_id:
            if not re.fullmatch(r"tt\d{4,}", self.external_id):
                raise ValueError("external_id: нужен идентификатор IMDb вида tt1234567")
            return self
        if not self.title or not self.title.strip():
            raise ValueError("укажите фильм из поиска (external_id) или название для ручного добавления")
        if self.type is None:
            raise ValueError("для ручного добавления укажите тип: movie или series")
        self.title = self.title.strip()
        return self


class QueuePatch(BaseModel):
    status: Literal["planned", "watching", "done"] | None = None
    progress_episode: int | None = Field(default=None, ge=0, le=20000)
    progress_minutes: int | None = Field(default=None, ge=0, le=20000)
    runtime_minutes: int | None = Field(default=None, ge=1, le=20000)
    episode_count: int | None = Field(default=None, ge=1, le=20000)
    avg_episode_minutes: int | None = Field(default=None, ge=1, le=1000)


class ReorderIn(BaseModel):
    ids: list[int] = Field(min_length=1)


class QueueItemOut(BaseModel):
    id: int
    position: int
    status: str
    progress_episode: int
    progress_minutes: int
    runtime_minutes: int | None
    episode_count: int | None
    avg_episode_minutes: int | None
    remaining_minutes: int | None
    plannable: bool
    plan_error: str | None
    media: MediaOut


class PlanIn(BaseModel):
    available_minutes: int = Field(ge=0, le=100000)


class SegmentOut(BaseModel):
    queue_item_id: int | None
    title: str
    kind: str
    minutes: int
    completes_item: bool
    partial: bool
    full_episodes: int | None
    partial_episode_minutes: int | None
    description: str


class PlanOut(BaseModel):
    available_minutes: int
    unused_minutes: int
    total_remaining_minutes: int
    fits_in_session: bool
    message: str
    segments: list[SegmentOut]


class SummaryItemOut(BaseModel):
    queue_item_id: int | None
    title: str
    remaining_minutes: int


class SummaryOut(BaseModel):
    total_remaining_minutes: int
    items: list[SummaryItemOut]
