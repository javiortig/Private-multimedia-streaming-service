.PHONY: iniciar probar navegador precarga estado parar modelo orquestar

iniciar:
	python3 scripts/reproductor.py iniciar
	docker compose up -d seerr
	python3 scripts/solicitudes.py iniciar

probar:
	python3 scripts/reproductor.py probar
	python3 scripts/solicitudes.py probar

navegador:
	uv run tests/aceptacion_moonfin.py

precarga:
	./scripts/probar-precarga

estado:
	@cat docs/plan.md
	@git status --short --branch
	@git log -4 --oneline
	@docker compose ps --all

parar:
	docker compose stop

modelo:
	@RUST_LOG=error ./scripts/orquestar --comprobar

orquestar:
	@./scripts/orquestar
