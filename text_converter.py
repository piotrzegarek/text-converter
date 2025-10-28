#!/usr/bin/env python3

import logging
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from pathlib import Path

import chardet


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


class ProgressTracker:
    
    def __init__(self):
        self.current = 0
        self.total = 0
        self.start_time = 0
    
    def start(self, total: int) -> None:
        self.total = total
        self.current = 0
        self.start_time = time.time()
        logger.info(f"Starting conversion of {total} files...")
    
    def update(self, increment: int = 1) -> None:
        self.current += increment
        percentage = (self.current / self.total) * 100
        elapsed = time.time() - self.start_time
        logger.info(f"Progress: {self.current}/{self.total} ({percentage:.1f}%) - {elapsed:.1f}s")
    
    def finish(self) -> None:
        total_time = time.time() - self.start_time
        logger.info(f"Conversion completed in {total_time:.1f}s")


class TextFileConverter:

    FALLBACK_ENCODINGS = ['utf-8', 'utf-8-sig', 'latin1', 'cp1252']

    def __init__(
        self,
        input_path: str,
        output_path: str,
        max_workers: int = 4,
        progress_tracker: ProgressTracker | None = None
    ):
        """
        Initialize the TextFileConverter.
        
        Args:
            input_path: Path to input file or directory
            output_path: Path to output file or directory
            max_workers: Maximum number of workers for parallel processing
            progress_tracker: Custom progress tracker (optional)
        """
        self.input_path = FileValidator.validate_input_path(input_path)
        self.output_path = Path(output_path)
        self.max_workers = max_workers
        self.progress_tracker = progress_tracker or ProgressTracker()
        
        FileValidator.ensure_output_directory(self.output_path)
    
    def convert(self) -> ConversionResult | list[ConversionResult]:
        """
        Convert text file(s) to UTF-8 encoding.
        """
        if self.input_path.is_file():
            FileValidator.validate_txt_extension(self.input_path)
            return self._convert_file(self.input_path, self.output_path)
        else:  # is_dir()
            return self._convert_batch()

    def _convert_file(
        self,
        input_file: Path,
        output_file: Path,
    ) -> ConversionResult:
        """
        Universal function to convert a single file to UTF-8.
        """
        start_time = time.time()
        try:
            content, original_encoding = self._read_file_with_fallback(input_file)
            
            FileValidator.ensure_output_directory(output_file)
            
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write(content)
            
            processing_time = time.time() - start_time
            file_size = input_file.stat().st_size
            
            logger.info(f"Successfully converted: {input_file} -> {output_file} (from {original_encoding})")
            
            return ConversionResult(
                input_path=input_file,
                output_path=output_file,
                success=True,
                processing_time=processing_time,
                file_size=file_size,
                original_encoding=original_encoding
            )
            
        except Exception as e:
            error_msg = f"Failed to convert {input_file}: {str(e)}"
            logger.error(error_msg)
            return ConversionResult(
                input_path=input_file,
                output_path=output_file,
                success=False,
                error_message=error_msg,
                processing_time=time.time() - start_time
            )

    def _convert_batch(self) -> list[ConversionResult]:
        txt_files = self._get_txt_files()
        results = []
        if not txt_files:
            logger.warning(f"No .txt files found in {self.input_path}")
            return results
        
        logger.info(f"Found {len(txt_files)} .txt files to convert")
        self.progress_tracker.start(len(txt_files))
        
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            future_to_file = {
                executor.submit(self._convert_single_file_in_batch, file_path): file_path
                for file_path in txt_files
            }
            
            for future in as_completed(future_to_file):
                result = future.result()
                results.append(result)
                self.progress_tracker.update()
        
        self.progress_tracker.finish()
        return results

    def _convert_single_file_in_batch(self, input_file: Path) -> ConversionResult:
        """Convert a single file within batch operation."""
        relative_path = input_file.relative_to(self.input_path)
        output_file = self.output_path / relative_path
        return self._convert_file(input_file, output_file)

    def _get_txt_files(self) -> list[Path]:
        """Get all .txt files from input directory."""
        txt_files = []
        for file_path in self.input_path.rglob('*.txt'):
            if file_path.is_file() and file_path.suffix.lower() == '.txt':
                txt_files.append(file_path)
        return sorted(txt_files)

    def _read_file_with_fallback(self, file_path: Path) -> tuple[str, str]:
        """
        Detect the encoding of a text file.
        """
        with open(file_path, 'rb') as f:
            raw_data = f.read()
        try:
            detected = chardet.detect(raw_data)
            encoding = detected.get('encoding')
            confidence = detected.get('confidence')
            
            logger.debug(f"Detected encoding: {encoding} (confidence: {confidence:.2f})")
            
            # Try fallback encodings if confidence is low
            if confidence and confidence < 0.7:
                logger.warning(f"Low confidence ({confidence:.2f}) for encoding {encoding} in file {file_path}")
                return self._try_fallback_encodings(raw_data, file_path)
            
            try:
                content = raw_data.decode(encoding, errors='replace')
                logger.debug(f"Successfully read {file_path} with detected encoding: {encoding}")
                return content, encoding
            except (UnicodeDecodeError, UnicodeError):
                logger.warning(f"Failed to decode {file_path} with detected encoding {encoding}, trying fallbacks")
                return self._try_fallback_encodings(raw_data, file_path)
            
        except Exception as e:
            raise ConversionError(f"Cannot read file {file_path}: {str(e)}")
    
    
    def _try_fallback_encodings(self, raw_data: bytes, file_path: Path) -> tuple[str, str]:
        """Try common fallback encodings."""
        for fallback_encoding in self.FALLBACK_ENCODINGS:
            try:
                content = raw_data.decode(fallback_encoding, errors='replace')
                logger.info(f"Successfully read {file_path} with fallback encoding: {fallback_encoding}")
                return content, fallback_encoding
            except (UnicodeDecodeError, UnicodeError):
                continue
        
        content = raw_data.decode('utf-8', errors='replace')
        logger.warning(f"Used UTF-8 with replacement characters for {file_path}")
        return content, 'utf-8'
    
    def get_conversion_stats(self, results: list[ConversionResult]) -> BatchConversionStats:
        total_files = len(results)
        successful = sum(1 for r in results if r.success)
        failed = total_files - successful
        total_time = sum(r.processing_time for r in results)
        total_size = sum(r.file_size for r in results)
        
        return BatchConversionStats(
            total_files=total_files,
            successful=successful,
            failed=failed,
            total_time=total_time,
            total_size=total_size
        )


def main():
    """
    Command-line interface for the TextFileConverter.
    
    Usage:
        python text_converter.py <input_path> <output_path>
    """
    if len(sys.argv) != 3:
        print("Usage: python text_converter.py <input_path> <output_path>")
        print("Examples:")
        print("  python text_converter.py input.txt output.txt")
        print("  python text_converter.py ./input_dir ./output_dir")
        sys.exit(1)
    
    input_path = sys.argv[1]
    output_path = sys.argv[2]
    
    try:
        converter = TextFileConverter(
            input_path=input_path,
            output_path=output_path,
            max_workers=4
        )
        results = converter.convert()
        
        if isinstance(results, ConversionResult):
            if results.success:
                print(f"Successfully converted: {results.input_path} -> {results.output_path}")
                print(f" - Processing time: {results.processing_time:.2f}s")
                print(f" - File size: {results.file_size} bytes")
                print(f" - Original encoding: {results.original_encoding}")
            else:
                print(f"Conversion failed: {results.error_message}")
                sys.exit(1)
        else:
            stats = converter.get_conversion_stats(results)
            print(f"\n Conversion Summary:")
            print(f" - Total files: {stats.total_files}")
            print(f" - Successful: {stats.successful}")
            print(f" - Failed: {stats.failed}")
            print(f" - Total time: {stats.total_time:.2f}s")
            print(f" - Total size: {stats.total_size:,} bytes")
            
            successful_files = [r for r in results if r.success]
            if successful_files:
                encodings = {}
                for result in successful_files:
                    encoding = result.original_encoding or 'unknown'
                    encodings[encoding] = encodings.get(encoding, 0) + 1
                
                print(f"\n Encoding Summary:")
                for encoding, count in encodings.items():
                    print(f" - {encoding}: {count} files")
            
            failed_files = [r for r in results if not r.success]
            if failed_files:
                print(f"\n Failed files:")
                for result in failed_files:
                    print(f" - {result.input_path}: {result.error_message}")
                sys.exit(1)
            else:
                print(f"\n All files converted successfully!")
        
    except Exception as e:
        logger.error(f"Conversion failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
