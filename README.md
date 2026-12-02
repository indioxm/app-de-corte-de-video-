# App de corte de vídeo

Aplicação desktop em Python para selecionar vídeos, visualizar trechos e realizar cortes usando FFmpeg.

## Recursos

- Interface gráfica com CustomTkinter
- Seleção e pré-visualização de vídeos
- Cortes automáticos e manuais
- Acompanhamento do progresso e cancelamento
- Suporte a codificação por CPU e, quando disponível, NVIDIA NVENC

## Requisitos

- Python 3.10 ou superior
- FFmpeg instalado e disponível no PATH do sistema
- Dependências Python listadas em `requirements.txt`

## Instalação

```bash
py -m pip install -r requirements.txt
```

## Execução

```bash
py video_cutter.py
```

## Observações

A disponibilidade de aceleração NVIDIA depende de uma GPU compatível e de uma instalação do FFmpeg com suporte a NVENC.
