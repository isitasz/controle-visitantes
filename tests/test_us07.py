import unittest
from unittest.mock import patch
from src.facade import PortariaFacade, RegraDeNegocioException


class TestUS07(unittest.TestCase):
    def setUp(self):
        self.facade = PortariaFacade()
        self.visitante = self.facade.cadastrar_visitante(
            "João Pereira", "12345678909", "1990-08-15"
        )
        self.unidade = "Bloco A - 101"

    def _criar_visita_autorizada(self):
        with patch.object(
            self.facade.notificacao_mock,
            "simular_disparo_alerta",
            return_value={
                "id_visita": 1,
                "visitante": "João Pereira",
                "morador": "Carlos Silva",
                "mensagem": "Aguardando na portaria.",
                "resultado_simulado": "Autorizada",
                "status_resposta": "Autorizada",
            },
        ):
            resultado = self.facade.vincular_visita_unidade(
                self.visitante.id_visitante, self.unidade
            )
        return resultado["id_visita"]

    # --- US-07.1 (AC2: Inclusão na lista após confirmar entrada) ---

    def test_us071_ac2_nao_inclui_antes_de_confirmar_entrada(self):
        """Variação 1: Visita apenas autorizada ainda não consta como presente."""
        self._criar_visita_autorizada()
        self.assertEqual(self.facade.listar_visitantes_presentes(), [])

    def test_us071_ac2_inclui_automaticamente_apos_confirmar_entrada(self):
        """Variação 2: Confirmar entrada muda status para Em Andamento e inclui na lista."""
        id_visita = self._criar_visita_autorizada()
        resposta = self.facade.confirmar_entrada(id_visita)

        self.assertEqual(resposta["status_visita"], "Em Andamento")
        presentes = self.facade.listar_visitantes_presentes()
        self.assertEqual(len(presentes), 1)
        self.assertEqual(presentes[0]["nome"], "João Pereira")

    def test_us071_ac2_bloqueia_entrada_sem_autorizacao(self):
        """Variação 3: Não permite confirmar entrada se a visita não foi autorizada."""
        with patch.object(
            self.facade.notificacao_mock,
            "simular_disparo_alerta",
            return_value={
                "id_visita": 1,
                "visitante": "João Pereira",
                "morador": "Carlos Silva",
                "mensagem": "Aguardando.",
                "resultado_simulado": "Negada",
                "status_resposta": "Negada",
            },
        ):
            resultado = self.facade.vincular_visita_unidade(
                self.visitante.id_visitante, self.unidade
            )

        with self.assertRaisesRegex(
            RegraDeNegocioException, "a visita precisa estar autorizada"
        ):
            self.facade.confirmar_entrada(resultado["id_visita"])

    # --- US-07.2 (AC1 e AC3: Registro de saída e bloqueio de saída indevida) ---

    def test_us072_ac1_registrar_saida_valida(self):
        """Variação 1: Registra horário de saída, muda status para Ausente e remove da lista."""
        id_visita = self._criar_visita_autorizada()
        self.facade.confirmar_entrada(id_visita)

        resultado = self.facade.registrar_saida(id_visita)
        visita = self.facade.visita_repo.buscar_por_id(id_visita)

        self.assertEqual(resultado["status_visita"], "Ausente")
        self.assertIsNotNone(visita.data_hora_saida)
        self.assertEqual(self.facade.listar_visitantes_presentes(), [])

    def test_us072_ac3_bloqueia_saida_antes_de_entrar_ou_duplicada(self):
        """Variação 2: Impede saída se visitante não entrou ou se já saiu."""
        id_visita = self._criar_visita_autorizada()

        # Antes de confirmar entrada (status 'Autorizada')
        with self.assertRaisesRegex(
            RegraDeNegocioException, "visitante não está presente no condomínio"
        ):
            self.facade.registrar_saida(id_visita)

        # Confirma entrada e dá saída
        self.facade.confirmar_entrada(id_visita)
        self.facade.registrar_saida(id_visita)

        # Tenta dar saída novamente (status 'Ausente')
        with self.assertRaisesRegex(
            RegraDeNegocioException, "visitante não está presente no condomínio"
        ):
            self.facade.registrar_saida(id_visita)

    def test_us072_ac3_bloqueia_saida_visita_inexistente(self):
        """Variação 3: Impede saída para visita inexistente."""
        with self.assertRaisesRegex(
            RegraDeNegocioException, "visita não encontrada"
        ):
            self.facade.registrar_saida(9999)


if __name__ == "__main__":
    unittest.main()