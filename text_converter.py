#!/usr/bin/env python3

import logging
from pathlib import Path


logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class ValidationError(Exception):
    """Custom exception for validation errors."""
    pass


class ConversionError(Exception):
    """Custom exception for conversion errors."""
    pass


class FileValidator:
    """Validates file paths and extensions."""
    
    @staticmethod
    def validate_input_path(path: str | Path) -> Path:
        path = Path(path)
        if not path.exists():
            raise ValidationError(f"Input path does not exist: {path}")
        return path
    
    @staticmethod
    def validate_txt_extension(path: Path) -> None:
        if path.suffix.lower() != '.txt':
            raise ValidationError(f"File must have .txt extension. Got: {path.suffix}")
    
    @staticmethod
    def ensure_output_directory(output_path: Path) -> None:
        output_path.parent.mkdir(parents=True, exist_ok=True)