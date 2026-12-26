from typing import Any, Literal
from pydantic import BaseModel, Field, ConfigDict

Category = Literal["students", "farmers", "housing", "jobs"]


class LocationInput(BaseModel):
    state: str | None = None
    district: str | None = None


class CitizenProfile(BaseModel):
    model_config = ConfigDict(extra="allow")
    preferred_name: str | None = None
    preferred_language: str = "en"
    state: str | None = None
    district: str | None = None
    age_range: str | None = None
    occupation: str | None = None
    education_level: str | None = None
    income_range: str | None = None
    category_details: dict[str, Any] = Field(default_factory=dict)


class DiscoveryRequest(BaseModel):
    category: Category
    location: LocationInput = Field(default_factory=LocationInput)
    profile: CitizenProfile = Field(default_factory=CitizenProfile)
    language: str = "en"


class SearchRequest(BaseModel):
    keyword: str | None = None
    category: Category | None = None
    state: str | None = None
    district: str | None = None
    government_level: str | None = None
    scheme_status: str | None = None
    verified_only: bool = False
    limit: int = Field(default=20, ge=1, le=100)
    offset: int = Field(default=0, ge=0)


class AssistantRequest(BaseModel):
    message: str = Field(min_length=1, max_length=8000)
    language: str = "en"
    category: Category | None = None
    profile: CitizenProfile = Field(default_factory=CitizenProfile)
    conversation_id: str | None = None


class EligibilityRequest(BaseModel):
    scheme_id: str
    profile: CitizenProfile


class Envelope(BaseModel):
    success: bool = True
    message: str
    data: Any = None
    meta: dict[str, Any] = Field(default_factory=dict)


class GroundedAnswer(BaseModel):
    answer: str
    source_urls: list[str] = Field(default_factory=list)
