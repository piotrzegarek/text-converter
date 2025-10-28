# UTF-8 Text File Converter

## Features

- **Single file conversion** - Convert individual `.txt` files to UTF-8
- **Batch processing** - Convert entire directories with multiple `.txt` files
- **Intelligent encoding detection** - Uses `chardet` library to detect original encoding
- **Parallel processing** - Multi-threaded batch conversion for better performance
- **Progress tracking** - Real-time progress updates for batch operations
- **Comprehensive error handling** - Detailed error messages and graceful failure handling

## Requirements

- Docker
- Make
- Python 3.11 (included in Docker image)

## Quick start

To quickly run the script on given file or fileset use:

```bash
make convert input=input.txt output=output.txt
```

Script will build the image and run the container before executing script.

## Common commands

### 1. Build and Run

```bash
# Build Docker image and start container
make run
```

### 2. Convert Files

#### Convert Files

```bash
# Single file
make convert input=input.txt output=output.txt

# Directory (batch)
make convert input=./input_dir output=./output_dir
```

### 3. Stop Container

```bash
make stop
```

## Usage Examples

### Convert a single file

```bash
make convert input=document.txt output=document_utf8.txt
```

### Convert all .txt files in a directory

```bash
make convert input=./documents output=./converted_documents
```

### Manual Docker commands

```bash
# Convert single file
docker exec text-converter-container python text_converter.py "/app/input.txt" "/app/output.txt"

# Convert directory
docker exec text-converter-container python text_converter.py "/app/input_dir" "/app/output_dir"
```

## Makefile Commands

| Command                                   | Description                              |
| ----------------------------------------- | ---------------------------------------- |
| `make build`                              | Build Docker image                       |
| `make run`                                | Start container (builds image if needed) |
| `make stop`                               | Stop and remove container                |
| `make clean`                              | Remove Docker image and container        |
| `make convert input=<path> output=<path>` | Convert file or directory                |
| `make help`                               | Show help message                        |

## Supported File Types

- **Input**: Only `.txt` files
- **Output**: UTF-8 encoded `.txt` files

## Error Handling

The application provides detailed error messages for:

- Invalid file paths
- Unsupported file extensions
- Encoding detection failures
- File permission issues
- Directory creation problems

## Performance

- **Single file**: Optimized for individual file conversion
- **Batch processing**: Uses ThreadPoolExecutor for parallel I/O operations
- **Default workers**: 4 concurrent threads (configurable)
