.PHONY: all build test preview deploy-staging deploy-prod deploy-status rollback prune-check prune \
	deploy-importer seed-data refresh-data update-shared \
	docker-build import prod-data test-data test-server setup-cron remove-cron \
	clean clean-docker clean-all

PUBLISH ?= ../../system/bin/publish-project
PORT ?= 8000
IMPORT_HOST ?= maxp@dev.maxp.net
REMOTE_ROOT = /var/www/ch-energy
IMPORTER = $(REMOTE_ROOT)/importer
SHARED = ../shared
IMAGE = ch-energy-importer:poletto
DATA_PATH = app/data
JSON_FILES = $(addprefix $(DATA_PATH)/,facilities.json production.json trade.json)
GZ_FILES = $(JSON_FILES:.json=.json.gz)
SITE = build/ch-energy
UI = index.html app.js style.css

all: build

# These three files are the entire release. Runtime inputs stay outside it.
build:
	mkdir -p $(SITE)
	cp $(addprefix app/,$(UI)) $(SITE)/

test:
	python3 -B -m unittest discover -s bin

preview: build
	@set -eu; root=$$(mktemp -d); trap 'rm -rf "$$root"' EXIT; \
	test -s app/maptiler-key.txt || { echo "Put your browser key in app/maptiler-key.txt" >&2; exit 1; }; \
	mkdir "$$root/ch-energy"; \
	cp $(addprefix $(SITE)/,$(UI)) app/maptiler-key.txt "$$root/ch-energy/"; \
	python3 bin/prepare_data.py $(DATA_PATH) "$$root/ch-energy/data"; \
	echo "Open http://127.0.0.1:$(PORT)/ch-energy/"; \
	python3 -m http.server --bind 127.0.0.1 --directory "$$root" $(PORT)

deploy-staging: build
	"$(PUBLISH)" ch-energy staging $(SITE)

deploy-prod:
	"$(PUBLISH)" ch-energy promote
	ssh "$(IMPORT_HOST)" 'cd $(IMPORTER) && test -s ../production/index.html && python3 -' < bin/install_cron.py

deploy-status:
	"$(PUBLISH)" ch-energy status

rollback prune-check prune:
	"$(PUBLISH)" ch-energy $@

# The importer has a separate lifecycle from the web UI.
deploy-importer:
	rsync -rtR --chmod=D755,F644 Makefile Dockerfile .dockerignore requirements.txt \
		bin/import_data.py bin/prepare_data.py "$(IMPORT_HOST):$(IMPORTER)/"
	ssh "$(IMPORT_HOST)" 'make -C $(IMPORTER) docker-build'

# First install only. Keep the private cache separate from published data.
seed-data:
	@test -s app/maptiler-key.txt || { echo "Put your browser key in app/maptiler-key.txt" >&2; exit 1; }
	ssh "$(IMPORT_HOST)" 'set -e; cd $(IMPORTER); \
		if test -e $(SHARED)/maptiler-key.txt || test -e $(SHARED)/data; then \
			echo "CH Energy already initialized. Use make refresh-data for updates." >&2; exit 1; \
		fi; \
		umask 022; mkdir -p $(SHARED); mkdir -p -m 700 $(DATA_PATH)'
	if test -s $(DATA_PATH)/geocode-cache.txt; then \
		rsync -p --ignore-existing --chmod=F600 $(DATA_PATH)/geocode-cache.txt "$(IMPORT_HOST):$(IMPORTER)/$(DATA_PATH)/"; \
	fi
	rsync -p --ignore-existing --chmod=F644 app/maptiler-key.txt "$(IMPORT_HOST):$(REMOTE_ROOT)/shared/"
	$(MAKE) refresh-data

refresh-data:
	ssh "$(IMPORT_HOST)" 'make -C $(IMPORTER) update-shared'

update-shared:
	@test -s $(SHARED)/maptiler-key.txt || { echo "Run make seed-data first" >&2; exit 1; }
	$(MAKE) import
	umask 022 && python3 bin/prepare_data.py $(DATA_PATH) $(SHARED)/data

docker-build:
	docker build -t $(IMAGE) .

import: docker-build
	mkdir -p $(DATA_PATH)
	docker run --rm --user "$$(id -u):$$(id -g)" \
		-v "$(CURDIR)/$(DATA_PATH):/app/data" \
		$(IMAGE) \
		--dest_root . --geocode-cache data/geocode-cache.txt

prod-data: import
	chmod 444 $(GZ_FILES)

test-data: import
	$(MAKE) $(JSON_FILES)

test-server: import
	$(MAKE) preview

%.json: %.json.gz
	gunzip -kf "$<"

# Standalone local imports only. Production cron is installed by deploy-prod.
setup-cron:
	bin/setup_cron.sh

remove-cron:
	bin/remove_cron.sh

clean:
	rm -f $(JSON_FILES) $(addprefix $(SITE)/,$(UI))

clean-docker:
	docker rmi $(IMAGE)

clean-all: clean clean-docker remove-cron
