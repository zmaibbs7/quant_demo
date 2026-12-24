.PHONY: fetch build shell test

fetch:
	python3 ./scripts/fetch_source.py

build:
	./scripts/build_image.sh

shell:
	./scripts/run_container.sh

test:
	./scripts/test.sh

.PHONY: demo-ma demo-momentum demo-bollinger

demo-ma:
	./scripts/run_demo.sh ma

demo-momentum:
	./scripts/run_demo.sh momentum

demo-bollinger:
	./scripts/run_demo.sh bollinger
