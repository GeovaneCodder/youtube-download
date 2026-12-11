# YouTube → MP3

App web em Python (Flask + yt-dlp) para baixar em MP3 vídeos de uma playlist do YouTube, escolhendo quais vídeos baixar, ou um vídeo avulso.

## Requisitos

- Python 3.10+
- [ffmpeg](https://ffmpeg.org/) no PATH (macOS: `brew install ffmpeg`)
- Recomendado: [deno](https://deno.com/) (`brew install deno`), que o yt-dlp usa para extrair dados do YouTube

## Instalação

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

## Como rodar

```bash
.venv/bin/python app.py
```

Depois abra http://localhost:5000 no navegador.

## Como usar

1. Cole o link de uma playlist ou de um vídeo avulso e clique em **Carregar**.
2. Marque ou desmarque os vídeos que quer baixar. Os botões **Marcar todos** e **Desmarcar todos** mudam a lista inteira.
3. Clique em **Baixar MP3** e acompanhe o progresso.
4. No fim, um vídeo sozinho é baixado como `.mp3` e vários vídeos vêm juntos em um `.zip`.

## Problemas comuns

- **Algum vídeo falha no download:** atualize o yt-dlp com `.venv/bin/pip install -U yt-dlp` e confira se o deno está instalado.
- **Erro na conversão:** confira se o `ffmpeg` está instalado e no PATH.
- **Espaço em disco:** os arquivos ficam numa pasta temporária do sistema (`yt_mp3_jobs`) e não são apagados automaticamente.

Baixe só conteúdo que você tem direito de baixar.
