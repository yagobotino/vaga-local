# Vaga Local

Aplicativo desktop open source para encontrar vagas por perfil e organizar um
kanban local. Sem IA, sem conta, sem Notion e sem servidor web.

**Estado: protótipo 0.1.0. Não há executável Windows validado ou release binária.**

## Implementado
- Perfil configurável: busca, localização, remoto, termos obrigatórios/excluídos.
- Coleta manual Indeed Brasil via JobSpy (até 20 resultados, últimos 7 dias).
- Kanban com seis colunas; selecionar card e usar “Mover selecionada”.
- Cadastro manual por link, notas locais e exportação JSON do kanban.
- Descrição e link, persistência SQLite, deduplicação por URL sem rastreadores.
- Reimportação preserva a coluna; erros não apagam o histórico.
- Coleta em thread para não bloquear a janela; intervalo mínimo de um minuto.

Termos são comparados por substring sem acentos na descrição/título, não por IA.
“Compatível” não garante salário, senioridade, remoto Brasil ou elegibilidade.

## Rodar do código
Python 3.11–3.13 com Tk (no Linux pode exigir pacote python3-tk).

```sh
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
python -m pip install -e .
python -m vaga_local
```

Dados ficam em `%LOCALAPPDATA%/VagaLocal` no Windows e
`~/.local/share/VagaLocal` nos demais sistemas. O perfil é salvo ao buscar.
Não guarde credenciais nesse diretório. Dados ficam em texto/SQLite sem criptografia.
A busca envia termos e localização ao portal; portanto exige internet.
“Abrir anúncio” usa o navegador padrão, sem enviar candidatura.

## Windows EXE
Em Windows, com Python e o ambiente virtual ativo:

```powershell
.\build-windows.ps1
```

Saída prevista: `dist/VagaLocal/VagaLocal.exe`. Distribuir a pasta inteira.
Não é instalador nem executável único. Script ainda não validado no Windows.
Antes de distribuir: validar runtime, inventariar licenças transitivas, revisar
segurança e incluir avisos de terceiros. Não há CI remota paga habilitada.

## Limitações e próximos cards
- Validar coleta real no Brasil (nenhuma consulta de vagas foi disparada no desenvolvimento inicial).
- Validar janela no Windows e build .exe.
- Agendamento/monitoramento periódico ainda NÃO implementado.
- Adicionar conectores de APIs públicas e importação de backups.
- Adicionar salário/regime/senioridade e indicador de encerramento.
- Sem drag-and-drop nesta primeira versão; movimentação por botão.
- Sem automação LinkedIn/Gupy, login ou candidaturas automáticas.
- Bloqueios podem ocorrer: respeitar termos de cada fonte; sem contornar CAPTCHA ou bloqueios.
- Deduplicação entre portais diferentes ainda não implementada.

## Desenvolvimento
```sh
PYTHONPATH=src python -m unittest discover -s tests
```

Contribuições: não subir dados pessoais, currículos, banco ou tokens. Mudanças de
conectores devem manter falhas explícitas e nunca confundir bloqueio com zero vagas.

## Licença
MIT para o código próprio. Veja LICENSE e THIRD_PARTY_NOTICES.md.

## Cadastro, notas e exportação
Use **Nova vaga** para informar cargo, empresa e URL. Não acessamos o link para
extrair conteúdo automaticamente. Se a URL já existe, a atualização exige
confirmação e preserva notas e coluna. Selecione um card e use **Notas** para editar.
**Exportar JSON** inclui todo o histórico, descrições e notas: revise antes de
compartilhar. A exportação não inclui o perfil. Importação/restauração ainda pendente.
