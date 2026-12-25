.PHONY: fetch build vscode

fetch:
	./scripts/fetch_source.sh

build: fetch
	docker build -t quant-demo-hikyuu:dev -f docker/Dockerfile .

vscode: fetch
	./scripts/run_container.sh
