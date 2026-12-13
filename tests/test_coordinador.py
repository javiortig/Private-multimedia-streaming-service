"""Prueba desde la CLI la aceptación del coordinador de precarga simulado.

Carga el escenario JSON de Ana y Luis como punto de partida y ejecuta la
simulación en procesos locales con una base SQLite temporal por caso.
Comprueba las órdenes y los pendientes del JSON de salida, además del
estado compartido entre ejecuciones y los códigos de salida con datos inválidos.
"""

from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "coordinator/simulacion.py"
FIXTURE = ROOT / "tests/fixtures/precarga.json"


class CoordinadorTest(unittest.TestCase):
    """Verifica las decisiones de precarga con una base independiente por caso."""

    def setUp(self):
        """Carga el escenario y registra la limpieza del directorio temporal."""
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)
        self.data = json.loads(FIXTURE.read_text())
        self.ana, self.luis = self.data["events"]

    def run_scenario(self, data, name="entrada"):
        """Ejecuta la CLI y devuelve el objeto JSON de su salida estándar.

        Guarda ``data`` en ``name`` con extensión JSON dentro del directorio
        temporal. Reutiliza la base SQLite del caso para simular reinicios
        o ejecuciones concurrentes con nombres de entrada distintos. Falla
        si el proceso tarda más de 15 segundos o termina con error.
        """
        source = self.directory / f"{name}.json"
        source.write_text(json.dumps(data))
        command = [sys.executable, str(SCRIPT), str(source), "--db", str(self.directory / "estado.sqlite")]
        result = subprocess.run(command, capture_output=True, text=True, timeout=15)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def test_dos_invitados_comparten_una_ventana_y_un_registro(self):
        """Comprueba la selección compartida y la deduplicación al repetirla."""
        first = self.run_scenario(self.data)
        self.assertCountEqual([row["release"] for row in first["orders"]], ["edicion-E03", "edicion-E06-E07"])
        episodes = [ep for row in first["orders"] for ep in row["episode_ids"]]
        self.assertCountEqual(episodes, [103, 106, 107])
        self.assertTrue(all(row["status"] == "simulated" for row in first["orders"]))
        self.assertEqual(first["pending"], [])
        self.assertEqual(self.run_scenario(self.data)["orders"], [])

    def test_un_episodio_compartido_solo_se_pide_una_vez(self):
        """Comprueba que se pide una sola vez el E5 al retirarlo de la cola simulada."""
        self.data["queued"] = []
        self.data["releases"].append({"id": "edicion-E05", "episode_ids": [105]})
        orders = self.run_scenario(self.data)["orders"]
        episode_ids = [ep for order in orders for ep in order["episode_ids"]]
        self.assertCountEqual(episode_ids, [103, 105, 106, 107])

    def test_se_evalua_el_paquete_con_la_union_de_ambos_invitados(self):
        """Comprueba la cobertura del paquete contra la unión de las ventanas."""
        next(ep for ep in self.data["episodes"] if ep["id"] == 108)["has_file"] = False
        self.data["releases"] = [
            {"id": "fuera-de-ventana", "episode_ids": [103, 108]},
            {"id": "compartido", "episode_ids": [103, 106]},
            {"id": "individual", "episode_ids": [107]},
        ]
        orders = self.run_scenario(self.data)["orders"]
        self.assertCountEqual([row["release"] for row in orders], ["compartido", "individual"])

    def test_un_escenario_invalido_no_persiste_ordenes(self):
        """Comprueba el rechazo de entradas inválidas y las órdenes al corregirlas."""
        source = self.directory / "invalido.json"
        for row, key, invalid in ((self.data["episodes"][2], "aired", "false"),
                                  (self.ana, "seq", "inválido")):
            with self.subTest(field=key):
                original = row[key]
                row[key] = invalid
                source.write_text(json.dumps(self.data))
                run = subprocess.run([sys.executable, str(SCRIPT), str(source), "--db",
                                      str(self.directory / "estado.sqlite")], capture_output=True, timeout=15)
                self.assertNotEqual(run.returncode, 0)
                row[key] = original
        self.assertEqual(len(self.run_scenario(self.data)["orders"]), 2)

    def test_umbral_y_evento_antiguo(self):
        """Comprueba el disparo al 10 % y que se ignora un evento anterior."""
        self.data["events"] = [dict(self.ana, progress=9)]
        self.assertEqual(self.run_scenario(self.data)["orders"], [])
        self.data["events"] = [dict(self.ana, progress=10, seq=3)]
        self.assertEqual([o["episode_ids"] for o in self.run_scenario(self.data)["orders"]], [[103]])
        self.data["events"] = [dict(self.ana, episode_id=104, seq=2)]
        self.assertEqual(self.run_scenario(self.data)["orders"], [])

    def test_temporada_emision_y_cobertura_del_paquete(self):
        """Comprueba la aprobación, la emisión y la cobertura de las ediciones."""
        self.data["events"] = [dict(self.ana, episode_id=108)]
        self.assertEqual(self.run_scenario(self.data)["orders"], [])
        self.data["approved"].append({"series": "Laboratorio", "season": 2})
        next(ep for ep in self.data["episodes"] if ep["id"] == 201)["aired"] = False
        self.data["releases"] = [
            {"id": "con-episodio-sin-emitir", "episode_ids": [201, 202]},
            {"id": "cobertura-desconocida", "episode_ids": None},
            {"id": "sin-episodios", "episode_ids": []},
        ]
        result = self.run_scenario(self.data)
        self.assertEqual(result["orders"], [])
        self.assertCountEqual(result["pending"], [202, 203])

    def test_se_retiene_una_orden_ambigua_hasta_observar_cola(self):
        """Retiene una orden ambigua hasta que el episodio aparece en la cola."""
        self.data["events"] = [self.ana]
        self.data["simulate_uncertain"] = ["edicion-E03"]
        first = self.run_scenario(self.data)
        self.assertEqual([o["status"] for o in first["orders"]], ["uncertain"])
        self.assertEqual(first["uncertain"], [103])
        self.data["releases"] = [{"id": "edicion-alternativa", "episode_ids": [103]}]
        self.data["simulate_uncertain"] = []
        self.data["events"] = []
        second = self.run_scenario(self.data)
        self.assertEqual(second["orders"], [])
        self.assertEqual(second["uncertain"], [103])
        self.data["queued"].append(103)
        reconciled = self.run_scenario(self.data)
        self.assertEqual(reconciled["uncertain"], [])
        self.assertEqual(reconciled["orders"], [])

    def test_dos_procesos_no_piden_dos_veces(self):
        """Comprueba que dos procesos sobre la misma base deduplican las órdenes."""
        with ThreadPoolExecutor(max_workers=2) as pool:
            calls = [pool.submit(self.run_scenario, self.data, name) for name in ("uno", "dos")]
            outcomes = [call.result() for call in calls]
        episodes = [ep for result in outcomes for order in result["orders"] for ep in order["episode_ids"]]
        self.assertCountEqual(episodes, [103, 106, 107])


if __name__ == "__main__":
    unittest.main()
