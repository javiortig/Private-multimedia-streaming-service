.PHONY: iniciar probar navegador peticion-web precarga simular probar-coordinador estado parar modelo orquestar

iniciar:
	python3 scripts/reproductor.py iniciar
	docker compose up -d seerr
	python3 scripts/solicitudes.py iniciar

probar:
	python3 scripts/reproductor.py probar
	python3 scripts/solicitudes.py probar

navegador:
	uv run tests/aceptacion_moonfin.py

peticion-web:
	uv run tests/solicitud_moonfin.py

precarga:
	./scripts/probar-precarga

simular:
	@set -eu; tmp=$$(mktemp -d); trap 'rm -rf -- "$$tmp"' EXIT; \
		echo 'Primera reproducción de Ana y Luis'; \
		python3 coordinator/simulacion.py tests/fixtures/precarga.json --db "$$tmp/estado.sqlite"; \
		echo 'Repetición tras reiniciar el proceso'; \
		python3 coordinator/simulacion.py tests/fixtures/precarga.json --db "$$tmp/estado.sqlite"

probar-coordinador:
	python3 -m unittest discover -s tests -p test_coordinador.py -v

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
