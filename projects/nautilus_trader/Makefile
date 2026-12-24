.PHONY: fetch build vscode

fetch:
	./scripts/fetch_source.sh

build:
	@test -d src/nautilus_trader || ./scripts/fetch_source.sh
	docker build -t quant-demo-nautilus-trader:dev -f docker/Dockerfile .

vscode:
	./scripts/run_container.sh
