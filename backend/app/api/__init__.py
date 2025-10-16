"""
Main API Router Configuration

This module configures the main API routes.
"""

from fastapi import APIRouter
from . import routes
from . import ai
from . import ai_assist

# Create main API router
router = APIRouter()

# Include legacy routes
router.include_router(routes.router, tags=["Legacy API"])

# Include AI-related routers
router.include_router(ai.router, prefix="", tags=["AI"])
router.include_router(ai_assist.router, prefix="/api", tags=["AI Assistant"])
