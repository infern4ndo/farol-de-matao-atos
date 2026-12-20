# Farol de Matão — fontes dos atos oficiais

Este repositório guarda as fontes primárias usadas pelo projeto
[farol-de-matao](https://github.com/infern4ndo/farol-de-matao): os PDFs e os
textos dos atos oficiais da Prefeitura e da Câmara Municipal de Matão (SP).
As matérias ficam no repositório do projeto; aqui fica só o documento original.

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

- A data no nome do arquivo é a semana da edição (sexta-feira), a mesma usada
  nas pastas `publicacoes/AAAA-MM-DD/` do projeto.
- O `.pdf` é a cópia fiel do documento publicado; o `.txt` é o texto extraído,
  para busca. Os PDFs não são alterados.
- `edicoes.csv` liga cada edição ao link original e aos atos captados
  (detalhe de cada ato em `levantamento/AAAA/atos-AAAA.csv` do projeto).

Toda mudança entra por pull request.
