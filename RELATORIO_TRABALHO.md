# RELATORIO_TRABALHO.md — Fábrica de Conteúdo com IA
Atualizado: 2026-12-07 15:05 (-03). Responsável pela execução: Tony (Muse).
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

## CORREÇÃO DO ALINHAMENTO — revisão ChatGPT 8,5/10 (2026-12-07 15:05, APROVADO E TESTADO)
Revisão do ChatGPT sobre o código publicado no GitHub (leu app.py, relatório,
requirements.txt e LEIA-ME.txt): nota 8,5/10. Quatro testes aprovados, mas uma
fragilidade encontrada em `alinhar_frases_com_segmentos` — corrigida nesta etapa,
aprovada pela Bruna. Legendas estilo Spotify NÃO foram implementadas (adiadas
pelo ChatGPT até esta etapa ficar confiável). Nada de timeout Edge TTS nem
.venv próprio nesta etapa (pendências antigas, continuam abertas).

### Problema encontrado pelo ChatGPT
Frases sem correspondência real eram distribuídas no tempo restante E contadas
como casadas. A cobertura podia indicar 100% mesmo com alinhamento parcial
falho, e o fallback podia não disparar. O limiar de semelhança 0,30 era
permissivo demais e podia aceitar uma associação incorreta.

### O que mudou no app.py (cópia atualizada)
Backup feito ANTES da edição: `app_backup_antes_correcao_alinhamento.py`
(hash 7C68A999..., igual ao app.py pré-correção). app.py passou de 25.906 para
29.783 bytes. Nenhuma biblioteca instalada, nenhum ambiente novo, Whisper tiny
mantido (int8, 1 thread). Projeto original NÃO tocado.
- Novas constantes: `LIMIAR_SEMELHANCA = 0.50` e `COBERTURA_MINIMA_REAL = 0.50`.
- Cada legenda ganhou os campos `"casada": True/False` e `"confianca": float`
  (semelhança medida; 0,0 para frases apenas distribuídas).
- A cobertura agora é a COBERTURA REAL: conta SOMENTE frases com
  correspondência confirmada. Frases apenas distribuídas NÃO entram.
- Frases sem par continuam distribuídas (nenhuma frase some), mas marcadas
  como aproximação (`"casada": False`) e contadas em `frases_aproximadas`.
- Frases distribuídas passam a ocupar o tempo restante do ÁUDIO
  (novo parâmetro opcional `duracao_audio`), não só o resto do último segmento.
- Fallback: se a cobertura real for < 0,50, o app usa a transcrição do Whisper
  (`criar_srt`) com aviso na tela — o SRT do roteiro nem é gerado.
- Aviso novo na interface: quando o roteiro é usado mas há frases aproximadas,
  o app mostra quantas são ("Alinhamento parcial: X de N frases foram
  posicionadas por aproximação, sem correspondência confirmada no áudio").
  Legenda aproximada NUNCA é apresentada como sincronização confirmada.
- Correção extra encontrada pelo teste NEW-a: o alinhador tentava casar no
  máximo 3 frases por segmento, mas o Whisper às vezes junta 4+ frases num só
  segmento (narração curta sem pausas). O teto subiu para 6 frases por segmento;
  a escolha continua sendo a quantidade com MAIOR semelhança, então não há
  risco de casar frases a mais por engano.

### Justificativa do limiar 0,50 (medido nos testes, não chutado)
- Correspondências REAIS observadas: 0,54 a 1,00. A menor foi 0,54 (Salmo 23,
  "Deitar-me faz em verdes pastos..." — transcrição muito garbled: "Deitar me
  fazem ver dispastos"). As demais: 0,67–1,00 (roteiro aprovado 0,95; frases
  repetidas 0,79; parcial 0,91–1,00).
- NÃO correspondências (áudio de outro texto, teste NEW-c): nenhuma chegou a
  0,50 — cobertura real 0,00.
- Conclusão: 0,50 separa os dois casos com folga. Um limiar 0,60 rejeitaria
  um casamento verdadeiro (0,54); o antigo 0,30 aceitava associações fracas.
- Corte de cobertura real 0,50 mantido: abaixo disso, fallback automático.

### Testes executados no PC (2026-12-07, .venv existente, 35,9 s no total)
Script: `teste_correcao.py` (em teste_ponta_a_ponta). Funções carregadas do
app.py corrigido (AST); MP4 renderizado com o mesmo filtro de legendas do app.
Interface Streamlit com o app.py corrigido: HTTP 200 (servidor parado após).
4 antigos — TODOS PASSARAM NOVAMENTE:
1. OLD-1 roteiro aprovado: PASSOU. Cobertura real 1,00; 3/3 casadas (conf 0,95);
   SRT com EXATAMENTE as 3 frases do roteiro; 0 aproximadas.
2. OLD-2 MP4 completo 720p: PASSOU. `video_corr_aprovado.mp4`, 616 KB, 8,93 s,
   h264 1280x720 + AAC. Quadro t=2 s = imagem 1 (azul, RGB 48,111,148);
   t=7 s = imagem 2 (marrom, RGB 144,90,48).
3. OLD-3 áudio enviado sem roteiro: PASSOU. Caminho antigo preservado — SRT da
   transcrição do Whisper (com os erros antigos, como esperado sem roteiro).
4. OLD-4 Salmo 23 longo: PASSOU. Cobertura real 1,00; 11/11 casadas
   (conf 0,54–1,00); `video_corr_longo.mp4`, 1,9 MB, 35,83 s.
4 novos (5 casos, incluindo o limite) — TODOS PASSARAM:
5. NEW-a frases repetidas ("O Senhor é bom." x3 + "Deus é fiel."): PASSOU.
   Cobertura real 1,00; 4/4 casadas (conf 0,79); 0 aproximadas. (Antes da
   correção do teto 3→6, este teste FALHOU com cobertura 0,75 — foi o teste
   que revelou o problema.)
6. NEW-b frase ausente no áudio (roteiro com "Esta frase não foi falada."):
   PASSOU. Cobertura real 0,75; 3/4 casadas; 1 aproximada marcada
   (8,34–8,90 s, conf 0,00); roteiro usado com aviso. A frase ausente NÃO
   foi contada como casada.
7. NEW-c transcrição muito diferente (roteiro aprovado, áudio sobre céu/mar):
   PASSOU. Cobertura real 0,00; fallback acionado; o SRT gerado é a
   transcrição e NÃO contém o texto do roteiro.
8. NEW-d alinhamento parcial, metade narrada (4 de 8 frases): PASSOU.
   Cobertura real 0,50 (limite); roteiro usado + 4 aproximadas marcadas
   (conf 0,00). Observação honesta: as 4 aproximadas dividem só o fim do
   áudio (7,60–8,23 s) — ficam visíveis por pouco tempo, e o aviso na tela
   deixa claro que são aproximação, não sincronização confirmada.
9. NEW-d2 parcial abaixo do corte (3 de 8 frases): PASSOU. Cobertura real
   0,38; fallback acionado; SRT da transcrição, sem nenhuma legenda
   aproximada apresentada como confirmada.
- Memória: a medição de pico por contadores de processo nesta sessão remota
  retornou 0–3 MB (artefato — valor impossível para o Python + Whisper, e a
  transcrição rodou normalmente). Última medição válida: 229 MB de pico na
  sessão anterior, com o mesmo modelo tiny. A correção só soma comparações de
  texto curtas (difflib) e alguns campos por legenda — impacto de memória
  desprezível por construção; nenhum modelo ou biblioteca nova.

### Arquivos gerados/modificados no PC (nesta correção)
- `C:\Users\bruna\Desktop\Fabrica_Conteudo_Atualizada\Fabrica_Conteudo_Atualizada\app.py` (corrigido, 29.783 bytes)
- `C:\Users\bruna\Desktop\Fabrica_Conteudo_Atualizada\Fabrica_Conteudo_Atualizada\app_backup_antes_correcao_alinhamento.py` (backup pré-correção)
- `C:\Users\bruna\Desktop\Fabrica_Conteudo_Atualizada\teste_ponta_a_ponta\teste_correcao.py` (script dos testes)
- `C:\Users\bruna\Desktop\Fabrica_Conteudo_Atualizada\teste_ponta_a_ponta\video_corr_aprovado.mp4`
- `C:\Users\bruna\Desktop\Fabrica_Conteudo_Atualizada\teste_ponta_a_ponta\legendas_corr_aprovado.srt`
- `C:\Users\bruna\Desktop\Fabrica_Conteudo_Atualizada\teste_ponta_a_ponta\video_corr_longo.mp4`
- `C:\Users\bruna\Desktop\Fabrica_Conteudo_Atualizada\teste_ponta_a_ponta\legendas_corr_salmo.srt`
- `C:\Users\bruna\Desktop\Fabrica_Conteudo_Atualizada\teste_ponta_a_ponta\legendas_corr_audio_enviado.srt`
- `C:\Users\bruna\Desktop\Fabrica_Conteudo_Atualizada\teste_ponta_a_ponta\narr_corr_*.mp3` (narrações dos testes)

### Observação sobre a área de trabalho (mudança feita pela Bruna)
A Bruna organizou a área de trabalho manualmente: o projeto ORIGINAL foi
movido para `C:\Users\bruna\Desktop\Guardados\Fabrica_Conteudo` (app.py
intacto, última modificação 30/11/2026 17:02 — NÃO tocado). O `.venv` usado
nos testes passou a ser
`C:\Users\bruna\Desktop\Guardados\Fabrica_Conteudo\.venv\Scripts\python.exe`
(testado: importa streamlit, edge-tts e faster-whisper normalmente). A cópia
atualizada continua em
`C:\Users\bruna\Desktop\Fabrica_Conteudo_Atualizada\Fabrica_Conteudo_Atualizada`.
Caminhos antigos que apontavam para `Desktop\Fabrica_Conteudo` devem ser
atualizados para `Desktop\Guardados\Fabrica_Conteudo` nos próximos trabalhos.

## DESENHO TÉCNICO REVISADO — automação com geração de imagens via Gemini API (2026-12-07, SEM alteração de código — só planejamento para revisão do ChatGPT)
Resposta do ChatGPT à proposta: nota 8/10, direção aprovada com condições.
Correção central (verificada pela Muse em busca na web em 2026-12-07): a geração
de imagens pela API do Gemini NÃO é gratuita. Não há plano gratuito para saída
de imagem em nenhum modelo Nano Banana. Preços (tabela oficial Google):
- Gemini 3.1 Flash Lite Image (Nano Banana 2 Lite, `gemini-3.1-flash-lite-image`): US$ 0,0336 por imagem 1K — PRIMEIRA OPÇÃO.
- Gemini Nano Banana 2.1 (`gemini-nano-banana-2.1`): US$ 0,0336 por imagem 1K.
- Gemini 3.1 Flash Image (Nano Banana 2): US$ 0,067 por imagem 1K.
- Gemini 3 Pro Image (Nano Banana Pro): US$ 0,134 por imagem 1K/2K.
Custo estimado por vídeo (modelo Lite, 1K): 4 imagens = US$ 0,13; 6 imagens = US$ 0,20; 8 imagens = US$ 0,27. US$ 5 pré-pagos ≈ 148 imagens ≈ 18 vídeos de 8 imagens ou 37 vídeos de 4 imagens. A chave da API em si é gratuita; o que se paga é cada imagem gerada, e é preciso vincular faturamento (pré-pago). NADA será implementado que gere cobrança sem a Bruna saber e autorizar.
Alternativa SEM CUSTO (recomendada como modo padrão inicial): banco de imagens gerado pela Muse e guardado no notebook; o aplicativo escolhe imagens por tema/palavras-chave, sem chamar API. Custo zero, funciona offline.

### Fluxos separados (não é um fluxo só)
A. Vídeo com música enviada: entrada = áudio + campo opcional (tema, letra ou descrição do estilo visual). O gerador de imagens NÃO escuta a música; as cenas são distribuídas pela duração do áudio e descritas a partir do tema/letra informados.
B. Vídeo bíblico/devocional: entrada = texto bíblico + mensagem + estilo visual. O texto é interpretado e dividido numa sequência de cenas, cada uma com descrição visual própria.

### Funções novas (independentes, antes da interface principal; Whisper intocado)
- `obter_chave_gemini()` — lê a chave da variável de ambiente do Windows `GEMINI_API_KEY`. Nunca dentro do app.py, nunca no GitHub, nunca no relatório, nunca em mensagens de erro ou logs. Alternativa: segredos do Streamlit com o arquivo excluído do Git.
- `gerar_roteiro_visual(conteudo, tipo)` — divide o conteúdo em cenas (máx. inicial 6 por vídeo) e cria uma descrição visual por cena, com sufixo de estilo fixo para continuidade visual.
- `gerar_imagem_gemini(descricao)` — uma chamada por cena, modelo Lite; sem repetição automática ilimitada.
- `salvar_imagem_gerada(bytes)` — valida (PNG/JPEG válido, não vazio), redimensiona para a resolução do vídeo (1280x720 ou 720x1280) e guarda em `imagens_geradas/` com nome = hash da descrição (reaproveitamento: mesmo pedido reutiliza a imagem já gerada, sem pagar de novo).
- `preparar_imagens_video()` — reúne imagens enviadas manualmente e/ou geradas. A interface passa a oferecer a escolha; o bloqueio atual ("Envie pelo menos uma imagem") só vale quando nenhum dos dois modos for usado.

### Limites e confirmação (anti-cobrança)
- Máximo inicial: 6 imagens por vídeo. Antes de gerar, a tela mostra a quantidade e o custo estimado em US$ e pede confirmação da Bruna.
- Uma imagem por vez, processada e salva antes da próxima; nunca carregar todas em RAM (notebook 4 GB).
- Cache local por hash da descrição; Streamlit não regenera ao recarregar a página.

### Tratamento de erros
- Chave inválida → avisar que a chave precisa ser corrigida.
- Limite atingido (429) → interromper e informar.
- Faturamento não habilitado → informar que é preciso configurar o pré-pago.
- Falha temporária (5xx) → tentar novamente no máximo 2 vezes, depois parar.
- Imagem inválida/vazia → descartar e informar o erro.
- Sem internet → interromper sem perder o áudio ou o texto digitado.

### Riscos e como serão testados
1. Música não compreendida pelo gerador → teste: vídeo musical com tema informado vs. sem tema; verificar se as imagens combinam.
2. Continuidade visual entre cenas → teste: mesmo estilo em 6 cenas; verificar se cenário/cores se mantêm.
3. Memória/armazenamento (4 GB) → teste: gerar 6 imagens e renderizar o vídeo acompanhando RAM; esperado igual ao teste anterior + imagens em disco.
4. Cobrança/duplicação → teste: gerar, recarregar a página e gerar de novo o mesmo pedido; verificar que a 2ª vez reutiliza o cache e não chama a API.
5. Falhas → testes: chave inválida, sem internet, limite simulado; verificar mensagens e que nada é cobrado sem confirmação.

### Preservação
Whisper tiny, alinhamento de legendas (limiar 0,50, cobertura real), vozes Francisca/Antônio, FFmpeg, limites atuais e todas as funcionalidades existentes permanecem. Só muda a entrada de imagens. Backup antes de qualquer edição; trabalho só na cópia atualizada; sem Spotify nesta etapa.

## MODO SEM CUSTO — automação de imagens (2026-12-07, APROVADO PELO CHATGPT 9/10, EM IMPLEMENTAÇÃO)
Desenho aprovado pelo ChatGPT (nota 9/10) com 5 ajustes obrigatórios, todos
aplicados (ver "O que mudou" abaixo). Decisão da Bruna: implementar o modo
sem custo; os US$ 5 pré-pagos do Gemini ficam para depois do teste do modo
gratuito. Nenhuma chamada paga, nenhuma chave de API exigida.

### PARTE 1 — Pesquisa de alternativas gratuitas (verificada na web em 2026-12-07)
Fontes: documentação oficial Pollinations (APIDOCS.md), FreeAPI.watch
("Free Stock Photo APIs 2026", verificado em dezembro de 2026),
blog.laozhang.ai ("Free Image API in 2026", 10/10/2026).
1. Pollinations Classic API (https://image.pollinations.ai/prompt/{prompt}):
   VERIFICADO — gratuito, sem cadastro, sem chave, chamada HTTP GET simples.
   Limites confirmados: 1 imagem por vez por IP, com pelo menos 45 s entre
   pedidos; área máxima 768x768 px; cada imagem gratuita carrega um pequeno
   logo Pollinations no canto; sem garantia de funcionamento ("best effort",
   limites podem mudar). DECISÃO: NÃO implementado agora — resolução baixa
   para vídeo 720p, logo na imagem e espera de 45 s por imagem (6 imagens
   = ~5 min) pioram o resultado; fica registrado como opção futura opcional.
2. Unsplash API: VERIFICADO — gratuita, licença Unsplash (uso comercial
   liberado, sem atribuição obrigatória), 50 requisições/hora em modo demo
   (1.000/hora após aprovação). Exige cadastro por e-mail e chave de API.
   DECISÃO: não implementado agora — exige chave/cadastro e devolve fotos
   existentes (não gera imagens por tema devocional específico); opção
   futura se o banco local ficar pequeno.
3. Pexels API: VERIFICADO — gratuita e com bom volume (200/hora, 20.000/mês),
   MAS a emissão de novas chaves está PAUSADA desde o início de outubro de
   2026, sem data de reabertura. DECISÃO: descartado — não dá para obter
   chave nova.
4. Pixabay API: VERIFICADO — gratuita, 100 requisições/60 s, licença
   Pixabay (uso comercial liberado), fotos/ilustrações/vídeos/música.
   Exige cadastro por e-mail e chave; regras pedem baixar e guardar as
   imagens (sem hotlink permanente). DECISÃO: não implementado agora —
   mesma razão do Unsplash (chave + fotos existentes); opção futura.
5. Openverse (WordPress): VERIFICADO — sem chave, mídia com licença aberta
   (800M+ itens), mas a licença varia por arquivo e a atribuição varia.
   DECISÃO: descartado para uso automático — risco de licença/atribuição
   por arquivo sem revisão humana.
6. Picsum: VERIFICADO — sem chave, sem cadastro, mas devolve fotos
   ALEATÓRIAS, sem busca por tema. DECISÃO: descartado — não serve para
   escolher imagem por tema da cena.
7. Modelos locais (ex.: Stable Diffusion no notebook): DESCARTADO por
   inviabilidade confirmada — precisam de GPU com vários GB de VRAM (o
   notebook tem Intel UHD integrada e 4 GB de RAM no total); em CPU a
   geração de uma imagem levaria muitos minutos e travaria o computador.
8. Gemini API (Nano Banana): já verificado na etapa anterior — NÃO é
   gratuito (US$ 0,0336 por imagem 1K no modelo Lite, sem plano gratuito);
   fica como modo pago opcional futuro, desativado.
CONCLUSÃO DA PESQUISA: a opção sem custo mais segura e imediata é o banco
local de imagens geradas pela Muse (custo zero, offline, sem chave, sem
logo, em 1280x720 ou maior). Pollinations fica como segunda opção futura
(se a Bruna aceitar o logo e a espera de 45 s por imagem).

### O que mudou no app.py (cópia atualizada)
Backup feito ANTES da edição: `app_backup_antes_modo_sem_custo.py`
(hash igual ao app.py pré-edição, verificado no PC). app.py passou de
29.783 para 41.727 bytes. Nenhuma biblioteca instalada, nenhum ambiente
novo, Whisper tiny mantido, projeto original NÃO tocado.
- Pasta nova `banco_imagens/` na cópia atualizada, organizada por tema:
  devocional (3 imagens), ceu (1), natureza (1), noite (1), estrada (1),
  cidade (1) — total 8 imagens 2048x1152 (16:9), JPG.
  Origem: geradas pela Muse (Tony) com ferramenta de geração de imagem,
  sem custo, para uso livre nos vídeos da Bruna. Licença: uso livre nos
  vídeos dela; não são fotos de terceiros e não exigem atribuição.
  Arquivos: devocional-amanhecer.jpg, devocional-biblia.jpg,
  devocional-oracao.jpg, ceu-nuvens.jpg, natureza-lago.jpg,
  noite-estrelas.jpg, estrada-por-do-sol.jpg, cidade-noite.jpg.
- Funções novas (antes da interface principal):
  `gerar_roteiro_visual(conteudo, tipo, duracao_audio)` — devocional:
  frases do texto viram cenas agrupadas (máx. 6); música: cenas
  distribuídas pela duração do áudio a partir do tema/letra (o gerador
  NÃO escuta a música).
  `classificar_tema(texto)` — tema da cena por palavras-chave.
  `escolher_imagem_banco(descricao, indice)` — escolhe por tema, com
  rotação (cenas diferentes usam imagens diferentes do tema); sem imagem
  no tema, usa qualquer imagem do banco; banco vazio retorna None.
  `listar_imagens_banco(tema)` — lista estável por tema.
  `preparar_imagens_video(enviadas, usar_banco, cenas)` — reúne enviadas
  e/ou banco; devolve (fontes, obtidas, faltando).
  `chave_cache_banco(descricao, fonte, resolucao, formato)` — hash SHA256
  dos quatro itens (ajuste do ChatGPT).
  `obter_chave_gemini()` e `gerar_imagem_gemini()` — ESQUELETO DESATIVADO:
  retornam mensagem de que o modo pago não está ativo; nenhuma chamada
  de rede, nenhuma chave pedida, nada cobrado. Escolha justificada: é a
  opção mais segura — o código pago existe só como estrutura, sem nenhum
  caminho que possa gastar dinheiro por engano.
- Interface: escolha da origem das imagens — "Enviar imagens", "Banco
  automático sem custo" ou "Enviar imagens + banco automático". No modo
  áudio enviado, campo opcional "Tema, letra ou estilo visual da música".
  O bloqueio "Envie pelo menos uma imagem" agora só vale quando nenhum
  modo foi escolhido. O app avisa quantas imagens do banco foram usadas
  e quantas cenas ficaram sem imagem (imagens já obtidas são mantidas).
- Os 5 ajustes obrigatórios do ChatGPT: (a) cache por hash com descrição
  + fonte + resolução + formato; (b) previsto no código/relatório que a
  confirmação futura do modo pago dirá que o valor cobre SOMENTE as
  imagens (o roteiro visual também pode consumir tokens — nunca será
  custo total garantido); (c) origem, licença e organização do banco
  especificadas acima; (d) falha preserva as imagens concluídas e informa
  quantas faltaram; (e) limite de 6 imagens por vídeo, com interrupção ao
  atingi-lo, sem gerar novas automaticamente.
- Preservado: Whisper tiny, alinhamento de legendas (limiar 0,50,
  cobertura real), vozes Francisca/Antônio, FFmpeg, limites e downloads.
  Legendas estilo Spotify NÃO implementadas nesta etapa.

### Testes do modo sem custo (PC, 2026-12-07, .venv existente)
Script: `testar_modo_sem_custo.py` (em teste_ponta_a_ponta). Funções
carregadas do app.py modificado (AST); MP4s renderizados com o mesmo
pipeline do app (Edge TTS + Whisper tiny + FFmpeg). Interface Streamlit
verificada separadamente (HTTP 200, servidor parado após o teste).
1. TESTE (a) vídeo devocional com banco: PASSOU. Roteiro Salmo 23 (6
   frases), voz Francisca, 6 cenas, 6/6 imagens obtidas do banco, 0
   faltando; cobertura real das legendas 1,00, 0 aproximadas.
   `video_banco_devocional.mp4`, 2.973.196 bytes, 15,96 s, h264 1280x720
   + AAC. Quadro t=2 s RGB (101,80,64) ≠ quadro final RGB (127,113,96):
   imagens diferentes aparecem ao longo do vídeo.
2. TESTE (b) vídeo musical com banco: PASSOU. Áudio enviado + tema
   "noite estrada neon": 2 cenas, tema "noite", 2/2 imagens obtidas,
   0 faltando. `video_banco_musica.mp4`, 283.431 bytes, 6,22 s.
3. TESTE (c) modo manual antigo: PASSOU. 2 imagens enviadas passam por
   `preparar_imagens_video` sem banco (0 do banco, 0 faltando) e o vídeo
   renderiza: `video_banco_manual.mp4`, 511.712 bytes.
4. TESTE (d) nenhum modo / banco vazio / Gemini desativado: PASSOU.
   Sem imagens e sem banco → fontes vazias (o app mostra o erro e para).
   Banco vazio simulado → `escolher_imagem_banco` retorna None sem
   quebrar. `obter_chave_gemini()` e `gerar_imagem_gemini()` retornam a
   mensagem de modo desativado; nenhuma chamada de rede. Chave de cache
   difere quando a resolução muda.
5. TESTE (e) Streamlit com app.py modificado: PASSOU. HTTP 200 em
   localhost:8501 (servidor parado após o teste).
- Observação honesta: com 5 cenas devocionais e só 3 imagens no tema
  devocional, 2 imagens se repetem no vídeo (não há como evitar com o
  lote inicial de 8). A rotação evita repetir enquanto houver imagens
  diferentes no tema; ampliar o banco (mais imagens por tema) resolve.
  Custo total desta etapa: zero.

### Arquivos gerados/modificados no PC (nesta etapa)
- `C:\Users\bruna\Desktop\Fabrica_Conteudo_Atualizada\Fabrica_Conteudo_Atualizada\app.py` (modificado, 41.727 bytes)
- `C:\Users\bruna\Desktop\Fabrica_Conteudo_Atualizada\Fabrica_Conteudo_Atualizada\app_backup_antes_modo_sem_custo.py` (backup)
- `C:\Users\bruna\Desktop\Fabrica_Conteudo_Atualizada\Fabrica_Conteudo_Atualizada\banco_imagens\` (8 imagens, 6 temas)
- `C:\Users\bruna\Desktop\Fabrica_Conteudo_Atualizada\teste_ponta_a_ponta\testar_modo_sem_custo.py` (script dos testes)

## Próximas etapas propostas (aguardando definição do ChatGPT/Bruna)
1. Criar .venv próprio na cópia atualizada.
2. Fase Spotify: destaque de palavras/frases (word_timestamps + .ass karaokê).
3. Adicionar timeout/retry na geração de voz Edge TTS.
4. Testar vozes pt-BR mais naturais para conteúdo devocional.
