# Tarefas: Ingestão de Áudio do YouTube

## 1. Dependências e documentação

- [x] Adicionar `yt-dlp` às dependências de produção.
- [x] Documentar no README o suporte a URLs do YouTube e o requisito de
      `ffmpeg` quando aplicável.
- [x] Atualizar exemplos de `/analyze` e `/transpose` com URL do YouTube.

## 2. Serviço de obtenção

- [x] Criar um classificador de URL do YouTube baseado em hostname, incluindo
      `youtube.com`, subdomínios e `youtu.be`.
- [x] Criar adaptador isolado para a API Python de `yt-dlp`.
- [x] Configurar melhor áudio, item único, diretório temporário, timeout,
      limite de tamanho e ausência de saída de log para a API.
- [x] Validar arquivo de saída, não-vazio e tamanho final.
- [x] Converter erros conhecidos e remover arquivos parciais em todos os
      caminhos de falha.
- [x] Executar a chamada bloqueante fora do event loop.

## 3. Integração da API

- [x] Atualizar `download_audio()` para escolher `yt-dlp` somente para YouTube
      e manter HTTPX para URL direta de áudio nos demais hosts.
- [x] Garantir que os dois endpoints reutilizem o mesmo carregador e continuem
      limpando seus temporários.
- [x] Atualizar descrições, exemplos e erros das operações OpenAPI.

## 4. Testes

- [x] Cobrir classificação de URL e prevenção contra hosts parecidos.
- [x] Cobrir sucesso, falhas, limite e limpeza do adaptador com mocks do
      `yt-dlp`.
- [x] Cobrir seleção YouTube versus URL direta no carregador.
- [x] Cobrir `/analyze` e `/transpose` com origem YouTube mockada e confirmar
      que contratos de resposta não mudaram.
- [ ] Executar toda a suíte `pytest` (bloqueado: ambiente atual não possui `uv`
      nem o módulo `pytest`).
