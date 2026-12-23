# Rotina do Diário Oficial da Câmara

Leva os PDFs do Diário Oficial da Câmara de Matão do site dela para `fontes/AAAA/camara/`, sem
passar pelo computador de ninguém. Roda no GitHub Actions
([`diario-camara.yml`](../.github/workflows/diario-camara.yml)).

**Situação: desligada.** O `robots.txt` do site da Câmara veda o acesso automático aos PDFs. A rotina
só é ligada com a autorização da Câmara e, sem ela, para antes de qualquer acesso.

## Como ligar

1. Em `diario_camara.json`, troque `false` por `true` e escreva em `autorizacao` o número do
   protocolo ou a data do documento. Não inclua dados pessoais: este repositório é público.
2. Em `diario-camara.yml`, retire o `#` das três linhas de `schedule`.
3. Depois do merge, em Actions > Diário Oficial da Câmara, clique em "Run workflow" e confira a
   primeira rodada. O site da Câmara pode recusar conexões vindas do GitHub; isso só se descobre aí.

Para desligar, volte `autorizado` para `false`.

## O que ela faz

1. Lê a lista de edições em `/portal/dados-abertos/diario-oficial/AAAA`.
2. Para cada edição posterior à última do acervo, acha a página e baixa o PDF: no máximo cinco por
   rodada, com dez segundos entre um acesso e outro, identificada como `FarolDeMatao`.
3. Confere se o número e a data impressos no PDF são os da lista. Se não forem, para sem gravar.
4. Grava o PDF, sem alteração, o texto extraído e a linha em `edicoes.csv`. As contagens de atos
   ficam vazias até a triagem.

A gravação vai direto para o `main`, sem pull request, e só na pasta `fontes/`.

## PDF baixado por uma pessoa

Funciona com a rotina desligada e não acessa o site:

```
python3 rotinas/diario_camara.py --arquivo diario.pdf --link https://www.camaramatao.sp.gov.br/portal/diario-oficial/ver/330
```

Testes: `python3 -m unittest discover -s rotinas/testes`.
