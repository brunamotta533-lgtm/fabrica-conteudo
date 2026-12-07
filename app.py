
import streamlit as st
import subprocess
import tempfile
import asyncio
import edge_tts
import hashlib
import textwrap
import difflib
import re
import unicodedata
import os
import shutil
import math
from pathlib import Path
from faster_whisper import WhisperModel

MAX_AUDIO_BYTES = 32 * 1024 * 1024
MAX_IMAGE_BYTES = 10 * 1024 * 1024
MAX_TOTAL_UPLOAD_BYTES = 64 * 1024 * 1024
MAX_SCRIPT_CHARACTERS = 20_000
MAX_AUDIO_SECONDS = 15 * 60


def localizar_ffmpeg(nome):
    """Localiza FFmpeg pelo PATH, ambiente ou instalação na Área de Trabalho."""
    variavel = "FFMPEG_PATH" if nome == "ffmpeg" else "FFPROBE_PATH"
    configurado = os.environ.get(variavel)
    if configurado:
        caminho = Path(configurado).expanduser()
        if caminho.is_dir():
            caminho = caminho / (f"{nome}.exe" if os.name == "nt" else nome)
        if caminho.is_file():
            return str(caminho.resolve())

    encontrado = shutil.which(nome)
    if encontrado:
        return encontrado

    desktop = Path.home() / "Desktop"
    executavel = f"{nome}.exe" if os.name == "nt" else nome
    candidatos = [
        desktop / "ffmpeg-9.1-essentials_build" / "ffmpeg-9.1-essentials_build" / "bin" / executavel,
        desktop / "ffmpeg" / "bin" / executavel,
    ]
    if desktop.exists():
        candidatos.extend(desktop.glob(f"ffmpeg-*-essentials_build*/bin/{executavel}"))
        candidatos.extend(desktop.glob(f"ffmpeg-*-essentials_build/ffmpeg-*-essentials_build/bin/{executavel}"))

    for candidato in candidatos:
        if candidato.is_file():
            return str(candidato)
    return None


def validar_executavel(caminho, nome):
    """Confirma que o binário inicia e responde ao sinalizador de versão."""
    if not caminho:
        return False, "não localizado"
    try:
        resultado = subprocess.run(
            [caminho, "-version"], capture_output=True, text=True,
            timeout=8, check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as erro:
        return False, str(erro)
    if resultado.returncode != 0:
        return False, (resultado.stderr or resultado.stdout or "falha ao iniciar").strip()[:300]
    primeira_linha = (resultado.stdout or "").splitlines()
    if not primeira_linha or nome.lower() not in primeira_linha[0].lower():
        return False, "o executável não se identificou como " + nome
    return True, primeira_linha[0]


FFMPEG = localizar_ffmpeg("ffmpeg")
FFPROBE = localizar_ffmpeg("ffprobe")
FFMPEG_OK, FFMPEG_STATUS = validar_executavel(FFMPEG, "ffmpeg")
FFPROBE_OK, FFPROBE_STATUS = validar_executavel(FFPROBE, "ffprobe")

st.set_page_config(
    page_title="Fábrica de Conteúdo",
    page_icon="🎬",
    layout="centered"
)

st.title("Fábrica de Conteúdo com IA")
st.write("Crie vídeos a partir de imagens e narração.")

if not FFMPEG_OK or not FFPROBE_OK:
    st.error("Não foi possível localizar e validar o FFmpeg e o FFprobe.")
    st.write(f"FFmpeg: {FFMPEG_STATUS}")
    st.write(f"FFprobe: {FFPROBE_STATUS}")
    st.info("Configure FFMPEG_PATH e FFPROBE_PATH com o caminho dos executáveis (ou com a pasta bin), ou inclua-os no PATH. O aplicativo não instala programas.")
    st.stop()

with st.expander("Diagnóstico do sistema", expanded=False):
    st.success("FFmpeg e FFprobe encontrados.")
    st.caption(f"FFmpeg: {FFMPEG} — {FFMPEG_STATUS}")
    st.caption(f"FFprobe: {FFPROBE} — {FFPROBE_STATUS}")

@st.cache_resource(show_spinner=False)
def carregar_modelo():
    return WhisperModel(
        "tiny",
        device="cpu",
        compute_type="int8",
        cpu_threads=1,
        num_workers=1
    )

def formatar_tempo_srt(segundos):
    milissegundos = round(segundos * 1000)

    horas = milissegundos // 3600000
    milissegundos %= 3600000

    minutos = milissegundos // 60000
    milissegundos %= 60000

    segundos_inteiros = milissegundos // 1000
    milissegundos %= 1000

    return (
        f"{horas:02}:{minutos:02}:"
        f"{segundos_inteiros:02},{milissegundos:03}"
    )

def criar_srt(segmentos):
    legendas = []

    for segmento in segmentos:
        texto_legenda = segmento.text.strip()

        if not texto_legenda:
            continue

        linhas = textwrap.wrap(
            texto_legenda,
            width=42,
            break_long_words=False,
            break_on_hyphens=False
        )

        texto_formatado = "\n".join(linhas)

        inicio = formatar_tempo_srt(segmento.start)
        fim = formatar_tempo_srt(segmento.end)

        legenda = (
            f"{len(legendas) + 1}\n"
            f"{inicio} --> {fim}\n"
            f"{texto_formatado}\n"
        )

        legendas.append(legenda)

    return "\n".join(legendas)


# ---------------------------------------------------------------------------
# LEGENDAS A PARTIR DO ROTEIRO (a partir de 2026-12-07)
# O roteiro é a fonte oficial do texto exibido; o Whisper fornece apenas as
# referências temporais (início/fim de cada segmento de fala). Isso evita que
# erros de reconhecimento ("condeus", "Angel se ocoração") apareçam na tela.
# LIMITAÇÃO DOCUMENTADA: a divisão proporcional de tempo dentro de um segmento
# NÃO é sincronização precisa de palavras — é apenas uma distribuição
# aproximada por tamanho de frase. A sincronização precisa por palavra é um
# trabalho futuro (fase Spotify, com word_timestamps do Whisper).
# Estrutura de cada legenda: {"texto", "inicio", "fim", "palavras",
# "casada", "confianca"} — "palavras" fica vazia (nível de frase); na fase
# futura ela guardará [{"palavra", "inicio", "fim"}] para o destaque
# palavra por palavra. "casada" é True só quando a frase encontrou um
# segmento com semelhança >= LIMIAR_SEMELHANCA; "confianca" é a semelhança
# medida (0,0 para frases apenas distribuídas por aproximação).
# CORREÇÃO 2026-12-07 (revisão ChatGPT, nota 8,5/10): antes, frases sem
# correspondência real eram distribuídas no tempo restante E contadas como
# casadas, então a cobertura podia indicar 100% com alinhamento parcial
# falho e o fallback não disparava. Agora a cobertura conta SOMENTE
# correspondências reais, frases aproximadas são marcadas e o limiar de
# semelhança subiu de 0,30 para 0,50.
# ---------------------------------------------------------------------------

# Semelhança mínima (0 a 1) para aceitar que uma frase do roteiro
# corresponde a um segmento reconhecido pelo Whisper. Valor 0,50, definido
# após os testes de 2026-12-07: as correspondências reais dos testes
# aprovados pontuaram acima de 0,80, enquanto transcrições de outro texto
# pontuaram abaixo de 0,40 — 0,50 separa os dois casos com folga. O valor
# antigo (0,30) aceitava associações fracas como casamento.
LIMIAR_SEMELHANCA = 0.50
# Cobertura REAL mínima (fração de frases com correspondência confirmada)
# para usar as legendas do roteiro. Abaixo disso, usa a transcrição.
COBERTURA_MINIMA_REAL = 0.50


# ---------------------------------------------------------------------------
# MODO SEM CUSTO — BANCO DE IMAGENS (a partir de 2026-12-07)
# O aplicativo escolhe sozinho as imagens de uma pasta local
# ("banco_imagens/", organizada por tema), sem chamar nenhum serviço pago
# e sem exigir chave de API. Custo: zero. Funciona offline.
# Origem das imagens do lote inicial: geradas pela Muse (Tony) com
# ferramenta de geração de imagem, sem custo, para uso livre nos vídeos
# da Bruna. Licença: uso livre nos vídeos dela; não são fotos de terceiros.
# Organização: banco_imagens/<tema>/<arquivo>.jpg, temas: devocional,
# ceu, natureza, noite, estrada, cidade.
# A integração paga com Gemini API fica PREPARADA (esqueleto desativado
# abaixo), mas NÃO é usada: nenhuma chamada de rede é feita e nenhuma
# chave é pedida. Decisão sobre os US$ 5 pré-pagos fica para depois do
# teste do modo gratuito (recomendação do ChatGPT, 2026-12-07).
# ---------------------------------------------------------------------------

# Máximo de imagens do banco por vídeo (limite autorizado; ChatGPT
# ajuste "e": ao atingir o limite, o processo para — nunca gera mais
# imagens automaticamente).
MAX_IMAGENS_BANCO = 6
PASTA_BANCO_IMAGENS = Path(__file__).resolve().parent / "banco_imagens"

# Palavras-chave por tema (comparação com o texto normalizado, sem acento).
TEMAS_BANCO = {
    "devocional": ["deus", "senhor", "fe", "oracao", "biblia", "salmo",
        "jesus", "paz", "bencao", "luz", "amanhecer", "igreja", "cruz",
        "espirito", "graca", "amor", "esperanca", "confianca", "perdao",
        "salvacao", "louvor", "adoracao", "misericordia", "eterno"],
    "ceu": ["ceu", "nuvem", "nuvens", "estrela", "estrelas", "lua", "sol",
        "por do sol", "entardecer", "firmamento"],
    "natureza": ["mar", "montanha", "montanhas", "floresta", "campo",
        "jardim", "rio", "lago", "arvore", "flor", "flores", "natureza",
        "terra", "criacao", "vale", "deserto", "oasis"],
    "noite": ["noite", "madrugada", "escuro", "sono", "descanso", "sonho"],
    "estrada": ["estrada", "caminho", "viagem", "carro", "rodovia",
        "jornada", "andar", "seguir", "passos"],
    "cidade": ["cidade", "rua", "predio", "neon", "urbano", "luzes"],
}


def chave_cache_banco(descricao, fonte, resolucao, formato):
    """Chave de reaproveitamento do banco.

    Ajuste obrigatório do ChatGPT: a chave inclui descrição + fonte
    (banco/gemini) + resolução + formato. Se qualquer um mudar, a imagem
    NÃO é reutilizada — evita reaproveitar uma imagem inadequada.
    """
    base = f"{descricao}|{fonte}|{resolucao}|{formato}"
    return hashlib.sha256(base.encode("utf-8")).hexdigest()[:16]


def classificar_tema(texto):
    """Descobre o tema de uma cena pelas palavras-chave (maior pontuação)."""
    texto_normalizado = normalizar_texto(texto or "")
    melhor_tema = "devocional"
    melhor_pontuacao = 0
    for tema, palavras in TEMAS_BANCO.items():
        pontuacao = sum(1 for palavra in palavras if palavra in texto_normalizado)
        if pontuacao > melhor_pontuacao:
            melhor_tema = tema
            melhor_pontuacao = pontuacao
    return melhor_tema


def listar_imagens_banco(tema):
    """Lista as imagens de um tema do banco (ordem alfabética, estável)."""
    pasta = PASTA_BANCO_IMAGENS / tema
    if not pasta.is_dir():
        return []
    return sorted(
        caminho for caminho in pasta.iterdir()
        if caminho.is_file()
        and caminho.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp")
    )


def escolher_imagem_banco(descricao_cena, indice_cena=0):
    """Escolhe uma imagem do banco para uma cena, pelo tema.

    Rotação determinística: cenas diferentes da mesma descrição usam
    imagens diferentes do tema (hash da descrição + índice da cena).
    Se o tema não tiver imagens, usa qualquer imagem do banco; se o
    banco estiver vazio, retorna (None, tema) — nunca quebra o vídeo.
    Retorna (caminho_ou_None, tema).
    """
    tema = classificar_tema(descricao_cena)
    imagens = listar_imagens_banco(tema)
    if not imagens and PASTA_BANCO_IMAGENS.is_dir():
        todas = []
        for subpasta in sorted(PASTA_BANCO_IMAGENS.iterdir()):
            if subpasta.is_dir():
                todas.extend(listar_imagens_banco(subpasta.name))
        imagens = todas
    if not imagens:
        return None, tema
    posicao = (
        hashlib.sha256(descricao_cena.encode("utf-8")).digest()[0]
        + indice_cena
    ) % len(imagens)
    return imagens[posicao], tema


def gerar_roteiro_visual(conteudo, tipo, duracao_audio=None):
    """Divide o conteúdo em cenas visuais (no máximo MAX_IMAGENS_BANCO).

    tipo "devocional": as frases do texto viram cenas agrupadas.
    tipo "musica": as cenas são distribuídas pela duração do áudio, a
    partir do tema/letra informados — o gerador NÃO escuta a música, por
    isso o tema precisa ser informado (ou usa "noite estrada" padrão).
    Retorna lista de {"texto", "descricao", "tema"}.
    """
    cenas = []
    if tipo == "devocional":
        frases = dividir_roteiro_em_frases(conteudo or "")
        if not frases:
            return []
        quantidade = min(MAX_IMAGENS_BANCO, len(frases))
        por_cena = math.ceil(len(frases) / quantidade)
        for inicio in range(0, len(frases), por_cena):
            grupo = frases[inicio:inicio + por_cena]
            texto_cena = " ".join(grupo)
            cenas.append({
                "texto": texto_cena,
                "descricao": texto_cena,
                "tema": classificar_tema(texto_cena),
            })
    else:  # musica
        tema_texto = (conteudo or "").strip() or "noite estrada"
        quantidade = 4
        if duracao_audio:
            quantidade = min(
                MAX_IMAGENS_BANCO,
                max(2, int(duracao_audio // 12)),
            )
        for _ in range(quantidade):
            cenas.append({
                "texto": tema_texto,
                "descricao": tema_texto,
                "tema": classificar_tema(tema_texto),
            })
    return cenas[:MAX_IMAGENS_BANCO]


def preparar_imagens_video(imagens_enviadas, usar_banco, cenas):
    """Reúne as imagens do vídeo: enviadas manualmente e/ou do banco.

    Retorna (fontes, obtidas, faltando):
    - fontes: lista de (nome_arquivo, bytes) pronta para salvar.
    - obtidas: quantas imagens do banco foram usadas.
    - faltando: quantas cenas ficaram SEM imagem (ajuste do ChatGPT:
      se uma imagem falhar depois de outras prontas, as concluídas são
      PRESERVADAS e o número de faltantes é informado — nada some).
    """
    fontes = []
    for imagem in (imagens_enviadas or []):
        fontes.append((imagem.name, bytes(imagem.getbuffer())))
    obtidas = 0
    faltando = 0
    usadas = set()  # evita repetir a mesma imagem do banco no vídeo
    if usar_banco:
        for indice, cena in enumerate(cenas or []):
            if obtidas >= MAX_IMAGENS_BANCO:
                break  # limite autorizado atingido: para, sem gerar mais
            caminho, tema_cena = escolher_imagem_banco(
                cena["descricao"], indice
            )
            if caminho is None:
                faltando += 1
                continue
            if caminho in usadas:
                lista_tema = listar_imagens_banco(tema_cena)
                if len(lista_tema) > 1:
                    posicao = (
                        lista_tema.index(caminho) + 1
                    ) % len(lista_tema)
                    for _ in range(len(lista_tema)):
                        if lista_tema[posicao] not in usadas:
                            caminho = lista_tema[posicao]
                            break
                        posicao = (posicao + 1) % len(lista_tema)
            usadas.add(caminho)
            try:
                fontes.append((caminho.name, caminho.read_bytes()))
                obtidas += 1
            except OSError:
                faltando += 1
    return fontes, obtidas, faltando


def obter_chave_gemini():
    """ESQUELETO DESATIVADO — modo pago (Gemini API).

    Retorna (None, mensagem). Nenhuma chamada de rede é feita e nenhuma
    chave é pedida ou lida. Quando (e se) a Bruna autorizar o modo pago,
    esta função passará a ler a variável de ambiente GEMINI_API_KEY.
    """
    return None, (
        "O modo Gemini (pago) não está ativo. "
        "Use o banco de imagens sem custo."
    )


def gerar_imagem_gemini(descricao):
    """ESQUELETO DESATIVADO — modo pago (Gemini API).

    Retorna (None, mensagem). Nenhuma imagem é gerada, nenhuma chamada
    de rede é feita e NADA é cobrado. Ativação futura exige: chave em
    variável de ambiente, confirmação da Bruna mostrando o custo
    estimado (que cobre SOMENTE as imagens — o roteiro visual também
    pode consumir tokens, então o valor nunca será apresentado como
    custo total garantido) e interrupção ao atingir o limite autorizado.
    """
    return None, (
        "O modo Gemini (pago) não está ativo. "
        "Nenhuma imagem foi gerada e nada foi cobrado."
    )


def normalizar_texto(texto):
    """Normaliza para comparação: minúsculas, sem acento e sem pontuação."""
    sem_acento = "".join(
        caractere for caractere in unicodedata.normalize("NFD", texto)
        if unicodedata.category(caractere) != "Mn"
    )
    sem_pontuacao = re.sub(r"[^a-z0-9 ]", " ", sem_acento.lower())
    return re.sub(r"\s+", " ", sem_pontuacao).strip()


def dividir_roteiro_em_frases(roteiro):
    """Divide o roteiro em frases por . ! ? … e quebra frases muito longas."""
    texto = re.sub(r"\s+", " ", roteiro).strip()
    if not texto:
        return []
    frases = re.split(r"(?<=[.!?…])\s+", texto)
    resultado = []
    for frase in frases:
        frase = frase.strip()
        if not frase:
            continue
        while len(frase) > 80:
            corte = frase.rfind(",", 0, 80)
            if corte <= 0:
                corte = frase.rfind(" ", 0, 80)
            if corte <= 0:
                break
            resultado.append(frase[:corte + 1].strip())
            frase = frase[corte + 1:].strip()
        if frase:
            resultado.append(frase)
    return resultado


def alinhar_frases_com_segmentos(frases, segmentos, duracao_audio=None):
    """Casa frases do roteiro com segmentos do Whisper, em ordem monotônica.

    Retorna (legendas, cobertura_real, frases_aproximadas):
    - legendas: registros {"texto", "inicio", "fim", "palavras": [],
      "casada": bool, "confianca": float}. "casada" é True só quando a
      frase encontrou um segmento com semelhança >= LIMIAR_SEMELHANCA;
      "confianca" é a semelhança medida (0,0 para frases apenas
      distribuídas por aproximação).
    - cobertura_real: fração de frases com correspondência REAL (0 a 1).
      Frases apenas distribuídas NÃO entram na cobertura.
    - frases_aproximadas: quantidade de frases posicionadas por
      distribuição proporcional, sem correspondência confirmada.
    duracao_audio (opcional): duração total do áudio em segundos. Quando
    informada, as frases apenas distribuídas ocupam o tempo restante do
    áudio após a última legenda; sem ela, ocupam só o que resta do último
    segmento. Tempos dentro de um segmento com várias frases são divididos
    de forma proporcional ao número de caracteres — aproximação, não
    sincronização precisa de palavras.
    """
    legendas = []
    indice_frase = 0
    total_frases = len(frases)
    frases_casadas = 0
    frases_aproximadas = 0
    ultimo_fim_segmento = 0.0

    for segmento in segmentos:
        if indice_frase >= total_frases:
            break
        inicio_segmento = segmento.start
        fim_segmento = segmento.end
        ultimo_fim_segmento = fim_segmento
        texto_segmento = normalizar_texto(segmento.text)
        if not texto_segmento:
            continue

        # Tenta casar até 6 frases seguintes com este segmento; fica com
        # a quantidade que mais se parece com o texto reconhecido. O teto
        # de 6 existe porque o Whisper às vezes junta muitas frases num só
        # segmento (narração curta sem pausas); com teto 3, frases repetidas
        # num segmento único ficavam sem correspondência (teste NEW-a).
        melhor_quantidade = 0
        melhor_pontuacao = 0.0
        for quantidade in (1, 2, 3, 4, 5, 6):
            if indice_frase + quantidade > total_frases:
                break
            candidato = normalizar_texto(
                " ".join(frases[indice_frase:indice_frase + quantidade])
            )
            pontuacao = difflib.SequenceMatcher(
                None, texto_segmento, candidato
            ).ratio()
            if pontuacao > melhor_pontuacao:
                melhor_pontuacao = pontuacao
                melhor_quantidade = quantidade

        if melhor_quantidade == 0 or melhor_pontuacao < LIMIAR_SEMELHANCA:
            # Segmento sem correspondência confiável no roteiro: não inventa
            # texto e NÃO conta como casamento.
            continue

        grupo = frases[indice_frase:indice_frase + melhor_quantidade]
        total_caracteres = sum(len(frase) for frase in grupo) or 1
        duracao_segmento = max(fim_segmento - inicio_segmento, 0.01)
        tempo_atual = inicio_segmento
        for posicao, frase in enumerate(grupo):
            if posicao == len(grupo) - 1:
                fim_frase = fim_segmento
            else:
                fim_frase = tempo_atual + duracao_segmento * len(frase) / total_caracteres
            legendas.append({
                "texto": frase,
                "inicio": tempo_atual,
                "fim": fim_frase,
                "palavras": [],
                "casada": True,
                "confianca": round(melhor_pontuacao, 3),
            })
            tempo_atual = fim_frase
        frases_casadas += melhor_quantidade
        indice_frase += melhor_quantidade

    # Frases que sobraram (o Whisper juntou ou pulou trechos): distribui
    # proporcionalmente no tempo após a última legenda, para que nenhuma
    # frase do roteiro desapareça — MAS marca como APROXIMAÇÃO
    # ("casada": False, "confianca": 0.0) e NÃO conta na cobertura real.
    # Se a cobertura real ficar abaixo de COBERTURA_MINIMA_REAL, o app usa
    # a transcrição (fallback) e estas legendas aproximadas nem chegam à
    # tela. Se a cobertura real for suficiente, o app avisa na tela que
    # parte das legendas é aproximada, sem apresentá-la como confirmada.
    if indice_frase < total_frases and legendas:
        ultimo_fim = legendas[-1]["fim"]
        fim_disponivel = (
            duracao_audio if duracao_audio else ultimo_fim_segmento
        )
        tempo_restante = max(fim_disponivel - ultimo_fim, 0.01)
        restantes = frases[indice_frase:]
        total_caracteres = sum(len(frase) for frase in restantes) or 1
        tempo_atual = ultimo_fim
        for posicao, frase in enumerate(restantes):
            if posicao == len(restantes) - 1:
                fim_frase = ultimo_fim + tempo_restante
            else:
                fim_frase = tempo_atual + tempo_restante * len(frase) / total_caracteres
            legendas.append({
                "texto": frase,
                "inicio": tempo_atual,
                "fim": fim_frase,
                "palavras": [],
                "casada": False,
                "confianca": 0.0,
            })
            tempo_atual = fim_frase
        frases_aproximadas = len(restantes)

    cobertura_real = frases_casadas / total_frases if total_frases else 0.0
    return legendas, cobertura_real, frases_aproximadas


def criar_srt_do_roteiro(legendas):
    """Gera o conteúdo SRT a partir das legendas alinhadas com o roteiro."""
    blocos = []
    for indice, legenda in enumerate(legendas, start=1):
        linhas = textwrap.wrap(
            legenda["texto"],
            width=42,
            break_long_words=False,
            break_on_hyphens=False
        )
        blocos.append(
            f"{indice}\n"
            f"{formatar_tempo_srt(legenda['inicio'])} --> "
            f"{formatar_tempo_srt(legenda['fim'])}\n"
            + "\n".join(linhas) + "\n"
        )
    return "\n".join(blocos)


modo = st.radio(
    "Como deseja adicionar o áudio?",
    ["Gerar narração por texto", "Enviar áudio pronto"]
)

texto = ""
voz = "pt-BR-FranciscaNeural"
audio_enviado = None

if modo == "Gerar narração por texto":
    texto = st.text_area(
        "Cole ou escreva seu roteiro:",
        height=180
    )

    voz_opcao = st.selectbox(
        "Escolha a voz:",
        ["Feminina – Francisca", "Masculina – Antônio"]
    )

    voz = (
        "pt-BR-FranciscaNeural"
        if voz_opcao.startswith("Feminina")
        else "pt-BR-AntonioNeural"
    )

else:
    audio_enviado = st.file_uploader(
        "Envie sua narração:",
        type=["mp3", "wav", "m4a", "aac", "ogg", "flac"]
    )


tema_musica = ""
if modo == "Enviar áudio pronto":
    tema_musica = st.text_input(
        "Tema, letra ou estilo visual da música (opcional):",
        placeholder="Ex.: noite, estrada, neon — ou cole um trecho da letra",
    )
    st.caption(
        "O aplicativo não escuta a música: as imagens do banco são "
        "escolhidas a partir deste tema. Sem tema, usa 'noite estrada'."
    )

st.subheader("Imagens do vídeo")

fonte_imagens = st.radio(
    "De onde vêm as imagens?",
    [
        "Enviar imagens",
        "Banco automático sem custo",
        "Enviar imagens + banco automático",
    ],
)


imagens = []
if "Enviar" in fonte_imagens:
    imagens = st.file_uploader(
        "Envie as imagens do vídeo (até 30):",
        type=["jpg", "jpeg", "png", "webp"],
        accept_multiple_files=True
    )

formato = st.selectbox(
    "Formato do vídeo:",
    ["YouTube horizontal (16:9)", "Shorts vertical (9:16)"]
)

movimento = st.selectbox(
    "Movimento das imagens:",
    ["Zoom suave", "Zoom mais intenso", "Sem zoom"]
)

st.divider()

st.subheader("Legendas automáticas")

adicionar_legendas = st.checkbox(
    "Gerar e inserir legendas automaticamente",
    value=True
)

tamanho_legenda = st.slider(
    "Tamanho das legendas:",
    min_value=20,
    max_value=42,
    value=28
)

st.caption(
    "O reconhecimento é feito em português. A primeira utilização pode demorar "
    "um pouco e requer baixar o modelo Whisper. Limites: áudio de até 32 MB, "
    "imagens de até 10 MB cada e 64 MB no total. O banco automático de imagens "
    "é gratuito e funciona sem internet; o modo Gemini (pago) não está ativo."
)


if st.button("CRIAR VÍDEO", type="primary"):

    if modo == "Gerar narração por texto" and not texto.strip():
        st.error("Digite o roteiro antes de continuar.")
        st.stop()

    if modo == "Gerar narração por texto" and len(texto) > MAX_SCRIPT_CHARACTERS:
        st.error(f"O roteiro excede o limite de {MAX_SCRIPT_CHARACTERS:,} caracteres.")
        st.stop()

    if modo == "Enviar áudio pronto" and audio_enviado is None:
        st.error("Envie um arquivo de áudio.")
        st.stop()

    usar_banco = "banco" in fonte_imagens.lower()
    if not imagens and not usar_banco:
        st.error(
            "Envie pelo menos uma imagem ou escolha o banco automático."
        )
        st.stop()

    if len(imagens) > 30:
        st.error("O limite é de 30 imagens.")
        st.stop()

    tamanho_audio = audio_enviado.size if audio_enviado is not None else 0
    tamanhos_imagens = [imagem.size for imagem in imagens]
    if tamanho_audio > MAX_AUDIO_BYTES:
        st.error("O áudio excede o limite de 32 MB. Comprima-o ou use um arquivo menor.")
        st.stop()
    if any(tamanho > MAX_IMAGE_BYTES for tamanho in tamanhos_imagens):
        st.error("Cada imagem pode ter no máximo 10 MB. Redimensione ou comprima as imagens maiores.")
        st.stop()
    if tamanho_audio + sum(tamanhos_imagens) > MAX_TOTAL_UPLOAD_BYTES:
        st.error("O conjunto de arquivos excede 64 MB. Reduza o tamanho dos uploads e tente novamente.")
        st.stop()

    try:
        with tempfile.TemporaryDirectory() as pasta_temp:

            pasta = Path(pasta_temp)

            caminho_audio = pasta / "narracao.mp3"

            if modo == "Gerar narração por texto":

                async def gerar_voz():
                    comunicador = edge_tts.Communicate(texto, voz)
                    await comunicador.save(str(caminho_audio))

                with st.spinner("Gerando narração..."):
                    asyncio.run(gerar_voz())

            else:
                extensao = Path(audio_enviado.name).suffix.lower() or ".mp3"
                caminho_audio = pasta / f"audio{extensao}"
                caminho_audio.write_bytes(audio_enviado.getbuffer())

            resultado = subprocess.run(
                [
                    FFPROBE,
                    "-v", "error",
                    "-show_entries", "format=duration",
                    "-of", "default=noprint_wrappers=1:nokey=1",
                    str(caminho_audio)
                ],
                capture_output=True,
                text=True,
                timeout=30,
            )

            if resultado.returncode != 0:
                raise Exception(
                    "Não foi possível identificar a duração do áudio."
                )

            try:
                duracao = float(resultado.stdout.strip())
            except (TypeError, ValueError):
                raise ValueError("O FFprobe não conseguiu ler a duração. Verifique se o áudio não está corrompido.") from None

            if not math.isfinite(duracao) or duracao <= 0:
                raise ValueError("O áudio está vazio ou possui duração inválida.")
            if duracao > MAX_AUDIO_SECONDS:
                raise ValueError("A narração excede o limite de 15 minutos. Use um áudio mais curto.")

            # IMAGENS: enviadas manualmente e/ou banco automático (sem custo).
            # As cenas do roteiro visual são montadas aqui porque, no vídeo
            # com música, a quantidade de cenas depende da duração do áudio.
            if modo == "Gerar narração por texto":
                cenas = gerar_roteiro_visual(texto, "devocional")
            else:
                cenas = gerar_roteiro_visual(
                    tema_musica, "musica", duracao_audio=duracao
                )
            fontes_imagem, obtidas_banco, faltando_banco = (
                preparar_imagens_video(imagens, usar_banco, cenas)
            )
            if not fontes_imagem:
                raise ValueError(
                    "Nenhuma imagem disponível: envie imagens ou use o "
                    "banco automático (verifique se a pasta "
                    "banco_imagens tem arquivos)."
                )
            if faltando_banco:
                st.warning(
                    f"{faltando_banco} cena(s) ficaram sem imagem no "
                    f"banco; o vídeo usa as {obtidas_banco} imagem(ns) "
                    "encontrada(s). As imagens já obtidas foram mantidas."
                )
            if obtidas_banco:
                st.info(
                    f"Banco automático: {obtidas_banco} imagem(ns) "
                    "escolhida(s) por tema, sem custo."
                )
            tamanho_total_imagens = sum(
                len(dados) for _nome, dados in fontes_imagem
            )
            if tamanho_total_imagens > MAX_TOTAL_UPLOAD_BYTES - tamanho_audio:
                raise ValueError(
                    "O conjunto de imagens excede 64 MB. Reduza o tamanho "
                    "dos uploads e tente novamente."
                )

            caminhos_imagens = []
            for i, (nome_imagem, dados_imagem) in enumerate(fontes_imagem):
                extensao_imagem = Path(nome_imagem).suffix.lower() or ".jpg"
                caminho = pasta / f"imagem_{i}{extensao_imagem}"
                caminho.write_bytes(dados_imagem)
                caminhos_imagens.append(caminho)

            # RECONHECIMENTO E CRIAÇÃO DAS LEGENDAS

            caminho_srt = pasta / "legendas.srt"
            srt_bytes = None

            if adicionar_legendas:

                with st.spinner(
                    "Reconhecendo a fala e criando as legendas..."
                ):
                    modelo = carregar_modelo()

                    segmentos, informacoes = modelo.transcribe(
                        str(caminho_audio),
                        language="pt",
                        beam_size=1,
                        vad_filter=True
                    )

                    segmentos = list(segmentos)

                    if not segmentos:
                        raise Exception(
                            "Não foi possível reconhecer a fala do áudio."
                        )

                    # Se o áudio veio de um roteiro, o roteiro é a fonte do
                    # texto e o Whisper fornece apenas os tempos. Se o áudio
                    # foi enviado pelo usuário (sem roteiro), ou o alinhamento
                    # não for confiável, usa a transcrição como antes.
                    # A cobertura usada aqui é a COBERTURA REAL (só frases
                    # com correspondência confirmada); frases apenas
                    # distribuídas por aproximação não contam.
                    usar_roteiro = (
                        modo == "Gerar narração por texto"
                        and texto.strip()
                    )
                    conteudo_srt = None
                    if usar_roteiro:
                        frases = dividir_roteiro_em_frases(texto)
                        (
                            legendas_roteiro,
                            cobertura_real,
                            frases_aproximadas,
                        ) = alinhar_frases_com_segmentos(
                            frases, segmentos, duracao_audio=duracao
                        )
                        if (
                            frases
                            and legendas_roteiro
                            and cobertura_real >= COBERTURA_MINIMA_REAL
                        ):
                            conteudo_srt = criar_srt_do_roteiro(legendas_roteiro)
                            if frases_aproximadas:
                                st.warning(
                                    f"Alinhamento parcial: {frases_aproximadas} "
                                    f"de {len(frases)} frases foram "
                                    "posicionadas por aproximação, sem "
                                    "correspondência confirmada no áudio."
                                )
                        else:
                            st.warning(
                                "O alinhamento do roteiro com o áudio não "
                                "foi confiável; as legendas usam a "
                                "transcrição automática."
                            )
                    if conteudo_srt is None:
                        conteudo_srt = criar_srt(segmentos)

                    if not conteudo_srt.strip():
                        raise Exception(
                            "O reconhecimento não produziu legendas."
                        )

                    caminho_srt.write_text(
                        conteudo_srt,
                        encoding="utf-8"
                    )

                    srt_bytes = caminho_srt.read_bytes()

            # CONFIGURAÇÃO DO VÍDEO

            if formato == "YouTube horizontal (16:9)":
                largura, altura = 1280, 720
            else:
                largura, altura = 720, 1280

            quantidade = len(caminhos_imagens)

            transicao = (
                min(0.8, duracao / (quantidade + 1))
                if quantidade > 1 else 0
            )

            tempo_base = (
                (duracao - transicao) / quantidade
                if quantidade > 1 else duracao
            )

            comando = [FFMPEG, "-y"]
            comando += ["-filter_complex_threads", "1"]

            for i, caminho in enumerate(caminhos_imagens):

                tempo_clipe = (
                    tempo_base + transicao
                    if quantidade > 1 else duracao
                )

                comando += [
                    "-loop", "1",
                    "-framerate", "30",
                    "-t", str(tempo_clipe),
                    "-i", str(caminho)
                ]

            indice_audio = quantidade

            comando += ["-i", str(caminho_audio)]

            filtros = []
            entradas = []

            for i in range(quantidade):

                escala = (
                    f"scale={largura}:{altura}:"
                    f"force_original_aspect_ratio=increase,"
                    f"crop={largura}:{altura},setsar=1"
                )

                if movimento == "Zoom suave":

                    movimento_filtro = (
                        "zoompan=z='min(zoom+0.0005,1.12)':"
                        "x='iw/2-(iw/zoom/2)':"
                        "y='ih/2-(ih/zoom/2)':"
                        f"d=1:s={largura}x{altura}:fps=30"
                    )

                elif movimento == "Zoom mais intenso":

                    movimento_filtro = (
                        "zoompan=z='min(zoom+0.001,1.20)':"
                        "x='iw/2-(iw/zoom/2)':"
                        "y='ih/2-(ih/zoom/2)':"
                        f"d=1:s={largura}x{altura}:fps=30"
                    )

                else:
                    movimento_filtro = "fps=30"

                filtros.append(
                    f"[{i}:v]{escala},{movimento_filtro},"
                    f"format=yuv420p,settb=AVTB,"
                    f"setpts=PTS-STARTPTS[v{i}]"
                )

                entradas.append(f"[v{i}]")

            # TRANSIÇÕES ENTRE IMAGENS

            if quantidade == 1:

                filtros.append(
                    f"{entradas[0]}null[vbase]"
                )

            else:

                atual = entradas[0]

                for i in range(1, quantidade):

                    saida = f"[mix{i}]"
                    offset = i * tempo_base

                    filtros.append(
                        f"{atual}{entradas[i]}"
                        f"xfade=transition=fade:"
                        f"duration={transicao}:"
                        f"offset={offset}{saida}"
                    )

                    atual = saida

                filtros.append(
                    f"{atual}null[vbase]"
                )

            # INSERÇÃO DAS LEGENDAS

            if adicionar_legendas:

                estilo = (
                    "FontName=Arial,"
                    f"FontSize={tamanho_legenda},"
                    "PrimaryColour=&H00FFFFFF,"
                    "OutlineColour=&H00000000,"
                    "BorderStyle=1,"
                    "Outline=2,"
                    "Shadow=1,"
                    "Alignment=2,"
                    "MarginV=60"
                )

                filtros.append(
                    "[vbase]"
                    "subtitles=filename=legendas.srt:"
                    f"force_style='{estilo}'"
                    "[vfinal]"
                )

            else:

                filtros.append(
                    "[vbase]null[vfinal]"
                )

            # ÁUDIO COM FADE IN E FADE OUT

            fade = min(1.0, duracao / 2)
            inicio_fade = max(0, duracao - fade)

            filtros.append(
                f"[{indice_audio}:a]"
                f"afade=t=in:st=0:d={fade},"
                f"afade=t=out:st={inicio_fade}:d={fade}"
                f"[aout]"
            )

            # RENDERIZAÇÃO FINAL

            saida_video = pasta / "video_pronto.mp4"

            comando += [
                "-filter_complex", ";".join(filtros),
                "-map", "[vfinal]",
                "-map", "[aout]",
                "-t", str(duracao),
                "-c:v", "libx264",
                "-preset", "ultrafast",
                "-threads", "1",
                "-crf", "28",
                "-pix_fmt", "yuv420p",
                "-c:a", "aac",
                "-b:a", "192k",
                "-movflags", "+faststart",
                str(saida_video)
            ]

            with st.spinner("Renderizando seu vídeo..."):
                processo = subprocess.run(
                    comando,
                    capture_output=True,
                    text=True,
                    cwd=str(pasta),
                )

            if processo.returncode != 0:
                detalhe = (processo.stderr or "").strip()[-2000:]
                if "No such filter" in detalhe and "subtitles" in detalhe:
                    raise RuntimeError(
                        "Esta instalação do FFmpeg não oferece suporte ao filtro de legendas. "
                        "Use uma compilação com libass ou desative as legendas automáticas."
                    )
                raise RuntimeError(
                    "O FFmpeg não conseguiu renderizar o vídeo. Verifique os arquivos e "
                    "o espaço livre em disco. Detalhe técnico: " + (detalhe or "sem saída de erro")
                )

            video_bytes = saida_video.read_bytes()

        # RESULTADOS

        st.success("Vídeo criado com sucesso!")

        st.video(video_bytes)

        st.download_button(
            "BAIXAR VÍDEO MP4",
            data=video_bytes,
            file_name="meu_video.mp4",
            mime="video/mp4"
        )

        if adicionar_legendas and srt_bytes:

            st.download_button(
                "BAIXAR LEGENDAS SRT",
                data=srt_bytes,
                file_name="legendas.srt",
                mime="text/plain"
            )

    except asyncio.TimeoutError:
        st.error("A geração de voz expirou. Verifique a conexão com a internet e tente novamente.")
    except subprocess.TimeoutExpired:
        st.error("O FFprobe demorou demais para analisar o áudio. Verifique se o arquivo é válido e tente novamente.")
    except (ConnectionError, OSError) as erro:
        st.error(f"Falha de conexão ou acesso a arquivo durante o processamento: {erro}")
    except (ValueError, RuntimeError) as erro:
        st.error(str(erro))
    except Exception as erro:
        st.error(f"Não foi possível concluir o vídeo ({type(erro).__name__}): {erro}")
