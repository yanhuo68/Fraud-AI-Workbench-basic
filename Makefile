APP?=dashboard.py
PORT?=8501
IMAGE?=fraud-lab
DATA_DIR?=$(PWD)/data

.PHONY: help install run test lint docker-build docker-run kb

help:
	@echo "Targets:"
	@echo "  install       Install Python dependencies"
	@echo "  run           Run Streamlit app locally"
	@echo "  test          Run pytest"
	@echo "  docker-build  Build Docker image ($(IMAGE))"
	@echo "  docker-run    Run container on port $(PORT)"
	@echo "  kb            Rebuild KB index (docs -> data/kb)"

install:
	pip install -r requirements.txt

run:
	streamlit run $(APP) --server.port $(PORT)

test:
	pytest

docker-build:
	docker build -t $(IMAGE) .

docker-run:
	docker compose up --build

kb:
	python rag_sql/build_kb_index.py --docs-dir docs --out-dir data/kb
