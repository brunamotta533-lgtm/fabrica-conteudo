
import streamlit as st
import subprocess
import tempfile
import asyncio
import edge_tts
import textwrap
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
    "imagens de até 10 MB cada e 64 MB no total."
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

    if not imagens:
        st.error("Envie pelo menos uma imagem.")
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

            caminhos_imagens = []

            for i, imagem in enumerate(imagens):
                extensao_imagem = Path(imagem.name).suffix.lower()
                caminho = pasta / f"imagem_{i}{extensao_imagem}"
                caminho.write_bytes(imagem.getbuffer())
                caminhos_imagens.append(caminho)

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
