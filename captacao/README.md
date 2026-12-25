# Captação diária do Farol de Matão

Rotina independente, criada para Fernando Rossi. Executa no GitHub Actions todos os dias às **18h05**, no fuso **America/Sao_Paulo**, sem depender do computador ou navegador do responsável. O GitHub pode atrasar o início de tarefas agendadas.

## O que faz

1. Consulta os atos da Prefeitura em `https://www.matao.sp.gov.br/atos-oficiais`, percorrendo `?pagina=N`.
2. Consulta os dados anuais da Câmara em `https://www.camaramatao.sp.gov.br/portal/dados-abertos/diario-oficial/AAAA` e obtém os links das edições no catálogo oficial. O ano inicial é 2024, primeiro ano apresentado no catálogo consultado; os próximos anos entram automaticamente.
3. Baixa um arquivo por vez e registra cada transferência concluída no controle da respectiva fonte.
4. Nas rodadas seguintes, consulta esses controles para não repetir os itens concluídos.

Não abre, valida, testa, interpreta ou extrai texto dos documentos baixados. Não redige matérias e não publica no site. Não solicita nem lê `robots.txt`; o cliente também impede redirecionamentos para esse arquivo. Os PDFs da Prefeitura hospedados em `ecrie.com.br` são obtidos somente pelos links publicados nas páginas oficiais.

## Onde ficam os arquivos

| Origem | Documentos | Controle de downloads |
| --- | --- | --- |
| Prefeitura | `prefeitura-atos/` | `prefeitura-atos/prefeitura-atos.txt` |
| Câmara | `camara-diarios/` | `camara-diarios/camara-diarios.txt` |

Os controles são textos UTF-8, com colunas separadas por tabulação. Registram data/hora do download, data de publicação, título, nome do arquivo, URL de download, página de origem e conclusão do item. `item_concluido=sim` significa que todos os anexos encontrados foram transferidos, sem conferência de conteúdo. Uma falha de transferência não é registrada como download concluído.

Os controles começam vazios. A captação inicia pelos documentos mais recentes e percorre o histórico disponível, independentemente do acervo e das rotinas antigas. O histórico é incorporado gradualmente caso exceda o tempo de uma rodada. Não importe registros fictícios nem marque documentos como baixados somente porque constam de outro índice.

## Execução

O fluxo é `.github/workflows/captacao-farol.yml`. Na aba **Actions**, selecione **Captação diária do Farol de Matão**. O botão **Run workflow** permite executar uma rodada extra manualmente na branch padrão.

Não são necessários token pessoal, conta Microsoft, Entra, OpenAI ou segredo de API. A gravação usa o `GITHUB_TOKEN` do próprio fluxo com `contents: write`, respeitando as políticas do repositório. Somente as pastas `prefeitura-atos/` e `camara-diarios/` são incluídas nos commits automáticos.

Cada fonte tem até 25 minutos por rodada. As transferências concluídas são salvas mesmo quando outra transferência falha. O restante é retomado em uma rodada posterior. Há pausa de um segundo entre solicitações. Para respeitar o Git comum, arquivos acima de 99 MiB ficam pendentes e há um orçamento de 750 MiB por fonte/rodada. Esses limites são de armazenamento e execução, sem validação do conteúdo.

Se o envio ao repositório falhar, o fluxo tenta preservar as pastas como artefato por 30 dias. Erros de acesso aparecem nos registros do Actions e deixam a execução com falha. Não há relatórios editoriais ou mensagens externas. Em repositórios públicos, o GitHub pode desativar o agendamento depois de 60 dias sem atividade; nesse caso, é necessário reativar o fluxo.

Para pausar, use **Actions → Captação diária do Farol de Matão → Disable workflow**.
