"""
Main Application Entry Point

This module serves as the main entry point for the DevSimDienst FastAPI application.
It initializes the FastAPI instance, configures middleware for CORS handling,
and includes all the API routes from the routes module.

The application is designed to handle cross-origin requests from frontend applications
and provides a RESTful API for the project management system.
"""

# Import FastAPI framework and CORS middleware for handling cross-origin requests
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Import models to ensure Alembic can detect them
from .models import *

# Import the main API routes module that contains all endpoint definitions
# TODO: Update to use new API structure when routes are separated
from .api.routes import router

# Import environment variable handling
import os
from dotenv import load_dotenv

# Load environment variables from .env file for configuration
load_dotenv()

# Create the main FastAPI application instance
# This is the core application object that handles all HTTP requests
app = FastAPI()

# Define allowed origins for CORS (Cross-Origin Resource Sharing)
# These are the frontend URLs that are allowed to make requests to this backend
origins = [
    "http://localhost:3000",    # React development server (default port)
    "http://localhost:5173",    # Vite development server (default port)
    "http://localhost:8080",    # Alternative development port
    "http://127.0.0.1:3000",    # Localhost alternative notation
    "http://127.0.0.1:5173",    # Vite with alternative localhost notation
    "http://127.0.0.1:8080",    # Alternative port with alternative localhost notation
    "*"  # Allow all origins in development (I need to remove this in production)
]

# Add CORS middleware to the application
# This middleware handles cross-origin requests and allows frontend applications
# to communicate with this backend API from different domains/ports
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,          # List of allowed origins (frontend URLs)
    allow_credentials=True,         # Allow cookies and authentication headers
    allow_methods=["*"],            # Allow all HTTP methods (GET, POST, PUT, DELETE, etc.)
    allow_headers=["*"],            # Allow all HTTP headers
)

# Include the main API router that contains all the application endpoints
# This connects all the route definitions from the routes module to the main app
app.include_router(router)

# Log successful startup message
# This helps confirm that the backend has started correctly
# Note: I avoid logging sensitive information like API keys or database URLs
print("Backend started successfully")