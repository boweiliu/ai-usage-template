"""Shared Pydantic base models for ai-usage (no monorepo dependencies)."""

from pydantic import BaseModel, ConfigDict


class FrozenModel(BaseModel):
    """Immutable Pydantic model with strict field checking."""

    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
        arbitrary_types_allowed=True,
    )
