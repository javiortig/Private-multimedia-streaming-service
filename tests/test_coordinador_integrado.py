"""Verifica reservas y cobertura del coordinador H3 sin ejecutar servicios.

Usa una base temporal y un doble del adaptador Sonarr para comprobar
ediciones descartadas, respuesta ambigua y reconciliación al reiniciar.
"""

import json
from pathlib import Path
import tempfile
import unittest

from coordinator.integracion import coordinar


FIXTURE = Path(__file__).parent / "fixtures" / "precarga.json"


class SonarrDePrueba:
    """Registra las peticiones y simula las respuestas del gestor de series."""

    def __init__(self):
        """Prepara tres ediciones incorrectas y una que cubre solo E3."""
        self.offers = [
            {"id": "cobertura-desconocida", "episode_ids": None},
            {"id": "paquete-con-episodio-disponible", "episode_ids": [103, 104]},
            {"id": "paquete-con-temporada-no-aprobada", "episode_ids": [103, 201]},
            {"id": "e3", "episode_ids": [103], "info_hash": "e" * 40},
        ]
        self.sent = []
        self.confirmed = set()

    def ediciones(self, episodio):
        """Devuelve las ofertas candidatas de E3, incluidas las incorrectas."""
        return self.offers if episodio == 103 else []

    def solicitar(self, edicion):
        """Registra la edición recibida y deja sin confirmar la respuesta."""
        self.sent.append(edicion["id"])
        raise TimeoutError("Se perdió la respuesta del Sonarr de prueba")

    def observados(self, edicion):
        """Acredita la edición únicamente cuando coincide su hash de torrent."""
        return self.confirmed if edicion["info_hash"] == "e" * 40 else set()


class CoordinadorIntegradoTest(unittest.TestCase):
    """Prueba el paso de reserva y envío con un estado que sobrevive al proceso."""

    def test_solo_edicion_valida_y_sin_reintento_tras_respuesta_perdida(self):
        """Rechaza paquetes fuera de alcance y conserva E3 hasta la confirmación."""
        escenario = json.loads(FIXTURE.read_text())
        ana = escenario["events"][0]
        sonarr = SonarrDePrueba()
        with tempfile.TemporaryDirectory() as directorio:
            db = Path(directorio) / "estado.sqlite"
            args = (db, escenario["episodes"], escenario["approved"])
            primero = coordinar(*args, escenario["queued"], [ana], sonarr)
            self.assertEqual(sonarr.sent, ["e3"])
            self.assertEqual(primero["uncertain"], [103])

            cola = [*escenario["queued"], 103]
            segundo = coordinar(*args, cola, [ana], sonarr)
            self.assertEqual(segundo["orders"], [])
            self.assertEqual(segundo["uncertain"], [103])

            sonarr.confirmed.add(103)
            tercero = coordinar(*args, cola, [ana], sonarr)
            self.assertEqual(tercero["reconciled"], [103])
            self.assertEqual(tercero["uncertain"], [])
            self.assertEqual(sonarr.sent, ["e3"])

    def test_descarta_episodio_sin_emitir_incluso_en_temporada_aprobada(self):
        """Retiene el episodio de fecha futura aunque Sonarr ofrezca una edición."""
        escenario = json.loads(FIXTURE.read_text())
        next(episode for episode in escenario["episodes"] if episode["id"] == 103)["aired"] = False
        sonarr = SonarrDePrueba()
        with tempfile.TemporaryDirectory() as directorio:
            db = Path(directorio) / "estado.sqlite"
            resultado = coordinar(db, escenario["episodes"], escenario["approved"], escenario["queued"],
                                  escenario["events"][:1], sonarr)
        self.assertEqual(resultado["orders"], [])
        self.assertEqual(sonarr.sent, [])


if __name__ == "__main__":
    unittest.main()
