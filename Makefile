.PHONY: dev test smoke doctor build release-docs

dev:
	bash scripts/start_local.sh

test:
	cd server-sandbox && PYTHONPATH=. .venv/bin/pytest -v
	cd desktop-client && npm test

smoke:
	server-sandbox/.venv/bin/python3 scripts/regpilot_doctor.py
	server-sandbox/.venv/bin/python3 scripts/smoke_e2e.py

doctor:
	server-sandbox/.venv/bin/python3 scripts/regpilot_doctor.py

build:
	cd desktop-client && npm run build

release-docs:
	server-sandbox/.venv/bin/python3 scripts/build_release_docs_docx.py
