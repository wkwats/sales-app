"""
Utility functions for payment service.
"""
import secrets
import hashlib
from datetime import datetime, timezone, timedelta
from typing import Optional

def generate_reference_code(prefix: str = "REF") -> str:
    """
    Generate a unique reference code for manual payments.
    Format: REF-XXXXX (where XXXXX is random alphanumeric)
    """
    random_part = secrets.token_urlsafe(8).upper().replace("-", "").replace("_", "")[:8]
    return f"{prefix}-{random_part}"

def calculate_expires_at(minutes: int = 30) -> datetime:
    """Calculate expiration time (default 30 minutes from now)."""
    return datetime.now(timezone.utc) + timedelta(minutes=minutes)

def format_phone_number(phone: str) -> str:
    """
    Format phone number to standard format (254XXXXXXXXX).
    Handles various input formats.
    """
    # Remove all non-digit characters
    digits = "".join(filter(str.isdigit, phone))
    
    # Handle different formats
    if digits.startswith("254"):
        return digits
    elif digits.startswith("0"):
        # Convert 07XXXXXXXX to 2547XXXXXXXX
        return "254" + digits[1:]
    elif len(digits) == 9:
        # Assume it's missing country code
        return "254" + digits
    else:
        # Return as-is if already formatted
        return digits

