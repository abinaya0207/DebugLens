from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

Language = Literal["python", "java", "javascript", "typescript"]
Severity = Literal["error", "warning", "info"]
Context = Annotated[str, Field(max_length=3000)]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: str = Field(min_length=1, max_length=32000)
    language: Literal["auto", "python", "java", "javascript", "typescript"] = "auto"
    expected: Context = ""
    actual: Context = ""
    error: Context = ""
    trace: Context = ""
    level: Literal["beginner", "technical"] = "beginner"

    @field_validator("expected", "actual", "error", "trace")
    @classmethod
    def valid_context(cls, v):
        v.encode("utf8")
        return v

    ai: bool = False
    save_source: bool = False

    @field_validator("code")
    @classmethod
    def valid(cls, v):
        if (
            not v.strip()
            or "\0" in v
            or len(v.encode()) > 32000
            or len(v.splitlines()) > 1200
        ):
            raise ValueError("Use 1–32000 UTF-8 bytes and at most 1200 lines")
        return v


class Finding(BaseModel):
    title: str
    category: str
    severity: Severity
    line: int = Field(ge=1)
    column: int = Field(ge=1)
    snippet: str
    explanation: str
    action: str
    source: str
    rule: str


Text = Annotated[str, Field(min_length=1, max_length=1800)]


class Hypothesis(BaseModel):
    symptom: Text
    cause: Text
    fix: Text
    alternative: Text
    line: int | None = Field(ge=1, le=1200)


class Case(BaseModel):
    kind: Literal["normal", "edge", "boundary", "invalid", "empty", "exception"]
    inputs: Text
    expected: Text


class CostComparison(BaseModel):
    original_time: Text
    original_space: Text
    corrected_time: Text
    corrected_space: Text


class Advice(BaseModel):
    hypotheses: list[Hypothesis] = Field(max_length=12)
    corrected: str = Field(min_length=1, max_length=32000)
    changes: list[Text] = Field(min_length=1, max_length=20)
    cases: list[Case] = Field(min_length=6, max_length=18)
    tests: str = Field(min_length=1, max_length=16000)
    optimization: Text
    # Older saved reports include only the optimization paragraph.
    costs: CostComparison | None = None

    @field_validator("cases")
    @classmethod
    def coverage(cls, v):
        if len({c.kind for c in v}) != 6:
            raise ValueError("Incomplete tests")
        return v


class GeminiAdvice(Advice):
    costs: CostComparison


class Complexity(BaseModel):
    time: str
    space: str
    output_space: str = "Unknown"
    depth: int
    explanation: str
    suggestion: str


class Result(BaseModel):
    id: str
    created: datetime
    language: Language
    findings: list[Finding]
    complexity: Complexity
    score: int
    deductions: dict[str, int]
    complete: bool = True
    engines: list[str]
    notices: list[str]
    advice: Advice | None = None
    corrected: str | None = None
    changes: list[str] = []
    code: str | None = None


class Credentials(BaseModel):
    email: EmailStr
    password: str = Field(min_length=12, max_length=128)


class Preferences(BaseModel):
    theme: Literal["dark", "light"] = "dark"
    font: int = Field(default=14, ge=11, le=22)
    level: Literal["beginner", "technical"] = "beginner"


class Profile(BaseModel):
    email: str
    preferences: Preferences


class Session(Profile):
    token: str


class Summary(BaseModel):
    id: str
    created: datetime
    language: Language
    score: int
    total: int
    errors: int
    saved: bool
    frequent: str
    complete: bool = True
