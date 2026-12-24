.PHONY: fetch build vscode shell check demo-ma demo-momentum demo-bollinger

fetch:
	./scripts/fetch_source.sh

vscode:
	./scripts/run_container.sh

build:
	./scripts/build_image.sh

shell:
	./scripts/container.sh --interactive bash

check:
	./scripts/container.sh python src/demo/01_getting_started/check_environment.py

demo-ma:
	./src/demo/run_demo.sh ma

demo-momentum:
	./src/demo/run_demo.sh momentum

demo-bollinger:
	./src/demo/run_demo.sh bollinger
