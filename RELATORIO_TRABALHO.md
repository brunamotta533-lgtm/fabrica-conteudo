# RELATORIO_TRABALHO.md — Fábrica de Conteúdo com IA
Atualizado: 2026-12-07 14:00 (-03). Responsável pela execução: Tony (Muse).
Planejamento/supervisão: ChatGPT. Direção e aprovação final: Bruna.

## Acordo de trabalho em conjunto
- Muse: execução local, edição de arquivos, testes, geração de vídeos de teste, registro de alterações, cópias de segurança.
- ChatGPT: planejamento, análise de diagnósticos, avaliação de soluções, sugestões, revisão, próximas etapas.
- Bruna: decisões finais, prioridades, avaliação de resultados, autorização de publicações.
- Regras: trabalhar SOMENTE na cópia atualizada
  C:\Users\bruna\Desktop\Fabrica_Conteudo_Atualizada\Fabrica_Conteudo_Atualizada
  NUNCA modificar o projeto original C:\Users\bruna\Desktop\Fabrica_Conteudo.
  Não excluir funcionalidades, não instalar bibliotecas sem necessidade/autorização,
  registrar todas as modificações, testar antes de concluir, não publicar sem autorização.

## Diagnóstico inicial (2026-12-07)
- Pasta atualizada localizada: app.py (583 linhas), app_backup_voz_audio.py, LEIA-ME.txt,
  requirements.txt, .streamlit/config.toml. Sem .venv próprio (usa o .venv original).
- Ambiente: Python 3.13.17, FFmpeg 9.1 full build com libass, ffprobe OK.
  .venv original: streamlit, edge-tts 7.4.2, faster-whisper 1.2.1, av 18.1.1.
- Streamlit iniciado na cópia atualizada: HTTP 200 em localhost:8501 (parado após o teste).
- Achados: falta .venv próprio; Edge TTS sem timeout/retry; Whisper baixa modelo na 1ª vez;
  vozes Francisca/Antônio são as únicas opções; legenda estilo Spotify ainda não existe;
  automação por nicho ainda não existe. Nenhum arquivo do projeto original foi alterado.

## Teste funcional de ponta a ponta (2026-12-07)
Ambiente usado: .venv existente do projeto original (nenhum ambiente novo criado, nenhuma
biblioteca instalada). Pasta de teste criada DENTRO da cópia atualizada:
  teste_ponta_a_ponta/  (testar.py, imagem_teste_1.png, imagem_teste_2.png,
  narracao.mp3, legendas.srt, video_pronto.mp4, frame_t2.png, frame_t7.png)
Nenhuma alteração em app.py. Nenhuma alteração no projeto original.

Roteiro (pt-BR): "Bom dia com Deus. Que a paz do Senhor encha o seu coração hoje.
Confie no Senhor de todo o seu coração, e Ele guiará os seus passos."
Voz: pt-BR-FranciscaNeural (Edge TTS). Formato: 1280x720 (16:9). Legendas automáticas: sim.

### Resultados (7 itens solicitados)
1. MP4 gerado: SIM. video_pronto.mp4, 523 KB, 8,87 s, h264 + AAC.
2. Duas imagens aparecem: SIM. Quadro em t=2 s = imagem 1 (azul, média RGB 49,110,146);
   quadro em t=7 s = imagem 2 (marrom, média RGB 144,90,48). Transição entre elas confirmada.
3. Voz Francisca reproduzida: SIM. Narração gerada (53.136 bytes, 8,86 s) e presente
   como trilha de áudio AAC no MP4.
4. Legendas sincronizadas: PARCIALMENTE. SRT com 2 segmentos (0-4 s e 4-8 s), tempos
   corretos em relação ao áudio, legendas queimadas no vídeo. PORÉM o Whisper tiny
   transcreveu errado: "Bom dia, condeus, que a paz do Senhor Angel se ocoração hoje"
   e "confia no Senhor de todo o seu coração e ele guiar os seus passos."
   O correto seria "com Deus", "encha o seu coração", "Confie", "guiará".
   Causa provável: modelo tiny (menor precisão) + áudio curto. Ação proposta: testar
   modelo "base" ou "small", ou gerar as legendas a partir do roteiro com os tempos
   do Whisper (alinhamento por texto conhecido).
5. Vídeo reproduzível normalmente: SIM. ffprobe confirma streams de vídeo (h264,
   1280x720) e áudio (AAC), duração 8,87 s. Arquivo reproduzido/verificado após download.
6. Caminho exato do vídeo gerado:
   C:\Users\bruna\Desktop\Fabrica_Conteudo_Atualizada\teste_ponta_a_ponta\video_pronto.mp4
7. Erros ou alterações no código: NENHUMA alteração em app.py. Erro encontrado no
   TESTE VIA NAVEGADOR: o navegador em nuvem não alcança http://localhost:8501 do
   notebook (localhost dele não é o notebook). O teste foi executado via SSH direto
   no notebook, com o mesmo pipeline do app.py (Edge TTS + faster-whisper + ffmpeg).
   A interface Streamlit já havia sido verificada separadamente (HTTP 200).

## Arquivos modificados/criados (nesta sessão)
- Criado: teste_ponta_a_ponta/ (pasta + 8 arquivos de teste, listados acima).
- Criado: RELATORIO_TRABALHO.md (este arquivo), na raiz da cópia atualizada.
- Modificado: NENHUM arquivo existente do projeto (app.py intacto).
- Projeto original: NÃO tocado.

## Proposta técnica — legendas a partir do roteiro (2026-12-07, SEM alteração de código ainda)
Problema confirmado no teste: Whisper tiny acerta os tempos, mas erra as palavras
("condeus", "Angel se ocoração"). Verificado: faster-whisper 1.2.1 já instalado
suporta `word_timestamps=True` (confirmado no ambiente).

### Solução recomendada — em 2 fases, sem instalar nada novo
Fase 1 (imediata, risco baixo): legenda por frase a partir do roteiro.
- Guardar o roteiro digitado (já existe no app).
- Rodar o Whisper só para obter os tempos dos segmentos (0–4 s, 4–8 s no teste).
- Dividir o roteiro nas mesmas frases e distribuir cada frase dentro do tempo do
  segmento correspondente, proporcional ao tamanho da frase.
- Palavras exibidas = roteiro original, nunca a transcrição. Erros de reconhecimento
  somem. Funciona com o modelo tiny atual, sem custo extra de RAM.

Fase 2 (destaque estilo Spotify): legenda por palavra em formato ASS.
- Ativar `word_timestamps=True` no faster-whisper: cada palavra reconhecida vem
  com tempo de início e fim.
- Alinhar as palavras do roteiro com as palavras reconhecidas por semelhança
  (comparação de texto, sem biblioteca nova): palavra igual ou parecida herda o
  tempo do Whisper; palavra sem par usa interpolação entre as vizinhas.
- Gerar arquivo .ass com marcação de karaokê (\k) em vez de .srt — o .srt não
  suporta destaque por palavra, o .ass sim, e o FFmpeg já queima .ass com libass.
- Custo: o tiny dá tempos de palavra menos precisos; se ficar impreciso, testar o
  modelo "base" (~150 MB, ainda cabe nos 4 GB com 1 thread) antes de pensar em
  modelo maior. Nada de WhisperX ou alinhadores externos: pesados demais pro notebook.

### Regras mantidas
- Modo "áudio enviado" (sem roteiro): continua usando a transcrição do Whisper,
  pois não há texto original para usar como fonte.
- Nenhuma biblioteca nova nas duas fases; nada muda no projeto original.

## Solução técnica detalhada — legendas a partir do roteiro (2026-12-07, SEM alteração de código ainda)
Aprovada a Fase 1. Restrições: manter Whisper tiny, Python 3.13, FFmpeg 9.1,
4 GB de RAM, sem instalar bibliotecas, sem novo ambiente, sem tocar no original.
Base no código atual: `carregar_modelo()` (linhas 98-105) usa tiny/int8/1 thread;
`criar_srt(segmentos)` (linhas 124-153) usa `segmento.text` como fonte;
bloco de legendas (linhas 324-357) chama `modelo.transcribe(..., vad_filter=True)`;
queima via filtro `subtitles` (linhas 471-487); download do SRT (linhas 565-570).

### Arquitetura
O Whisper continua sendo o relógio; o roteiro passa a ser o texto. Nenhuma etapa
nova de download ou modelo novo. Só código Python com biblioteca padrão
(`re`, `difflib`, `unicodedata`, `textwrap` — já usado), custo de memória desprezível.

1. `dividir_roteiro_em_frases(roteiro)` — quebra o roteiro em frases pelas
   pontuações (. ! ? …). Frase muito longa (> ~80 caracteres) é dividida na vírgula
   ou em conjunção, para caber no tempo de fala e na tela (mesma largura 42 do SRT).
2. `alinhar_frases_com_segmentos(frases, segmentos)` — casa frases do roteiro com
   os segmentos do Whisper, em ordem (a narração segue o roteiro). Compara o texto
   normalizado (minúsculas, sem acento, sem pontuação) com `difflib.SequenceMatcher`;
   a frase ou grupo de frases com melhor semelhança herda o tempo daquele segmento.
   Ordem monotônica resolve frases repetidas ("Senhor" aparece 2x no teste).
3. `distribuir_tempos(frases, inicio, fim)` — quando um segmento contém mais de uma
   frase, divide o tempo proporcional ao número de caracteres de cada frase
   (caracteres ≈ tempo de fala). Início/fim do segmento não são alterados: as pausas
   que o Whisper detectou (vad_filter) são preservadas.
4. `criar_srt_do_roteiro(frases_alinhadas)` — reutiliza `formatar_tempo_srt` e a
   quebra de linha em 42 caracteres. Gera o mesmo `legendas.srt`, queimado pelo
   mesmo filtro, baixado pelo mesmo botão. A renderização não muda.

### Estrutura preparada para o futuro (estilo Spotify)
Cada legenda passa a ser um registro `{texto, inicio, fim, palavras: []}` — hoje
a lista `palavras` fica vazia (nível de frase). Na Fase 2, o mesmo registro ganha
palavras com tempos via `word_timestamps=True` (recurso já confirmado no
faster-whisper 1.2.1 instalado), e o .srt é trocado por .ass com marcação de
karaokê (\k), que o FFmpeg com libass já queima. Nenhuma mudança de formato agora.

### Segurança e fallbacks (nada some, nada piora)
- Modo "Enviar áudio pronto" (sem roteiro): continua o caminho atual
  `criar_srt(segmentos)` com a transcrição do Whisper.
- Se o alinhamento cobrir menos de 50% das frases do roteiro, ou o roteiro estiver
  vazio: volta ao SRT da transcrição e avisa na tela (st.warning). Nunca gera
  legenda vazia ou silenciosamente errada.
- Se o Whisper não reconhecer nada: mesmo erro atual, sem mudança de comportamento.

### Como será implementado (após aprovação)
1. Cópia de segurança de `app.py` antes de qualquer edição.
2. Adicionar as 4 funções novas logo após `criar_srt`, sem tocar nas existentes.
3. Alterar SOMENTE o bloco de legendas (linhas 324-357): se o modo for narração
   por texto e houver roteiro, usar o novo caminho; senão, o caminho atual.
4. Nenhuma outra linha muda: vozes, imagens, renderização, limites e downloads
   continuam iguais.

### Como será testado (antes de considerar concluído)
1. Teste unitário com o roteiro e o áudio do teste aprovado: o SRT deve conter
   exatamente as frases do roteiro, nos tempos 0–4 s e 4–8 s.
2. Teste de ponta a ponta completo (mesmo roteiro, 2 imagens, Francisca):
   verificar MP4 gerado, áudio, 2 imagens, SRT com o texto correto e reprodução.
3. Teste do fallback: modo áudio enviado, sem roteiro — deve gerar o SRT antigo
   da transcrição.
4. Teste com roteiro longo (10 frases, 3 imagens): verificar que nenhuma frase
   some e nenhum tempo se sobrepõe.
5. Memória: acompanhar o uso de RAM durante a renderização; esperado igual ao
   teste anterior (modelo tiny, 1 thread). Se subir, parar e reportar.
6. Regressão: Streamlit HTTP 200; projeto original intacto.

## Implementação — legendas a partir do roteiro (2026-12-07, APROVADO E TESTADO)
Backup feito ANTES da edição: `app_backup_antes_legendas_roteiro.py`
(18.073 bytes, hash igual ao app.py original). Projeto original NÃO tocado
(`C:\Users\bruna\Desktop\Fabrica_Conteudo\app.py`, última modificação
30/11/2026 17:02). Nenhuma biblioteca instalada, nenhum ambiente novo,
Whisper tiny mantido (int8, 1 thread). app.py passou de 18.073 para 25.906 bytes.

### O que mudou no app.py (cópia atualizada)
- Imports novos (biblioteca padrão do Python 3.13, sem instalar nada):
  `difflib`, `re`, `unicodedata`.
- Funções novas, logo após `criar_srt`:
  - `normalizar_texto` — minúsculas, sem acento, sem pontuação (só para comparar).
  - `dividir_roteiro_em_frases` — quebra por . ! ? …; frase > 80 caracteres divide na vírgula.
  - `alinhar_frases_com_segmentos` — casa frases com segmentos do Whisper em ordem
    monotônica, por semelhança (difflib, limiar 0,30); retorna legendas
    `{"texto", "inicio", "fim", "palavras": []}` e a cobertura (0–1). Frases sem
    par são distribuídas no tempo restante para nenhuma frase sumir.
  - `criar_srt_do_roteiro` — gera o SRT reutilizando `formatar_tempo_srt` e a quebra em 42 caracteres.
- Bloco de legendas alterado (única alteração fora das funções novas): se o modo
  for narração por texto e houver roteiro, usa o novo caminho; se a cobertura for
  < 0,50, ou o modo for áudio enviado, usa `criar_srt` (transcrição) como antes,
  com aviso na tela (st.warning).
- LIMITAÇÃO DOCUMENTADA (no código e aqui): a divisão proporcional de tempo dentro
  de um segmento NÃO é sincronização precisa de palavras — é aproximação por tamanho
  de frase. Sincronização precisa por palavra fica para a fase Spotify
  (word_timestamps + .ass com karaokê).
- Nada mais mudou: vozes, imagens, renderização, limites, downloads iguais.

### Testes executados no PC (2026-12-07, .venv existente, 31,5 s no total)
As funções foram carregadas diretamente do app.py modificado (AST), e o MP4 foi
renderizado com o mesmo filtro de legendas do app. Teste pela tela do navegador
não foi possível (navegador em nuvem não alcança o localhost do notebook);
a interface Streamlit com o app.py modificado foi verificada separadamente
(HTTP 200) e o servidor foi parado após o teste.
1. Roteiro aprovado: PASSOU. Cobertura 1,00. SRT com EXATAMENTE as 3 frases do
   roteiro (0–1,097 s / 1,097–4 s / 4–8 s), sem "condeus" nem "Angel", sem
   sobreposição de tempos.
2. MP4 completo 720p: PASSOU. `video_legendas_roteiro.mp4`, 543 KB, 8,93 s,
   h264 1280x720 + AAC. Quadro t=2 s = imagem 1 (azul); t=7 s = imagem 2 (marrom).
3. Áudio enviado sem roteiro: PASSOU. Caminho antigo preservado — SRT gerado pela
   transcrição do Whisper (com os erros antigos, como esperado sem roteiro).
4. Roteiro longo (10 frases, Salmo 23, 3 imagens): PASSOU. Cobertura 1,00,
   10/10 frases presentes, nenhum tempo sobreposto, `video_longo.mp4` 1,6 MB, 30,70 s.
5. Erros, pausas e sincronização: sem erros de execução. Pausas do Whisper (VAD)
   preservadas (início/fim dos segmentos intocados). Sincronização em nível de
   frase, não de palavra (limitação documentada).
6. Memória: pico de 229 MB no processo Python durante a transcrição do Whisper
   tiny — folgado nos 4 GB. Nenhum aumento em relação ao teste anterior.

### Arquivos gerados no PC
- `C:\Users\bruna\Desktop\Fabrica_Conteudo_Atualizada\Fabrica_Conteudo_Atualizada\app.py` (modificado)
- `C:\Users\bruna\Desktop\Fabrica_Conteudo_Atualizada\Fabrica_Conteudo_Atualizada\app_backup_antes_legendas_roteiro.py` (backup)
- `C:\Users\bruna\Desktop\Fabrica_Conteudo_Atualizada\teste_ponta_a_ponta\video_legendas_roteiro.mp4`
- `C:\Users\bruna\Desktop\Fabrica_Conteudo_Atualizada\teste_ponta_a_ponta\legendas_roteiro.srt`
- `C:\Users\bruna\Desktop\Fabrica_Conteudo_Atualizada\teste_ponta_a_ponta\video_longo.mp4`
- `C:\Users\bruna\Desktop\Fabrica_Conteudo_Atualizada\teste_ponta_a_ponta\legendas_longo.srt`
- `C:\Users\bruna\Desktop\Fabrica_Conteudo_Atualizada\teste_ponta_a_ponta\legendas_audio_enviado.srt`
- `C:\Users\bruna\Desktop\Fabrica_Conteudo_Atualizada\teste_ponta_a_ponta\testar_legendas_roteiro.py` (script dos testes)

## Próximas etapas propostas (aguardando definição do ChatGPT/Bruna)
1. Criar .venv próprio na cópia atualizada.
2. Fase Spotify: destaque de palavras/frases (word_timestamps + .ass karaokê).
3. Adicionar timeout/retry na geração de voz Edge TTS.
4. Testar vozes pt-BR mais naturais para conteúdo devocional.
