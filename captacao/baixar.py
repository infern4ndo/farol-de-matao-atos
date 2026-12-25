"""Captação independente do Farol de Matão: baixar arquivos e manter controles."""

from __future__ import annotations

import argparse
import csv
import hashlib
import http.cookiejar
import json
from pathlib import Path
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from html.parser import HTMLParser
from zoneinfo import ZoneInfo


RAIZ = Path(__file__).resolve().parents[1]
PREFEITURA = "https://www.matao.sp.gov.br/atos-oficiais"
CAMARA = "https://www.camaramatao.sp.gov.br/portal/diario-oficial"
FUSO = ZoneInfo("America/Sao_Paulo")
CAMPOS = ["baixado_em", "publicado_em", "titulo", "arquivo", "url_download", "pagina_origem", "item_concluido"]
DOMINIOS = {"matao.sp.gov.br", "www.matao.sp.gov.br", "camaramatao.sp.gov.br", "www.camaramatao.sp.gov.br", "ecrie.com.br", "www.ecrie.com.br"}
# Limite operacional do Git comum; o conteúdo dos documentos não é validado.
LIMITE_ARQUIVO = 99 * 1024 * 1024
LIMITE_RODADA = 750 * 1024 * 1024


def url_permitida(url):
    partes = urllib.parse.urlsplit(url)
    if partes.scheme not in {"https", "http"} or partes.hostname not in DOMINIOS:
        raise ValueError("Endereço fora das fontes de captação: " + url)
    if "robots.txt" in urllib.parse.unquote(partes.path).lower():
        raise ValueError("A leitura de robots.txt está desabilitada.")
    return urllib.parse.urlunsplit(partes._replace(fragment=""))


class Redirecionamento(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        url_permitida(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


class FimDaRodada(Exception):
    pass


class Rede:
    def __init__(self, minutos):
        self.fim = time.monotonic() + minutos * 60
        self.proximo = 0.0
        self.bytes = 0
        self.opener = urllib.request.build_opener(
            Redirecionamento(), urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar())
        )

    def abrir(self, url, origem=None):
        url = url_permitida(url)
        if time.monotonic() >= self.fim or self.bytes >= LIMITE_RODADA:
            raise FimDaRodada()
        time.sleep(max(0, self.proximo - time.monotonic()))
        cabecalhos = {"User-Agent": "FarolDeMatao/1.0 (+https://faroldematao.com.br)", "Accept": "*/*"}
        if origem:
            cabecalhos["Referer"] = origem
        self.proximo = time.monotonic() + 1
        return self.opener.open(urllib.request.Request(url, headers=cabecalhos), timeout=45)

    def texto(self, url):
        with self.abrir(url) as resposta:
            return resposta.read().decode(resposta.headers.get_content_charset() or "utf-8", errors="replace")

    def baixar(self, url, destino, origem):
        temporario = destino.with_suffix(destino.suffix + ".part")
        destino.parent.mkdir(parents=True, exist_ok=True)
        tamanho = 0
        try:
            with self.abrir(url, origem) as resposta, temporario.open("wb") as arquivo:
                while bloco := resposta.read(1024 * 1024):
                    tamanho += len(bloco)
                    if tamanho > LIMITE_ARQUIVO:
                        raise ValueError("Arquivo excede o limite de armazenamento por arquivo no Git comum: " + url)
                    arquivo.write(bloco)
            temporario.replace(destino)
            self.bytes += tamanho
        finally:
            temporario.unlink(missing_ok=True)


class No:
    def __init__(self, tag="", attrs=(), pai=None):
        self.tag, self.attrs, self.pai, self.filhos = tag, dict(attrs), pai, []

    def texto(self):
        return " ".join(" ".join(f if isinstance(f, str) else f.texto() for f in self.filhos).split())

    def todos(self, tag=None, classe=None):
        for filho in self.filhos:
            if isinstance(filho, No):
                if (tag is None or filho.tag == tag) and (classe is None or classe in filho.attrs.get("class", "").split()):
                    yield filho
                yield from filho.todos(tag, classe)


class Documento(HTMLParser):
    VAZIOS = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}

    def __init__(self, texto):
        super().__init__(convert_charrefs=True)
        self.raiz = No()
        self.atual = self.raiz
        self.feed(texto)

    def handle_starttag(self, tag, attrs):
        no = No(tag, attrs, self.atual)
        self.atual.filhos.append(no)
        if tag not in self.VAZIOS:
            self.atual = no

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in self.VAZIOS:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        no = self.atual
        while no.pai is not None:
            if no.tag == tag:
                self.atual = no.pai
                return
            no = no.pai

    def handle_data(self, texto):
        if self.atual.tag not in {"script", "style"}:
            self.atual.filhos.append(texto)


def documento(texto):
    return Documento(texto).raiz


def absoluto(base, href):
    return url_permitida(urllib.parse.urljoin(base, href))


def nome_seguro(texto):
    texto = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", texto).strip("-")[:110] or "documento"


def data_iso(texto):
    m = re.search(r"(\d{2})/(\d{2})/(\d{4})", texto)
    return f"{m[3]}-{m[2]}-{m[1]}" if m else ""


class Controle:
    def __init__(self, pasta, nome):
        self.pasta = RAIZ / pasta
        self.caminho = self.pasta / nome
        self.pasta.mkdir(parents=True, exist_ok=True)
        with self.caminho.open(encoding="utf-8", newline="") as arquivo:
            leitor = csv.DictReader(arquivo, delimiter="\t")
            if leitor.fieldnames != CAMPOS:
                raise ValueError("Cabeçalho do controle não reconhecido: " + str(self.caminho))
            self.linhas = list(leitor)

    def concluido(self, pagina):
        return any(l["pagina_origem"] == pagina and l["item_concluido"] == "sim" and self.arquivo_presente(l) for l in self.linhas)

    def arquivo_presente(self, linha):
        caminho = (self.pasta / linha["arquivo"]).resolve()
        return caminho.is_relative_to(RAIZ.resolve()) and caminho.is_file()

    def localizar(self, url):
        return next((l for l in self.linhas if l["url_download"] == url and self.arquivo_presente(l)), None)

    def registrado(self, pagina, url):
        return self.localizar(url) is not None

    def incorporar_acervo(self):
        fonte = "Prefeitura" if self.pasta.name == "prefeitura-atos" else "Câmara"
        total = 0
        for indice in sorted((RAIZ / "fontes").glob("*/edicoes.csv")):
            with indice.open(encoding="utf-8-sig", newline="") as arquivo:
                for entrada in csv.DictReader(arquivo):
                    relativo = entrada.get("pdf", "")
                    if entrada.get("fonte") != fonte or not relativo:
                        continue
                    existente = (RAIZ / relativo).resolve()
                    if not existente.is_relative_to((RAIZ / "fontes").resolve()) or not existente.is_file():
                        continue
                    referencia = "../" + existente.relative_to(RAIZ.resolve()).as_posix()
                    if any(l["arquivo"] == referencia for l in self.linhas):
                        continue
                    origem = entrada.get("link_original", "")
                    if not origem:
                        continue
                    url_permitida(origem)
                    pagina = origem if fonte == "Câmara" else ""
                    anterior = next((l for l in self.linhas if pagina and l["pagina_origem"] == pagina), None)
                    # O índice informa a semana editorial, não a publicação ou o
                    # download. Preservar apenas uma data de publicação já conhecida.
                    registro = dict(zip(CAMPOS, ["", anterior["publicado_em"] if anterior else "", entrada["edicao"], referencia, origem if fonte == "Prefeitura" else "", pagina, "sim"]))
                    if anterior is not None:
                        anterior.update(registro)
                    else:
                        self.linhas.append(registro)
                    total += 1
        if total:
            self.salvar()
            print(f"Acervo existente: {total} referências incorporadas ao controle de {fonte}.", flush=True)
        return total

    def salvar(self):
        temporario = self.caminho.with_suffix(".tmp")
        with temporario.open("w", encoding="utf-8", newline="") as arquivo:
            escritor = csv.DictWriter(arquivo, fieldnames=CAMPOS, delimiter="\t", lineterminator="\n")
            escritor.writeheader()
            escritor.writerows(self.linhas)
        temporario.replace(self.caminho)

    def baixar(self, rede, pagina, titulo, data, links):
        if not links:
            raise ValueError("Nenhum link de download encontrado em " + pagina)
        for url in dict.fromkeys(links):
            existente = self.localizar(url)
            if existente is not None:
                if existente["pagina_origem"] != pagina:
                    if existente["pagina_origem"]:
                        existente = existente.copy()
                        self.linhas.append(existente)
                    existente.update(pagina_origem=pagina, publicado_em=data, titulo=titulo, item_concluido="nao")
                    self.salvar()
                print("Reaproveitado do acervo: " + existente["arquivo"], flush=True)
                continue
            sufixo = Path(urllib.parse.unquote(urllib.parse.urlsplit(url).path)).suffix.lower()
            if not re.fullmatch(r"\.[a-z0-9]{1,6}", sufixo):
                sufixo = ".pdf"
            codigo = hashlib.sha256((pagina + "\n" + url).encode()).hexdigest()[:12]
            nome = f"{data or 'sem-data'}-{nome_seguro(titulo)}-{codigo}{sufixo}"
            print("Baixando: " + titulo + " | " + url, flush=True)
            rede.baixar(url, self.pasta / nome, pagina)
            self.linhas.append(dict(zip(CAMPOS, [datetime.now(FUSO).isoformat(timespec="seconds"), data, titulo, nome, url, pagina, "nao"])))
            self.salvar()
        # Marcar o item apenas depois de todos os anexos terem sido transferidos.
        for linha in self.linhas:
            if linha["pagina_origem"] == pagina:
                linha["item_concluido"] = "sim"
        self.salvar()


def prefeitura(rede, controle):
    pagina = 1
    vistas = set()
    while True:
        url = PREFEITURA if pagina == 1 else f"{PREFEITURA}?pagina={pagina}"
        doc = documento(rede.texto(url))
        itens = []
        for link in doc.todos("a", "list-item__link"):
            href = link.attrs.get("href", "")
            if urllib.parse.urlsplit(href).path.startswith("/atos-oficiais/"):
                itens.append((absoluto(url, href), link.texto(), data_iso(link.pai.pai.texto())))
        if not itens:
            raise ValueError("Listagem da Prefeitura sem itens reconhecidos: " + url)
        assinatura = tuple(i[0] for i in itens)
        if assinatura in vistas:
            raise ValueError("A paginação da Prefeitura repetiu uma página: " + url)
        vistas.add(assinatura)
        for origem, titulo, data in itens:
            if controle.concluido(origem):
                continue
            try:
                detalhe = documento(rede.texto(origem))
                principais = list(detalhe.todos("main"))
                if not principais:
                    raise ValueError("Área de anexos da Prefeitura não encontrada: " + origem)
                links = []
                for a in principais[0].todos("a"):
                    href = a.attrs.get("href", "")
                    if re.search(r"\.(pdf|docx?|xlsx?|csv|zip)(?:[?#]|$)", href, re.I):
                        links.append(absoluto(origem, href))
                controle.baixar(rede, origem, titulo, data, links)
            except FimDaRodada:
                raise
            except Exception as erro:
                registrar_erro(f"Prefeitura: {origem}: {erro}")
        totais = [int(o.texto()) for s in doc.todos("select", "pagination__select") for o in s.todos("option") if o.texto().isdigit()]
        if not totais:
            raise ValueError("Paginação da Prefeitura não reconhecida: " + url)
        if pagina >= max(totais):
            break
        pagina += 1


def camara(rede, controle, ano_inicial):
    # O JSON oficial informa edição e data. Os links vêm do catálogo HTML,
    # pois o identificador interno da página não é o número da edição.
    edicoes = set()
    for ano in range(datetime.now(FUSO).year, ano_inicial - 1, -1):
        dados = json.loads(rede.texto(f"https://www.camaramatao.sp.gov.br/portal/dados-abertos/diario-oficial/{ano}"))
        if not isinstance(dados, dict) or not isinstance(dados.get("dados"), list):
            raise ValueError(f"Dados abertos da Câmara não reconhecidos para {ano}.")
        for item in dados["dados"]:
            edicoes.add((str(item["edicao"]), str(item["data"])[:10]))
    url = CAMARA
    vistas = set()
    while url:
        if url in vistas:
            raise ValueError("Paginação da Câmara repetida: " + url)
        vistas.add(url)
        doc = documento(rede.texto(url))
        itens = []
        proxima = None
        for link in doc.todos("a"):
            href = link.attrs.get("href", "")
            if "/portal/diario-oficial/ver/" in href:
                texto = link.texto()
                numero = re.search(r"Edi[çc][aã]o\s*n[º°o.]?\s*(\d+)", texto, re.I)
                data = data_iso(texto)
                origem = absoluto(url, href)
                if numero and data and (numero[1], data) in edicoes:
                    itens.append((origem, f"Diário da Câmara - edição {numero[1]}", data))
            if link.texto().strip().lower() == "próxima" and href and not href.startswith(("#", "javascript:")):
                proxima = absoluto(url, href)
        if edicoes and not itens:
            raise ValueError("Listagem da Câmara sem edições reconhecidas: " + url)
        for origem, titulo, data in dict.fromkeys(itens):
            if controle.concluido(origem):
                continue
            try:
                detalhe = documento(rede.texto(origem))
                # Usar o endereço fornecido pelo portal, com os cookies da sessão.
                # Reabrir cada edição mantém o link de download atualizado.
                links = [absoluto(origem, a.attrs["href"]) for a in detalhe.todos("a") if "/portal/download/diario-oficial/" in a.attrs.get("href", "")]
                controle.baixar(rede, origem, titulo, data, links[:1])
            except FimDaRodada:
                raise
            except Exception as erro:
                registrar_erro(f"Câmara: {origem}: {erro}")
        if proxima == url:
            break
        url = proxima


ERROS = 0


def registrar_erro(mensagem):
    global ERROS
    ERROS += 1
    print("Pendente para a próxima rodada: " + mensagem, file=sys.stderr, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonte", choices=["prefeitura", "camara"], required=True)
    parser.add_argument("--minutos", type=int, default=25)
    parser.add_argument("--ano-inicial-camara", type=int, default=2024)
    args = parser.parse_args()
    rede = Rede(args.minutos)
    try:
        if args.fonte == "prefeitura":
            controle = Controle("prefeitura-atos", "prefeitura-atos.txt")
            controle.incorporar_acervo()
            prefeitura(rede, controle)
        else:
            controle = Controle("camara-diarios", "camara-diarios.txt")
            controle.incorporar_acervo()
            camara(rede, controle, args.ano_inicial_camara)
    except FimDaRodada:
        print("Limite da rodada atingido; os downloads registrados ficam salvos e os restantes serão retomados na próxima execução.", flush=True)
    except Exception as erro:
        registrar_erro(str(erro))
    return 1 if ERROS else 0


if __name__ == "__main__":
    sys.exit(main())
