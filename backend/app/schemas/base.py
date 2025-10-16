"""
Base Pydantic schemas and utilities.

This module contains base classes and utilities for all Pydantic schemas.
"""

from pydantic import BaseModel as PydanticBaseModel, ConfigDict
from typing import Optional, Any
from datetime import datetime
import uuid

class BaseModel(PydanticBaseModel):
    """Base Pydantic model with common configuration."""
    
    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        json_encoders={
            datetime: lambda v: v.isoformat(),
            uuid.UUID: lambda v: str(v)
        }
    )

class CamelModel(PydanticBaseModel):
    """Base model that converts snake_case to camelCase for JSON responses."""
    
    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        alias_generator=lambda string: ''.join(word.capitalize() if i > 0 else word for i, word in enumerate(string.split('_'))),
        json_encoders={
            datetime: lambda v: v.isoformat(),
            uuid.UUID: lambda v: str(v)
        }
    )
