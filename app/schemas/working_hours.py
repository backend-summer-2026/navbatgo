"""Haftalik ish vaqti (`WorkingHours`) Pydantic v2 sxemalari."""

from datetime import time

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class WorkingHoursDayInput(BaseModel):
    """Haftaning bitta kuni uchun ish vaqti kirish sxemasi (BR-16)."""

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "examples": [
                {
                    "weekday": 0,
                    "start_time": "09:00",
                    "end_time": "18:00",
                    "is_day_off": False,
                }
            ]
        },
    )

    weekday: int = Field(ge=0, le=6)
    start_time: time | None = None
    end_time: time | None = None
    is_day_off: bool = False

    @model_validator(mode="after")
    def validate_times(self) -> "WorkingHoursDayInput":
        """Ish kunida `end_time > start_time`, dam olish kunida vaqtlar `None` bo‘lishini ta’minlaydi."""
        if self.is_day_off:
            self.start_time = None
            self.end_time = None
            return self

        if self.start_time is None or self.end_time is None:
            raise ValueError("Ish kunida `start_time` va `end_time` kiritilishi majburiy.")
        if self.end_time <= self.start_time:
            raise ValueError("Tugash vaqti boshlanish vaqtidan keyin bo‘lishi kerak.")
        return self


class WorkingHoursUpdate(BaseModel):
    """Butun hafta ish vaqtini bir so‘rovda saqlash (`PUT /api/v1/provider/working-hours`)."""

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "examples": [
                {
                    "days": [
                        {"weekday": 0, "start_time": "09:00", "end_time": "18:00", "is_day_off": False},
                        {"weekday": 1, "start_time": "09:00", "end_time": "18:00", "is_day_off": False},
                        {"weekday": 2, "start_time": "09:00", "end_time": "18:00", "is_day_off": False},
                        {"weekday": 3, "start_time": "09:00", "end_time": "18:00", "is_day_off": False},
                        {"weekday": 4, "start_time": "09:00", "end_time": "18:00", "is_day_off": False},
                        {"weekday": 5, "start_time": "10:00", "end_time": "15:00", "is_day_off": False},
                        {"weekday": 6, "start_time": None, "end_time": None, "is_day_off": True},
                    ]
                }
            ]
        },
    )

    days: list[WorkingHoursDayInput] = Field(min_length=7, max_length=7)

    @field_validator("days", mode="after")
    @classmethod
    def validate_unique_seven_days(
        cls,
        value: list[WorkingHoursDayInput],
    ) -> list[WorkingHoursDayInput]:
        """Haftaning barcha 7 kuni (`0..6`) takrorsiz berilganini tekshiradi."""
        weekdays = [day.weekday for day in value]
        if set(weekdays) != set(range(7)):
            raise ValueError("Haftaning barcha 7 kuni (0..6) takrorsiz kiritilishi kerak.")
        return value


class WorkingHoursRead(BaseModel):
    """Haftalik ish vaqti javob sxemasi."""

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "examples": [
                {
                    "id": 1,
                    "weekday": 0,
                    "start_time": "09:00:00",
                    "end_time": "18:00:00",
                    "is_day_off": False,
                }
            ]
        },
    )

    id: int
    weekday: int
    start_time: time | None
    end_time: time | None
    is_day_off: bool
