#!/usr/bin/env python3
"""Guarda em fontes/AAAA/camara/ as edições do Diário Oficial da Câmara de Matão.

  python3 rotinas/diario_camara.py                   busca no site as edições novas
  python3 rotinas/diario_camara.py --arquivo X.pdf   guarda um PDF já baixado por uma pessoa

A busca no site só funciona com autorização da Câmara, registrada em diario_camara.json: o robots.txt
do site veda o acesso automático aos PDFs. Sem ela, o programa para antes de fazer qualquer acesso.
"""
import argparse
import csv
import datetime as dt
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.request

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = 'https://www.camaramatao.sp.gov.br'
AGENTE = 'FarolDeMatao/1.0 (+https://faroldematao.com.br/contato/)'
MAX_EDICOES = 5       # por rodada
MAX_PDF = 40 * 1024 * 1024
PAUSA = 10            # segundos entre um acesso e outro
MESES = ['janeiro', 'fevereiro', 'março', 'abril', 'maio', 'junho', 'julho', 'agosto', 'setembro',
         'outubro', 'novembro', 'dezembro']


class Erro(Exception):
    pass


def abrir(url, limite):
    """Lê um endereço do site da Câmara, sem sair dele."""
    if not url.startswith(SITE + '/'):
        raise Erro(f'endereço fora do site da Câmara: {url}')
    time.sleep(PAUSA)
    pedido = urllib.request.Request(url, headers={'User-Agent': AGENTE})
    with urllib.request.urlopen(pedido, timeout=60) as r:
        if not r.geturl().startswith(SITE + '/'):
            raise Erro(f'o site desviou para {r.geturl()}')
        dados = r.read(limite + 1)
    if len(dados) > limite:
        raise Erro(f'arquivo maior que o esperado: {url}')
    return dados


def texto_pdf(dados):
    """Texto com a disposição da página, como nas demais edições do acervo."""
    if not dados.startswith(b'%PDF-'):
        raise Erro('o arquivo recebido não é um PDF')
    with tempfile.NamedTemporaryFile(suffix='.pdf') as f:
        f.write(dados)
        f.flush()
        r = subprocess.run(['pdftotext', '-layout', f.name, '-'], capture_output=True)
    if r.returncode or not r.stdout.strip():
        raise Erro('não foi possível extrair o texto do PDF')
    return r.stdout.decode('utf-8')


def cabecalho(texto):
    """Número e data impressos no alto da primeira página."""
    m = re.search(r'(\d{1,2})º? de (\w+) de (\d{4})\s+Edição Nº\s*(\d+)', texto, re.I)
    if not m or m[2].lower() not in MESES:
        raise Erro('o cabeçalho não traz a data e o número da edição')
    return int(m[4]), dt.date(int(m[3]), MESES.index(m[2].lower()) + 1, int(m[1]))


def indice(ano):
    return os.path.join(RAIZ, 'fontes', str(ano), 'edicoes.csv')


def guardadas(ano):
    """Número da edição -> id da página no site, conforme o índice do ano."""
    if not os.path.exists(indice(ano)):
        return {}
    achadas = {}
    with open(indice(ano), encoding='utf-8', newline='') as f:
        for l in csv.DictReader(f):
            m = re.fullmatch(r'Diário da Câmara nº (\d+)', l['edicao'])
            if m:
                pagina = re.search(r'/ver/(\d+)', l['link_original'] or '')
                achadas[int(m[1])] = int(pagina[1]) if pagina else 0
    return achadas


def guardar(dados, link, esperado=None):
    """Confere o PDF e grava o arquivo, o texto e a linha do índice. Devolve o número, ou None se já havia."""
    texto = texto_pdf(dados)
    numero, data = cabecalho(texto)
    if esperado and (numero, data) != esperado:
        raise Erro(f'esperava a edição {esperado[0]} de {esperado[1]}; o PDF é a {numero} de {data}')
    # As pastas e os nomes usam a sexta-feira da semana.
    semana = data + dt.timedelta(days=(4 - data.weekday()) % 7)
    if numero in guardadas(semana.year):
        return None
    base = f'fontes/{semana.year}/camara/{semana}-diario-da-camara-no-{numero}'
    os.makedirs(os.path.join(RAIZ, os.path.dirname(base)), exist_ok=True)
    with open(os.path.join(RAIZ, base + '.pdf'), 'wb') as f:
        f.write(dados)
    with open(os.path.join(RAIZ, base + '.txt'), 'w', encoding='utf-8', newline='') as f:
        f.write(texto)
    # As quatro contagens ficam vazias até a triagem dos atos.
    linha = io.StringIO()
    csv.writer(linha, lineterminator='\n').writerow(
        [semana, 'Câmara', f'Diário da Câmara nº {numero}', '', '', '', '', link, base + '.pdf', base + '.txt'])
    novo = not os.path.exists(indice(semana.year))
    with open(indice(semana.year), 'a', encoding='utf-8', newline='') as f:
        if novo:
            f.write('semana,fonte,edicao,atos_lidos,materias,resumos,registros,link_original,pdf,texto\n')
        f.write(linha.getvalue())
    return numero


def link_do_pdf(html, pagina):
    achados = {urllib.parse.urljoin(pagina, x) for x in re.findall(r'''[^"'()<>\s=]*diario_[0-9a-z]+\.pdf''', html)}
    if len(achados) > 1:
        raise Erro(f'mais de um PDF na página {pagina}')
    return achados.pop() if achados else None


def buscar(hoje):
    with open(os.path.join(RAIZ, 'rotinas', 'diario_camara.json'), encoding='utf-8') as f:
        cfg = json.load(f)
    if cfg.get('autorizado') is not True or not str(cfg.get('autorizacao', '')).strip():
        raise Erro('rotina desligada: falta registrar a autorização da Câmara em rotinas/diario_camara.json')

    # Em janeiro, ainda podem faltar edições de dezembro.
    anos = [hoje.year - 1, hoje.year] if hoje.month == 1 else [hoje.year]
    tem = {}
    for ano in {hoje.year - 1, hoje.year, hoje.year + 1}:
        tem.update(guardadas(ano))
    if not tem:
        raise Erro('nenhuma edição anterior no índice')
    ultima = max(tem)
    novas = []
    for ano in anos:
        lista = json.loads(abrir(f'{SITE}/portal/dados-abertos/diario-oficial/{ano}', 5_000_000))
        if isinstance(lista, dict):
            lista = next((v for v in lista.values() if isinstance(v, list)), [])
        for e in lista:
            if str(e.get('edicao', '')).isdigit() and int(e['edicao']) > ultima:
                novas.append((int(e['edicao']), dt.date.fromisoformat(e['data'][:10])))
    novas = sorted(set(novas))[:MAX_EDICOES]
    if not novas:
        print('Nenhuma edição nova.')
        return

    # O número da página anda junto com o da edição, com pequenos saltos.
    pagina = tem[ultima]
    for edicao in novas:
        for _ in range(4):
            pagina += 1
            url = f'{SITE}/portal/diario-oficial/ver/{pagina}'
            pdf = link_do_pdf(abrir(url, 5_000_000).decode('utf-8', 'replace'), url)
            if pdf:
                break
        else:
            raise Erro(f'página da edição {edicao[0]} não encontrada')
        guardar(abrir(pdf, MAX_PDF), url, edicao)
        print(f'Edição {edicao[0]} guardada.')


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--arquivo', help='PDF já baixado')
    a.add_argument('--link', default='', help='endereço da página da edição no site da Câmara')
    o = a.parse_args()
    try:
        if o.arquivo:
            with open(o.arquivo, 'rb') as f:
                n = guardar(f.read(), o.link)
            print(f'Edição {n} guardada.' if n else 'Esta edição já está no acervo.')
        else:
            buscar(dt.datetime.now(dt.timezone(dt.timedelta(hours=-3))).date())
    except (Erro, OSError, ValueError) as e:
        sys.exit(f'Erro: {e}')


if __name__ == '__main__':
    main()
