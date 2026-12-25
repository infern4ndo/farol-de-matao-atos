# Captação diária do Farol de Matão

Rotina independente, criada para Fernando Rossi. Executa no GitHub Actions todos os dias às **18h05**, no fuso **America/Sao_Paulo**, sem depender do computador ou navegador do responsável. O GitHub pode atrasar o início de tarefas agendadas.

## O que faz

1. Consulta os atos da Prefeitura em `https://www.matao.sp.gov.br/atos-oficiais`, percorrendo `?pagina=N`.
2. Consulta os dados anuais da Câmara em `https://www.camaramatao.sp.gov.br/portal/dados-abertos/diario-oficial/AAAA` e obtém os links das edições no catálogo oficial. O ano inicial é 2024, primeiro ano apresentado no catálogo consultado; os próximos anos entram automaticamente.
3. Baixa um arquivo por vez e registra cada transferência concluída no controle da respectiva fonte.
4. Consulta os controles e o acervo existente para não repetir downloads. Reconhece os anexos da Prefeitura pelo link do arquivo e os diários da Câmara pela página da edição.

Não abre, valida, testa, interpreta ou extrai texto dos documentos baixados. Não redige matérias e não publica no site. Não solicita nem lê `robots.txt`; o cliente também impede redirecionamentos para esse arquivo. Os PDFs da Prefeitura hospedados em `ecrie.com.br` são obtidos somente pelos links publicados nas páginas oficiais.

## Onde ficam os arquivos

| Origem | Documentos | Controle de downloads |
| --- | --- | --- |
| Prefeitura | `prefeitura-atos/` | `prefeitura-atos/prefeitura-atos.txt` |
| Câmara | `camara-diarios/` | `camara-diarios/camara-diarios.txt` |

Os controles são textos UTF-8, com colunas separadas por tabulação. Registram data/hora do download, data de publicação, título, nome do arquivo, URL de download, página de origem e conclusão do item. `item_concluido=sim` significa que todos os anexos encontrados foram transferidos, sem conferência de conteúdo. Uma falha de transferência não é registrada como download concluído.

Os controles incorporam o acervo já presente em `fontes/`, usando os vínculos de `fontes/AAAA/edicoes.csv` somente quando o arquivo correspondente existe no repositório. Em 25/12/2026 foram incorporadas 67 referências da Prefeitura (66 PDFs e uma planilha XLS) e 33 da Câmara. As rotinas antigas não são utilizadas.

O campo `arquivo` é relativo à pasta do controle. Assim, `../fontes/2026/prefeitura/...` ou `../fontes/2026/camara/...` aponta para um documento do acervo anterior, que permanece em seu local. Não há cópia nem novo download desses documentos. Os registros produzidos pela nova captação são preservados; quando uma edição da Câmara já estava registrada, sua referência passa a apontar para o arquivo do acervo anterior.

Datas desconhecidas de download ou publicação ficam vazias. A coluna `semana` do índice anterior é editorial e não é convertida em data de publicação. Na Prefeitura, a página de origem pode ficar vazia até o catálogo apresentar o respectivo link: o endereço do anexo já permite evitar o download. Se uma página reunir outros anexos ainda ausentes, apenas esses serão baixados. A cada rodada, o programa incorpora novas referências do índice que tenham arquivo presente, sem abrir ou validar o conteúdo dos documentos.

A captação inicia pelos documentos mais recentes e percorre o histórico disponível. O restante do histórico é incorporado gradualmente caso exceda o tempo de uma rodada. Linhas do índice sem arquivo próprio não são marcadas como download concluído.

## Execução

O fluxo é `.github/workflows/captacao-farol.yml`. Na aba **Actions**, selecione **Captação diária do Farol de Matão**. O botão **Run workflow** permite executar uma rodada extra manualmente na branch padrão.

Não são necessários token pessoal, conta Microsoft, Entra, OpenAI ou segredo de API. A gravação usa o `GITHUB_TOKEN` do próprio fluxo com `contents: write`, respeitando as políticas do repositório. Somente as pastas `prefeitura-atos/` e `camara-diarios/` são incluídas nos commits automáticos.

Cada fonte tem até 25 minutos por rodada. As transferências concluídas são salvas mesmo quando outra transferência falha. O restante é retomado em uma rodada posterior. Há pausa de um segundo entre solicitações. Para respeitar o Git comum, arquivos acima de 99 MiB ficam pendentes e há um orçamento de 750 MiB por fonte/rodada. Esses limites são de armazenamento e execução, sem validação do conteúdo.

Se o envio ao repositório falhar, o fluxo tenta preservar as pastas como artefato por 30 dias. Erros de acesso aparecem nos registros do Actions e deixam a execução com falha. Não há relatórios editoriais ou mensagens externas. Em repositórios públicos, o GitHub pode desativar o agendamento depois de 60 dias sem atividade; nesse caso, é necessário reativar o fluxo.

Para pausar, use **Actions → Captação diária do Farol de Matão → Disable workflow**.
