# Farol de Matão — fontes dos atos oficiais

Este repositório guarda as fontes primárias usadas pelo
[Farol de Matão](https://faroldematao.com.br/): os PDFs e os textos dos atos
oficiais da Prefeitura e da Câmara Municipal de Matão (SP). As matérias ficam
no site; aqui fica o documento original. Em caso de divergência, vale a
publicação oficial.

## Organização

```
fontes/
  AAAA/
    edicoes.csv          índice das edições lidas no ano
    prefeitura/          "Atos Oficiais DD.MM" (PDF semanal das sextas)
      AAAA-MM-DD-atos-oficiais-DD-MM.pdf
      AAAA-MM-DD-atos-oficiais-DD-MM.txt
    camara/              Diário Oficial da Câmara
      AAAA-MM-DD-diario-da-camara-no-NNN.pdf
      AAAA-MM-DD-diario-da-camara-no-NNN.txt
```

- A data no nome do arquivo é a semana da edição (sexta-feira), não a data
  de cada ato.
- O `.pdf` é a cópia fiel do documento publicado; o `.txt` é o texto extraído,
  para busca. Os PDFs não são alterados.
- `edicoes.csv` liga cada edição ao link original e à quantidade de atos
  captados. A lista de todos os atos lidos, um a um, está na página
  [Fontes oficiais](https://faroldematao.com.br/fontes-oficiais/) do site.

## Pasta `site/`

Guarda o que o próprio site lê e aplica: os textos já aprovados, com as suas
imagens, e as versões do tema e dos plugins do Farol. É gerada por um script;
não edite à mão. O `manifesto.json` traz o SHA-256 de cada arquivo.

## Pasta `rotinas/`

Traz a rotina que leva o Diário Oficial da Câmara para este acervo, hoje
desligada. Ver [`rotinas/README.md`](rotinas/README.md).

Toda mudança entra por pull request, salvo a gravação dessa rotina, quando
ligada, que só alcança a pasta `fontes/`.
