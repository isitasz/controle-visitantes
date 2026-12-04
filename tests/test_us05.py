import unittest
from unittest.mock import patch

from src.facade import PortariaFacade


class TestUS05(unittest.TestCase):
    def criar_solicitacao(self, resultado):
        with patch("src.mocks.choice", return_value=resultado):
            facade = PortariaFacade()
            visitante = facade.cadastrar_visitante(
                "Maria Silva", "12345678909", "1998-05-20"
            )
            solicitacao = facade.vincular_visita_unidade(
                visitante.id_visitante, "Bloco A - 101"
            )
        return facade, solicitacao["id_visita"]

    def setUp(self):
        self.facade, self.id_visita = self.criar_solicitacao("Sem Resposta")

    def test_us051_ac1_notificacao_registra_resultado_sorteado(self):
        notificacao = self.facade.notificacao_mock.notificacoes[self.id_visita]

        self.assertEqual(notificacao["visitante"], "Maria Silva")
        self.assertEqual(notificacao["morador"], "Carlos Silva")
        self.assertIn(
            notificacao["resultado_simulado"],
            ("Autorizada", "Negada", "Sem Resposta"),
        )

    def test_us051_ac2_resultado_autorizado_atualiza_status(self):
        facade, id_visita = self.criar_solicitacao("Autorizada")
        visita = facade.visita_repo.buscar_por_id(id_visita)
        notificacao = facade.notificacao_mock.notificacoes[id_visita]

        self.assertEqual(visita.status_visita, "Autorizada")
        self.assertEqual(notificacao["status_resposta"], "Autorizada")
        self.assertEqual(
            facade.listar_solicitacoes()[0]["status"], "Autorizada"
        )

    def test_us051_ac3_resultado_negado_atualiza_status(self):
        facade, id_visita = self.criar_solicitacao("Negada")
        visita = facade.visita_repo.buscar_por_id(id_visita)
        notificacao = facade.notificacao_mock.notificacoes[id_visita]

        self.assertEqual(visita.status_visita, "Negada")
        self.assertEqual(notificacao["status_resposta"], "Negada")
        self.assertEqual(
            facade.listar_solicitacoes()[0]["status"], "Negada"
        )

    def test_us051_sem_resposta_permanece_pendente_antes_do_prazo(self):
        notificacao = self.facade.notificacao_mock.notificacoes[self.id_visita]
        visita = self.facade.visita_repo.buscar_por_id(self.id_visita)

        self.assertEqual(notificacao["resultado_simulado"], "Sem Resposta")
        self.assertEqual(notificacao["status_resposta"], "Pendente")
        self.assertEqual(visita.status_visita, "Solicitada")

    def test_us052_ac1_contagem_inicia_em_tres_minutos_e_regressa(self):
        with patch("src.mocks.monotonic", side_effect=[100.0, 100.0, 101.0]):
            facade, id_visita = self.criar_solicitacao("Sem Resposta")
            notificacao = facade.notificacao_mock
            no_inicio = notificacao.segundos_restantes(id_visita)
            depois_de_um_segundo = notificacao.segundos_restantes(id_visita)

        self.assertEqual(no_inicio, 180)
        self.assertEqual(depois_de_um_segundo, 179)

    def test_us052_ac2_timeout_atualiza_status_e_instrucao(self):
        with patch.object(
            self.facade.notificacao_mock,
            "segundos_restantes",
            return_value=0,
        ):
            resultado = self.facade.verificar_tempo_limite(self.id_visita)

        visita = self.facade.visita_repo.buscar_por_id(self.id_visita)
        notificacao = self.facade.notificacao_mock.notificacoes[self.id_visita]
        self.assertEqual(visita.status_visita, "Não Respondido")
        self.assertEqual(notificacao["status_resposta"], "Não Respondido")
        self.assertEqual(
            resultado["alerta"],
            "Sem resposta à notificação. Tentar via interfone",
        )

if __name__ == "__main__":
    unittest.main()
