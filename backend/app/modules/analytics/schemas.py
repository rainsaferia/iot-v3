from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field, model_validator


class TimeRangeInput(BaseModel):
    start: datetime
    end: datetime

    @model_validator(mode="after")
    def validate_order(self) -> "TimeRangeInput":
        if self.start >= self.end:
            raise ValueError("start must be earlier than end")
        return self


class StatisticsRequest(BaseModel):
    device_id: UUID
    metric: str = Field(min_length=1, max_length=100)
    time_range: TimeRangeInput
    expected_samples: int | None = Field(default=None, gt=0)


class ComparePeriodsRequest(BaseModel):
    device_id: UUID
    metric: str = Field(min_length=1, max_length=100)
    period_a: TimeRangeInput
    period_b: TimeRangeInput
    aggregation: Literal["avg", "sum", "min", "max", "count"] = "avg"


class TrendRequest(BaseModel):
    device_id: UUID
    metric: str = Field(min_length=1, max_length=100)
    time_range: TimeRangeInput
