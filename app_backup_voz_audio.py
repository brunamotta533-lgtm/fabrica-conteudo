
import streamlit as st
import subprocess
import tempfile
import asyncio
import edge_tts
from pathlib import Path

FFMPEG = r"C:\Users\bruna\Desktop\ffmpeg-9.1-essentials_build\ffmpeg-9.1-essentials_build\bin\ffmpeg.exe"
FFPROBE = r"C:\Users\bruna\Desktop\ffmpeg-9.1-essentials_build\ffmpeg-9.1-essentials_build\bin\ffprobe.exe"

st.set_page_config(page_title="Fábrica de Conteúdo", page_icon="🎬", layout="centered")

st.title("Fábrica de Conteúdo com IA")
st.write("Crie vídeos a partir de imagens e narração.")

modo = st.radio(
    "Como deseja adicionar o áudio?",
    ["Gerar narração por texto", "Enviar áudio pronto"]
)

texto = ""
voz = "pt-BR-FranciscaNeural"
audio_enviado = None

if modo == "Gerar narração por texto":
    texto = st.text_area("Cole ou escreva seu roteiro:", height=180)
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

if st.button("CRIAR VÍDEO", type="primary"):
    if modo == "Gerar narração por texto" and not texto.strip():
        st.error("Digite o roteiro antes de continuar.")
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

    with st.spinner("Preparando seu vídeo..."):
        try:
            with tempfile.TemporaryDirectory() as pasta:
                pasta = Path(pasta)

                caminho_audio = pasta / "narracao.mp3"

                if modo == "Gerar narração por texto":
                    async def gerar_voz():
                        comunicador = edge_tts.Communicate(texto, voz)
                        await comunicador.save(str(caminho_audio))

                    asyncio.run(gerar_voz())
                else:
                    caminho_audio = pasta / f"audio.{audio_enviado.name.split('.')[-1]}"
                    caminho_audio.write_bytes(audio_enviado.getvalue())

                caminhos_imagens = []
                for i, imagem in enumerate(imagens):
                    caminho = pasta / f"imagem_{i}.png"
                    caminho.write_bytes(imagem.getvalue())
                    caminhos_imagens.append(caminho)

                resultado = subprocess.run(
                    [
                        FFPROBE, "-v", "error",
                        "-show_entries", "format=duration",
                        "-of", "default=noprint_wrappers=1:nokey=1",
                        str(caminho_audio)
                    ],
                    capture_output=True, text=True
                )

                if resultado.returncode != 0:
                    raise Exception("Não foi possível identificar a duração do áudio.")

                duracao = float(resultado.stdout.strip())

                if formato == "YouTube horizontal (16:9)":
                    largura, altura = 1920, 1080
                else:
                    largura, altura = 1080, 1920

                quantidade = len(caminhos_imagens)
                transicao = min(0.8, duracao / (quantidade + 1)) if quantidade > 1 else 0
                tempo_base = (duracao - transicao) / quantidade if quantidade > 1 else duracao

                comando = [FFMPEG, "-y"]
                for i, caminho in enumerate(caminhos_imagens):
                    tempo_clipe = tempo_base + transicao if quantidade > 1 else duracao
                    comando += [
                        "-loop", "1", "-framerate", "30",
                        "-t", str(tempo_clipe), "-i", str(caminho)
                    ]

                indice_audio = quantidade
                comando += ["-i", str(caminho_audio)]

                filtros = []
                entradas = []

                for i in range(quantidade):
                    escala = (
                        f"scale={largura}:{altura}:force_original_aspect_ratio=increase,"
                        f"crop={largura}:{altura},setsar=1"
                    )

                    if movimento == "Zoom suave":
                        movimento_filtro = (
                            f"zoompan=z='min(zoom+0.0005,1.12)':"
                            f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
                            f"d=1:s={largura}x{altura}:fps=30"
                        )
                    elif movimento == "Zoom mais intenso":
                        movimento_filtro = (
                            f"zoompan=z='min(zoom+0.001,1.20)':"
                            f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
                            f"d=1:s={largura}x{altura}:fps=30"
                        )
                    else:
                        movimento_filtro = "fps=30"

                    filtros.append(
                        f"[{i}:v]{escala},{movimento_filtro},"
                        f"format=yuv420p,settb=AVTB,setpts=PTS-STARTPTS[v{i}]"
                    )
                    entradas.append(f"[v{i}]")

                if quantidade == 1:
                    filtros.append(f"{entradas[0]}null[vfinal]")
                else:
                    atual = entradas[0]
                    for i in range(1, quantidade):
                        saida = f"[mix{i}]"
                        offset = i * tempo_base
                        filtros.append(
                            f"{atual}{entradas[i]}"
                            f"xfade=transition=fade:duration={transicao}:"
                            f"offset={offset}{saida}"
                        )
                        atual = saida
                    filtros.append(f"{atual}null[vfinal]")

                fade = min(1.0, duracao / 2)
                inicio_fade = max(0, duracao - fade)
                filtros.append(
                    f"[{indice_audio}:a]"
                    f"afade=t=in:st=0:d={fade},"
                    f"afade=t=out:st={inicio_fade}:d={fade}[aout]"
                )

                saida_video = pasta / "video_pronto.mp4"

                comando += [
                    "-filter_complex", ";".join(filtros),
                    "-map", "[vfinal]", "-map", "[aout]",
                    "-t", str(duracao),
                    "-c:v", "libx264", "-preset", "ultrafast",
                    "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "192k",
                    "-movflags", "+faststart",
                    str(saida_video)
                ]

                processo = subprocess.run(
                    comando, capture_output=True, text=True
                )

                if processo.returncode != 0:
                    raise Exception(processo.stderr[-2500:])

                video_bytes = saida_video.read_bytes()

            st.success("Vídeo criado com sucesso!")
            st.video(video_bytes)
            st.download_button(
                "BAIXAR VÍDEO MP4",
                data=video_bytes,
                file_name="meu_video.mp4",
                mime="video/mp4"
            )

        except Exception as erro:
            st.error(f"Erro ao criar o vídeo: {erro}")
