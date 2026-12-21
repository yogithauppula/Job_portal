"""Validators for uploaded files (strict PDF resume enforcement)."""
import os
from django.conf import settings
from django.core.exceptions import ValidationError


def validate_pdf_file(uploaded_file):
    """
    Validate that an uploaded file is a genuine PDF within size limits.
    Checks:
      1. File extension must be '.pdf'.
      2. File size must not exceed MAX_RESUME_SIZE_BYTES (5 MB).
      3. File header magic bytes must start with '%PDF-'.
    """
    if not uploaded_file:
        return

    ext = os.path.splitext(uploaded_file.name)[1].lower()
    if ext != ".pdf":
        raise ValidationError("Only PDF files (.pdf) are allowed for resumes.")

    max_bytes = getattr(settings, "MAX_RESUME_SIZE_BYTES", 5 * 1024 * 1024)
    max_mb = getattr(settings, "MAX_RESUME_SIZE_MB", 5)
    if uploaded_file.size > max_bytes:
        raise ValidationError(f"Resume file size cannot exceed {max_mb} MB.")

    # Verify PDF magic header without breaking Django's subsequent file read
    current_pos = uploaded_file.tell() if hasattr(uploaded_file, "tell") else 0
    try:
        uploaded_file.seek(0)
        header = uploaded_file.read(5)
    finally:
        uploaded_file.seek(current_pos)

    if header != b"%PDF-":
        raise ValidationError("The uploaded file is not a valid PDF document.")
