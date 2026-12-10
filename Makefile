.PHONY: install dev test lint docker
install: ; pip install -r requirements-dev.txt
dev: ; flask --app wsgi run --debug --port 5000
test: ; pytest -q
lint: ; ruff check .
docker: ; docker build -t aeromesh . && docker run --rm -p 10000:10000 -v $$PWD/data:/data aeromesh
