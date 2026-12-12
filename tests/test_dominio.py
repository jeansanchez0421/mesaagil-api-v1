import unittest

from dominio import Estado, MotivoRequerido, TransicionInvalida, validar_cambio_estado


class CambioEstadoTests(unittest.TestCase):
    def test_rechaza_reapertura_sin_motivo(self):
        for motivo in (None, "", " \t "):
            with self.subTest(motivo=motivo):
                with self.assertRaises(MotivoRequerido):
                    validar_cambio_estado(Estado.CERRADA, Estado.ABIERTA, motivo)

    def test_acepta_y_normaliza_el_motivo_de_reapertura(self):
        motivo = validar_cambio_estado(
            Estado.CERRADA, Estado.ABIERTA, "  El problema volvió a aparecer.  "
        )
        self.assertEqual(motivo, "El problema volvió a aparecer.")

    def test_rechaza_pasar_directamente_de_cerrada_a_en_progreso(self):
        with self.assertRaises(TransicionInvalida):
            validar_cambio_estado(Estado.CERRADA, Estado.EN_PROGRESO, "Seguimiento")
