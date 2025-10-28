#!/usr/bin/env python3

import logging
from dataclasses import dataclass
from pathlib import Path


logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class ValidationError(Exception):
    pass


class ConversionError(Exception):
    pass


@dataclass
class ConversionResult:
    """Result of a conversion operation."""
    input_path: Path
    output_path: Path
    success: bool = False
    processing_time: float = 0.0
    file_size: int = 0
    original_encoding: str | None = None
    error_message: str | None = None


@dataclass
class BatchConversionStats:
    """Statistics for batch conversion."""
    total_files: int
    successful: int
    failed: int
    total_time: float
    total_size: int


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