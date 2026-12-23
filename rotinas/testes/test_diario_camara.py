"""Testes sem acesso à rede: as respostas do site são simuladas com PDFs do próprio acervo.

Uso: python3 -m unittest discover -s rotinas/testes
"""
import datetime as dt
import json
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import diario_camara as d  # noqa: E402

ACERVO = os.path.join(d.RAIZ, 'fontes', '2026', 'camara')
PDF = {n: open(os.path.join(ACERVO, f'2026-12-25-diario-da-camara-no-{n}.pdf'), 'rb').read() for n in (322, 323)}
TOPO = 'semana,fonte,edicao,atos_lidos,materias,resumos,registros,link_original,pdf,texto\n'


class Rotina(unittest.TestCase):
    def setUp(self):
        self.raiz = d.RAIZ
        d.RAIZ = tempfile.mkdtemp()
        d.PAUSA = 0
        os.makedirs(os.path.join(d.RAIZ, 'fontes', '2026'))
        os.makedirs(os.path.join(d.RAIZ, 'rotinas'))
        with open(d.indice(2026), 'w', encoding='utf-8') as f:
            f.write(TOPO + f'2026-12-18,Câmara,Diário da Câmara nº 321,1,0,1,0,{d.SITE}/portal/diario-oficial/ver/328,a,b\n')
        self.acessos = []
        self.abrir = d.abrir
        d.abrir = self.site
        self.edicoes = [{'edicao': '323', 'data': '2026-12-22 12:00:00'}, {'edicao': '322', 'data': '2026-12-21 12:00:00'},
                        {'edicao': '321', 'data': '2026-12-16 12:00:00'}]
        self.pdf = dict(PDF)

    def tearDown(self):
        shutil.rmtree(d.RAIZ)
        d.RAIZ, d.abrir = self.raiz, self.abrir

    def site(self, url, limite):
        self.acessos.append(url)
        if 'dados-abertos' in url:
            return json.dumps(self.edicoes).encode()
        if '/ver/' in url:
            n = {'330': 322, '331': 323}.get(url.rsplit('/', 1)[1])  # 329 não existe: testa o salto
            return f'<iframe src="/viewer?file=/uploads/diario_abc{n}.pdf"></iframe>'.encode() if n else b'<p>nada</p>'
        return self.pdf[int(url[-7:-4])]

    def ligar(self, sim=True, ref='Protocolo 1/2027'):
        with open(os.path.join(d.RAIZ, 'rotinas', 'diario_camara.json'), 'w') as f:
            json.dump({'autorizado': sim, 'autorizacao': ref}, f)

    def test_desligada_nao_acessa_o_site(self):
        for sim, ref in ((False, ''), (False, 'x'), (True, ''), (True, '  '), ('true', 'x')):
            self.ligar(sim, ref)
            with self.assertRaisesRegex(d.Erro, 'desligada'):
                d.buscar(dt.date(2026, 12, 23))
        self.assertEqual(self.acessos, [])

    def test_guarda_as_novas_uma_vez(self):
        self.ligar()
        d.buscar(dt.date(2026, 12, 23))
        self.assertEqual(d.guardadas(2026), {321: 328, 322: 330, 323: 331})
        with open(os.path.join(d.RAIZ, 'fontes/2026/camara/2026-12-25-diario-da-camara-no-323.pdf'), 'rb') as f:
            self.assertEqual(f.read(), PDF[323])
        antes = len(self.acessos)
        d.buscar(dt.date(2026, 12, 23))
        self.assertEqual(len(self.acessos), antes + 1)  # só a lista de edições

    def test_pdf_de_outra_edicao_e_recusado(self):
        self.ligar()
        self.pdf[322] = PDF[323]
        with self.assertRaisesRegex(d.Erro, 'esperava a edição 322'):
            d.buscar(dt.date(2026, 12, 23))
        self.assertEqual(list(d.guardadas(2026)), [321])

    def test_arquivo_que_nao_e_pdf(self):
        with self.assertRaisesRegex(d.Erro, 'não é um PDF'):
            d.guardar(b'<html>bloqueado</html>', '')

    def test_arquivo_baixado_por_uma_pessoa(self):
        self.assertEqual(d.guardar(PDF[323], ''), 323)
        self.assertIsNone(d.guardar(PDF[323], ''))
        self.assertEqual(self.acessos, [])

    def test_so_acessa_o_site_da_camara(self):
        with self.assertRaisesRegex(d.Erro, 'fora do site'):
            self.abrir('https://exemplo.com/diario_1.pdf', 10)


if __name__ == '__main__':
    unittest.main()
