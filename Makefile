# Expone las tareas de arranque, verificación y coordinación del proyecto.
# Ejecutar desde el repositorio. Usa Python y Git para las comprobaciones,
# Docker y uv para las de laboratorio y Codex para las tareas de agentes.

.PHONY: iniciar probar navegador peticion-web peticion-serie precarga simular probar-coordinador probar-h3 estado-h3 parar-h3 coordinar-h3 probar-h4 estado-h4 parar-h4 comprobar-docs estado parar modelo orquestar relevo

iniciar:
	python3 scripts/reproductor.py iniciar
	docker compose up -d seerr
	python3 scripts/solicitudes.py iniciar

probar: comprobar-docs
	python3 scripts/reproductor.py probar
	python3 scripts/solicitudes.py probar

navegador:
	uv run tests/aceptacion_moonfin.py

peticion-web:
	uv run tests/solicitud_moonfin.py

peticion-serie:
	python3 tests/solicitud_serie.py

precarga:
	./scripts/probar-precarga

simular:
	@set -eu; tmp=$$(mktemp -d); trap 'rm -rf -- "$$tmp"' EXIT; \
		echo 'Primera reproducción de Ana y Luis'; \
		python3 coordinator/simulacion.py tests/fixtures/precarga.json --db "$$tmp/estado.sqlite"; \
		echo 'Repetición tras reiniciar el proceso'; \
		python3 coordinator/simulacion.py tests/fixtures/precarga.json --db "$$tmp/estado.sqlite"

probar-coordinador:
	python3 -m unittest discover -s tests -p 'test_coordinador*.py' -v

probar-h3: comprobar-docs
	./scripts/laboratorio-h3 probar

estado-h3:
	./scripts/laboratorio-h3 estado

parar-h3:
	./scripts/laboratorio-h3 parar

coordinar-h3:
	./scripts/laboratorio-h3 seguir

probar-h4: comprobar-docs
	./scripts/laboratorio-h4 probar

estado-h4:
	./scripts/laboratorio-h4 estado

parar-h4:
	./scripts/laboratorio-h4 parar

comprobar-docs:
	python3 scripts/comprobar-docs.py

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

relevo:
	@python3 scripts/relevo.py
