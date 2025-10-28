.PHONY: build run stop clean convert-single convert-batch help

IMAGE_NAME = text-converter
CONTAINER_NAME = text-converter-container

build:
	@echo "$(INFO)Building Docker image...$(NC)"
	@docker build -t $(IMAGE_NAME) .
	@echo "$(SUCCESS)Docker image built successfully$(NC)"

run:
	@if ! docker image inspect $(IMAGE_NAME) >/dev/null 2>&1; then \
		echo "$(INFO)Image not found. Building...$(NC)"; \
		$(MAKE) build; \
	fi
	@if docker ps --format '{{.Names}}' | grep -q "^$(CONTAINER_NAME)$$"; then \
		echo "$(INFO)Container already running$(NC)"; \
	else \
		echo "$(INFO)Starting container...$(NC)"; \
		docker stop $(CONTAINER_NAME) 2>/dev/null || true; \
		docker rm $(CONTAINER_NAME) 2>/dev/null || true; \
		docker run -d --name $(CONTAINER_NAME) \
			-v "$(shell pwd):/app" \
			$(IMAGE_NAME) tail -f /dev/null; \
		echo "$(SUCCESS)Container started$(NC)"; \
	fi

stop:
	@echo "$(INFO)Stopping container...$(NC)"
	@docker stop $(CONTAINER_NAME) 2>/dev/null || true
	@docker rm $(CONTAINER_NAME) 2>/dev/null || true
	@echo "$(SUCCESS)Container stopped$(NC)"

clean: stop
	@echo "$(INFO)Removing Docker image...$(NC)"
	@docker rmi $(IMAGE_NAME) 2>/dev/null || true
	@echo "$(SUCCESS)Cleanup completed$(NC)"

convert-single:
	@if [ -z "$(in)" ] || [ -z "$(out)" ]; then \
		echo "$(ERROR)Usage: make convert-single in=<input_file> out=<output_file>$(NC)"; \
		exit 1; \
	fi
	@if [ ! -f "$(in)" ]; then \
		echo "$(ERROR)Input file does not exist: $(in)$(NC)"; \
		exit 1; \
	fi
	@if ! docker ps --format '{{.Names}}' | grep -q "^$(CONTAINER_NAME)$$"; then \
		echo "$(INFO)Container not running. Starting container...$(NC)"; \
		$(MAKE) run; \
	fi
	@echo "$(INFO)Converting: $(in) -> $(out)$(NC)"
	@docker exec $(CONTAINER_NAME) python text_converter.py "/app/$(in)" "/app/$(out)"

convert-batch:
	@if [ -z "$(input)" ] || [ -z "$(output)" ]; then \
		echo "$(ERROR)Usage: make convert-batch input=<input_dir> output=<output_dir>$(NC)"; \
		exit 1; \
	fi
	@if [ ! -d "$(input)" ]; then \
		echo "$(ERROR)Input directory does not exist: $(input)$(NC)"; \
		exit 1; \
	fi
	@if ! docker ps --format '{{.Names}}' | grep -q "^$(CONTAINER_NAME)$$"; then \
		echo "$(INFO)Container not running. Starting container...$(NC)"; \
		$(MAKE) run; \
	fi
	@echo "$(INFO)Converting directory: $(input) -> $(output)$(NC)"
	@docker exec $(CONTAINER_NAME) python text_converter.py "/app/$(input)" "/app/$(output)"

help:
	@echo "$(INFO)UTF-8 Text File Converter$(NC)"
	@echo ""
	@echo "Commands:"
	@echo "  $(SUCCESS)make build$(NC)                    - Build Docker image"
	@echo "  $(SUCCESS)make run$(NC)                      - Start container (if not running)"
	@echo "  $(SUCCESS)make stop$(NC)                     - Stop and remove container"
	@echo "  $(SUCCESS)make clean$(NC)                    - Remove Docker image"
	@echo ""
	@echo "Conversion:"
	@echo "  $(SUCCESS)make convert-single in=<file> out=<file>$(NC)"
	@echo "  $(SUCCESS)make convert-batch input=<dir> output=<dir>$(NC)"
	@echo ""
	@echo "Examples:"
	@echo "  make convert-single in=./input.txt out=./output.txt"
	@echo "  make convert-batch input=./input_dir output=./output_dir"


INFO = \033[0;36m
SUCCESS = \033[0;32m
ERROR = \033[0;31m
NC = \033[0m
