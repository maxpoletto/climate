.PHONY: all build test preview deploy-staging deploy-prod deploy-status rollback prune-check prune \
	deploy-importer seed-data refresh-data seed-shared update-shared \
	docker-build import prod-data test-data test-server setup-cron remove-cron \
	clean clean-docker clean-all

PUBLISH ?= ../../system/bin/publish-project
PORT ?= 8000
IMPORT_HOST ?= maxp@dev.maxp.net
IMPORTER = /var/www/ch-energy/importer
OLD_APP ?= /var/www/maxp/html/ch-energy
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

seed-data:
	ssh "$(IMPORT_HOST)" 'make -C $(IMPORTER) seed-shared'

refresh-data:
	ssh "$(IMPORT_HOST)" 'make -C $(IMPORTER) update-shared'

# VM only. Copy existing server state once, without overwriting a live setup.
seed-shared:
	test -s "$(OLD_APP)/maptiler-key.txt"
	test -s "$(OLD_APP)/data/geocode-cache.txt"
	test ! -e $(SHARED)/data && test ! -e $(SHARED)/maptiler-key.txt
	mkdir -p $(DATA_PATH)
	cp -n "$(OLD_APP)/data/geocode-cache.txt" $(DATA_PATH)/
	chmod 600 $(DATA_PATH)/geocode-cache.txt
	umask 022 && python3 bin/prepare_data.py "$(OLD_APP)/data" $(SHARED)/data
	install -m 0644 "$(OLD_APP)/maptiler-key.txt" $(SHARED)/maptiler-key.txt

update-shared:
	@test -s $(SHARED)/maptiler-key.txt || { echo "Run make seed-data first" >&2; exit 1; }
	$(MAKE) import
	python3 bin/prepare_data.py $(DATA_PATH) $(SHARED)/data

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
