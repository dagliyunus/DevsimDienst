"""
File Upload and Management Service

This module provides secure file upload, storage, and access functionality for the
project management system. It handles file validation, secure filename generation,
and access control for uploaded files in chat messages and project attachments.

The service implements multiple security measures including file type validation,
size limits, secure filename generation, and JWT-based access tokens for file downloads.
It prevents common security vulnerabilities like path traversal attacks and malicious file uploads.
"""

import os
import uuid
import hashlib
import mimetypes
from pathlib import Path
from typing import List, Optional
from fastapi import UploadFile, HTTPException
import aiofiles
from datetime import datetime, timedelta
import jwt
from ..core.security import SECRET_KEY

# =============================================================================
# CONFIGURATION AND SECURITY SETTINGS
# =============================================================================

# File upload configuration
UPLOAD_DIR = Path("uploads/chat")  # Base directory for file uploads
MAX_FILE_SIZE = 10 * 1024 * 1024  # Maximum file size: 10MB

# Allowed file extensions for upload
# These extensions are considered safe and useful for project collaboration
ALLOWED_EXTENSIONS = {
    # Image files - commonly used in project documentation
    '.jpg', '.jpeg', '.png', '.gif', '.webp', '.svg',
    
    # Document files - project documentation and reports
    '.pdf', '.doc', '.docx', '.txt', '.rtf',
    
    # Spreadsheet files - project data and analysis
    '.xls', '.xlsx', '.csv',
    
    # Presentation files - project presentations
    '.ppt', '.pptx',
    
    # Archive files - compressed project files
    '.zip', '.rar', '.7z',
    
    # Code files - source code and configuration files
    '.js', '.ts', '.jsx', '.tsx', '.py', '.java', '.cpp', '.c', '.html', '.css', '.json', '.xml',
    
    # Other useful files
    '.md', '.log'  # Markdown documentation and log files
}

# Blocked file extensions for security
# These extensions are blocked to prevent execution of malicious code
BLOCKED_EXTENSIONS = {
    # Executable files - can contain malicious code
    '.exe', '.bat', '.cmd', '.com', '.scr', '.pif', '.vbs', '.js', '.jar', '.msi',
    
    # System files - can be used for system manipulation
    '.dll', '.sys', '.drv', '.ocx', '.cpl', '.reg', '.inf', '.ini'
}

class FileService:
    """
    Secure file upload and management service.
    
    This class provides comprehensive file handling functionality including
    validation, secure storage, and access control. It implements multiple
    security measures to prevent common file upload vulnerabilities.
    """
    
    def __init__(self):
        """
        Initialize the file service and create upload directory.
        
        Creates the base upload directory if it doesn't exist and sets up
        the file service for secure file operations.
        """
        self.upload_dir = UPLOAD_DIR
        self.upload_dir.mkdir(parents=True, exist_ok=True)  # Create directory structure
    
    def generate_secure_filename(self, original_filename: str) -> str:
        """
        Generate a secure filename to prevent path traversal attacks.
        
        This method validates file extensions and generates unique filenames
        to prevent security vulnerabilities like path traversal and file
        overwrite attacks.
        
        Args:
            original_filename: The original filename from the upload
            
        Returns:
            str: A secure, unique filename with the original extension
            
        Raises:
            HTTPException: 400 if file type is blocked or not supported
            
        Note:
            The generated filename uses UUID to ensure uniqueness and prevent
            conflicts between different uploads.
        """
        # Extract and validate file extension
        ext = Path(original_filename).suffix.lower()
        
        # Check if extension is in the blocked list (security check)
        if ext in BLOCKED_EXTENSIONS:
            raise HTTPException(status_code=400, detail=f"File type {ext} is not allowed for security reasons")
        
        # Check if extension is in the allowed list
        if ext not in ALLOWED_EXTENSIONS:
            raise HTTPException(status_code=400, detail=f"File type {ext} is not supported")
        
        # Generate unique filename using UUID to prevent conflicts
        unique_id = str(uuid.uuid4())
        return f"{unique_id}{ext}"
    
    def validate_file(self, file: UploadFile) -> None:
        """
        Validate uploaded file for security and compatibility.
        
        This method performs comprehensive validation including file size,
        extension, and MIME type checking to ensure uploaded files are safe
        and supported by the system.
        
        Args:
            file: FastAPI UploadFile object to validate
            
        Raises:
            HTTPException: 400 if file fails validation checks
            
        Note:
            This validation happens before file storage to prevent
            malicious files from being saved to the system.
        """
        # Check file size limit
        if hasattr(file, 'size') and file.size > MAX_FILE_SIZE:
            raise HTTPException(status_code=400, detail=f"File size exceeds maximum limit of {MAX_FILE_SIZE // (1024*1024)}MB")
        
        # Validate file extension
        filename = file.filename or ""
        ext = Path(filename).suffix.lower()
        
        # Security check: reject blocked file types
        if ext in BLOCKED_EXTENSIONS:
            raise HTTPException(status_code=400, detail=f"File type {ext} is not allowed for security reasons")
        
        # Check if file type is supported
        if ext not in ALLOWED_EXTENSIONS:
            raise HTTPException(status_code=400, detail=f"File type {ext} is not supported")
        
        # Additional MIME type validation
        mime_type, _ = mimetypes.guess_type(filename)
        if mime_type and mime_type.startswith('application/octet-stream'):
            # Reject files with generic binary MIME type (could be malicious)
            raise HTTPException(status_code=400, detail="File type could not be determined")
    
    async def save_file(self, file: UploadFile, project_id: str) -> dict:
        """
        Save uploaded file securely with project-specific organization.
        
        This method validates the file, generates a secure filename, and saves
        it to a project-specific directory. It includes additional size validation
        during the upload process to prevent abuse.
        
        Args:
            file: FastAPI UploadFile object to save
            project_id: Project identifier for organizing files
            
        Returns:
            dict: File metadata including filename, path, size, and MIME type
            
        Raises:
            HTTPException: 400 if file validation fails or size limit exceeded
            
        Note:
            Files are organized by project ID to maintain separation between
            different projects and prevent unauthorized access.
        """
        # Validate file before processing
        self.validate_file(file)
        
        # Generate secure filename to prevent security issues
        secure_filename = self.generate_secure_filename(file.filename or "")
        
        # Create project-specific directory for file organization
        project_dir = self.upload_dir / project_id
        project_dir.mkdir(exist_ok=True)
        
        # Construct full file path
        file_path = project_dir / secure_filename
        
        # Save file in chunks to handle large files efficiently
        file_size = 0
        async with aiofiles.open(file_path, 'wb') as f:
            while chunk := await file.read(8192):  # Read in 8KB chunks
                await f.write(chunk)
                file_size += len(chunk)
        
        # Final size validation after upload (double-check)
        if file_size > MAX_FILE_SIZE:
            # Clean up oversized file to prevent storage abuse
            file_path.unlink(missing_ok=True)
            raise HTTPException(status_code=400, detail=f"File size exceeds maximum limit of {MAX_FILE_SIZE // (1024*1024)}MB")
        
        # Return file metadata for database storage
        return {
            "filename": secure_filename,
            "original_filename": file.filename or "",
            "file_path": str(file_path),
            "file_size": file_size,
            "mime_type": file.content_type or "application/octet-stream"
        }
    
    def generate_access_token(self, file_id: str, user_id: str, expires_in: int = 3600) -> str:
        """
        Generate secure access token for file download authorization.
        
        This method creates a JWT token that authorizes a specific user to
        download a specific file for a limited time period.
        
        Args:
            file_id: Unique identifier for the file
            user_id: User requesting access to the file
            expires_in: Token expiration time in seconds (default: 1 hour)
            
        Returns:
            str: JWT token for file access authorization
            
        Note:
            The token includes file and user information to ensure only
            authorized users can access specific files.
        """
        payload = {
            "file_id": file_id,
            "user_id": user_id,
            "exp": datetime.utcnow() + timedelta(seconds=expires_in)  # Token expiration
        }
        return jwt.encode(payload, SECRET_KEY, algorithm="HS256")
    
    def verify_access_token(self, token: str) -> dict:
        """
        Verify file access token and extract payload information.
        
        This method validates a JWT token and returns the payload containing
        file and user information for access control.
        
        Args:
            token: JWT token to verify
            
        Returns:
            dict: Token payload containing file_id, user_id, and expiration
            
        Raises:
            HTTPException: 401 if token is invalid or expired
            
        Note:
            This method handles both expired tokens and malformed tokens
            with appropriate error messages.
        """
        try:
            payload = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
            return payload
        except jwt.ExpiredSignatureError:
            raise HTTPException(status_code=401, detail="File access token has expired")
        except jwt.InvalidTokenError:
            raise HTTPException(status_code=401, detail="Invalid file access token")
    
    def get_file_path(self, project_id: str, filename: str) -> Path:
        """
        Get the file path for a specific file in a project.
        
        This method constructs the file path based on project organization
        and filename for file retrieval operations.
        
        Args:
            project_id: Project identifier
            filename: Secure filename of the file
            
        Returns:
            Path: Full file path for the requested file
        """
        return self.upload_dir / project_id / filename
    
    def delete_file(self, file_path: str) -> bool:
        """
        Delete file from storage system.
        
        This method safely removes files from the storage system with
        error handling to prevent application crashes.
        
        Args:
            file_path: Path to the file to delete
            
        Returns:
            bool: True if file was deleted successfully, False otherwise
            
        Note:
            This method uses missing_ok=True to prevent errors if the file
            doesn't exist, which can happen in concurrent operations.
        """
        try:
            Path(file_path).unlink(missing_ok=True)
            return True
        except Exception:
            return False

# Global file service instance
# This instance is shared across the application for consistent file handling
file_service = FileService()
