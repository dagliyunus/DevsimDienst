"""
Base model and common imports for all database models.
"""

from sqlalchemy import Column, Integer, String, DateTime, Boolean, Text, ForeignKey, Table
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID, JSON, ENUM
from sqlalchemy.sql import func
from datetime import datetime
import uuid

# Import Base from database to avoid conflicts
from ..core.database import Base

# Common imports for all models
__all__ = [
    "Base",
    "Column", 
    "Integer",
    "String", 
    "DateTime",
    "Boolean",
    "Text",
    "ForeignKey",
    "Table",
    "relationship",
    "UUID",
    "JSON",
    "ENUM",
    "func",
    "datetime",
    "uuid"
]
