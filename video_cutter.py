import customtkinter as ctk

from tkinter import filedialog, messagebox

import subprocess
import os
import sys
import threading
import re
import tempfile
import uuid
import time
import shutil

from PIL import Image


# =========================================================
# CONFIGURAÇÃO
# =========================================================

ctk.set_appearance_mode("dark")

# =========================================================
# PALETA
# =========================================================

COLOR_BG = "#0B1020"
COLOR_CARD = "#121A2F"
COLOR_CARD_2 = "#192541"

COLOR_BORDER = "#293A5C"

COLOR_ACCENT = "#00B8FF"
COLOR_ACCENT_HOVER = "#0095D0"

COLOR_GREEN = "#20D6A3"
COLOR_GREEN_HOVER = "#16B98A"

COLOR_RED = "#FF4D67"
COLOR_RED_HOVER = "#E63D56"

COLOR_TEXT = "#F5F7FA"
COLOR_TEXT_MUTED = "#8EA0BD"

CONTENT_MAX_WIDTH = 640


class VideoCutter(ctk.CTk):

    def __init__(self):

        super().__init__()

        self.title("Cortador de Vídeo")
        self.geometry("820x950")
        self.minsize(700, 600)
        self.resizable(True, True)

        self.configure(
            fg_color=COLOR_BG
        )

        # =================================================
        # VARIÁVEIS
        # =================================================

        self.video_path = None
        self.video_duration = 0
        self.last_output_path = None

        self.preview_ctk_image = None
        self.scrub_ctk_image = None

        self._preview_after_id = None

        self.is_processing = False
        self.current_process = None

        # Lista de GPUs NVIDIA
        self.nvidia_gpus = []

        # Modo selecionado
        self.selected_render = "Rápido"

        # =================================================
        # CONTAINER
        # =================================================

        self.main_frame = ctk.CTkScrollableFrame(
            self,
            fg_color=COLOR_BG,
            scrollbar_button_color=COLOR_BORDER,
            scrollbar_button_hover_color=COLOR_ACCENT
        )

        self.main_frame.pack(
            fill="both",
            expand=True
        )

        self.content_frame = ctk.CTkFrame(
            self.main_frame,
            fg_color="transparent"
        )

        self.content_frame.pack(
            fill="x",
            pady=10
        )

        # =================================================
        # TÍTULO
        # =================================================

        self.header_frame = ctk.CTkFrame(
            self.content_frame,
            fg_color="transparent"
        )

        self.header_frame.pack(
            pady=(10, 20),
            fill="x"
        )

        self.title_label = ctk.CTkLabel(
            self.header_frame,
            text="✂️  Cortador de Vídeo",
            font=("Segoe UI", 30, "bold"),
            text_color=COLOR_TEXT
        )

        self.title_label.pack()

        self.subtitle_label = ctk.CTkLabel(
            self.header_frame,
            text="Corte, divida e renderize seus vídeos rapidamente",
            font=("Segoe UI", 13),
            text_color=COLOR_TEXT_MUTED
        )

        self.subtitle_label.pack(
            pady=(4, 0)
        )

        # =================================================
        # SELECIONAR VÍDEO
        # =================================================

        self.select_card = ctk.CTkFrame(
            self.content_frame,
            fg_color=COLOR_CARD,
            corner_radius=16,
            border_width=1,
            border_color=COLOR_BORDER
        )

        self.select_card.pack(
            pady=(0, 18),
            padx=30,
            fill="x"
        )

        self.select_button = ctk.CTkButton(
            self.select_card,
            text="📁  Selecionar Vídeo",
            width=CONTENT_MAX_WIDTH - 80,
            height=48,
            corner_radius=12,
            font=("Segoe UI", 15, "bold"),
            fg_color=COLOR_ACCENT,
            hover_color=COLOR_ACCENT_HOVER,
            command=self.select_video
        )

        self.select_button.pack(
            pady=(20, 10)
        )

        self.file_label = ctk.CTkLabel(
            self.select_card,
            text="Nenhum vídeo selecionado",
            font=("Segoe UI", 13),
            text_color=COLOR_TEXT_MUTED
        )

        self.file_label.pack(
            pady=(0, 4)
        )

        self.duration_label = ctk.CTkLabel(
            self.select_card,
            text="⏱️ Duração: --:--:--",
            font=("Segoe UI", 15, "bold"),
            text_color=COLOR_TEXT
        )

        self.duration_label.pack(
            pady=(4, 20)
        )

        # =================================================
        # RENDERIZAÇÃO
        # =================================================

        self.render_frame = ctk.CTkFrame(
            self.content_frame,
            fg_color=COLOR_CARD,
            corner_radius=16,
            border_width=1,
            border_color=COLOR_BORDER
        )

        self.render_frame.pack(
            pady=(0, 18),
            padx=30,
            fill="x"
        )

        self.render_title = ctk.CTkLabel(
            self.render_frame,
            text="🎮  Dispositivo de renderização",
            font=("Segoe UI", 17, "bold"),
            text_color=COLOR_TEXT
        )

        self.render_title.pack(
            pady=(18, 8)
        )

        self.render_description = ctk.CTkLabel(
            self.render_frame,
            text="Escolha como o vídeo será processado",
            font=("Segoe UI", 12),
            text_color=COLOR_TEXT_MUTED
        )

        self.render_description.pack(
            pady=(0, 10)
        )

        self.render_menu = ctk.CTkOptionMenu(
            self.render_frame,
            values=[
                "⚡ Rápido — Sem renderizar",
                "🖥️ CPU — libx264"
            ],
            width=430,
            height=42,
            corner_radius=10,
            fg_color=COLOR_CARD_2,
            button_color=COLOR_ACCENT,
            button_hover_color=COLOR_ACCENT_HOVER,
            dropdown_fg_color=COLOR_CARD_2,
            dropdown_hover_color=COLOR_ACCENT,
            command=self.change_render_mode
        )

        self.render_menu.pack(
            pady=(0, 8)
        )

        self.gpu_label = ctk.CTkLabel(
            self.render_frame,
            text="🔍 Verificando placa de vídeo...",
            font=("Segoe UI", 12),
            text_color=COLOR_TEXT_MUTED
        )

        self.gpu_label.pack(
            pady=(0, 18)
        )

        # Detectar GPUs
        self.detect_gpu()

        # =================================================
        # CORTE AUTOMÁTICO
        # =================================================

        self.auto_frame = ctk.CTkFrame(
            self.content_frame,
            fg_color=COLOR_CARD,
            corner_radius=16,
            border_width=1,
            border_color=COLOR_BORDER
        )

        self.auto_frame.pack(
            pady=(0, 18),
            padx=30,
            fill="x"
        )

        self.auto_title = ctk.CTkLabel(
            self.auto_frame,
            text="⚙️  Corte automático",
            font=("Segoe UI", 17, "bold"),
            text_color=COLOR_TEXT
        )

        self.auto_title.grid(
            row=0,
            column=0,
            columnspan=3,
            pady=(18, 14)
        )

        self.parts_label = ctk.CTkLabel(
            self.auto_frame,
            text="Número de partes:",
            font=("Segoe UI", 13),
            text_color=COLOR_TEXT_MUTED
        )

        self.parts_label.grid(
            row=1,
            column=0,
            padx=(20, 10),
            pady=10
        )

        self.parts_entry = ctk.CTkEntry(
            self.auto_frame,
            placeholder_text="Ex: 10",
            width=110,
            height=36,
            corner_radius=10
        )

        self.parts_entry.grid(
            row=1,
            column=1,
            padx=10,
            pady=10
        )

        self.calculate_button = ctk.CTkButton(
            self.auto_frame,
            text="Calcular",
            width=110,
            height=36,
            corner_radius=10,
            fg_color=COLOR_CARD_2,
            hover_color=COLOR_ACCENT,
            command=self.calculate_parts
        )

        self.calculate_button.grid(
            row=1,
            column=2,
            padx=(10, 20),
            pady=10
        )

        self.part_duration_label = ctk.CTkLabel(
            self.auto_frame,
            text="📦 Cada parte: --:--:--",
            font=("Segoe UI", 13),
            text_color=COLOR_TEXT_MUTED
        )

        self.part_duration_label.grid(
            row=2,
            column=0,
            columnspan=3,
            pady=(2, 10)
        )

        self.cut_parts_button = ctk.CTkButton(
            self.auto_frame,
            text="✂️  CORTAR EM PARTES",
            width=CONTENT_MAX_WIDTH - 80,
            height=42,
            corner_radius=12,
            font=("Segoe UI", 14, "bold"),
            fg_color=COLOR_ACCENT,
            hover_color=COLOR_ACCENT_HOVER,
            command=self.start_auto_cut
        )

        self.cut_parts_button.grid(
            row=3,
            column=0,
            columnspan=3,
            pady=(4, 20)
        )

        # =================================================
        # CORTE MANUAL
        # =================================================

        self.manual_frame = ctk.CTkFrame(
            self.content_frame,
            fg_color=COLOR_CARD,
            corner_radius=16,
            border_width=1,
            border_color=COLOR_BORDER
        )

        self.manual_frame.pack(
            pady=(0, 18),
            padx=30,
            fill="x"
        )

        self.manual_title = ctk.CTkLabel(
            self.manual_frame,
            text="✂️  Corte manual",
            font=("Segoe UI", 17, "bold"),
            text_color=COLOR_TEXT
        )

        self.manual_title.pack(
            pady=(18, 14)
        )

        self.time_frame = ctk.CTkFrame(
            self.manual_frame,
            fg_color="transparent"
        )

        self.time_frame.pack(
            pady=(0, 5)
        )

        # =================================================
        # INÍCIO
        # =================================================

        self.start_label = ctk.CTkLabel(
            self.time_frame,
            text="Início (HH:MM:SS)",
            font=("Segoe UI", 12),
            text_color=COLOR_TEXT_MUTED
        )

        self.start_label.grid(
            row=0,
            column=0,
            padx=15,
            pady=(0, 4)
        )

        self.start_entry = ctk.CTkEntry(
            self.time_frame,
            placeholder_text="00:00:00",
            width=150,
            height=36,
            corner_radius=10
        )

        self.start_entry.grid(
            row=1,
            column=0,
            padx=15,
            pady=(0, 10)
        )

        # =================================================
        # FIM
        # =================================================

        self.end_label = ctk.CTkLabel(
            self.time_frame,
            text="Fim (HH:MM:SS)",
            font=("Segoe UI", 12),
            text_color=COLOR_TEXT_MUTED
        )

        self.end_label.grid(
            row=0,
            column=1,
            padx=15,
            pady=(0, 4)
        )

        self.end_entry = ctk.CTkEntry(
            self.time_frame,
            placeholder_text="00:00:10",
            width=150,
            height=36,
            corner_radius=10
        )

        self.end_entry.grid(
            row=1,
            column=1,
            padx=15,
            pady=(0, 10)
        )

        # =================================================
        # NOME
        # =================================================

        self.name_label = ctk.CTkLabel(
            self.manual_frame,
            text="Nome do arquivo:",
            font=("Segoe UI", 12),
            text_color=COLOR_TEXT_MUTED
        )

        self.name_label.pack(
            pady=(6, 4)
        )

        self.name_entry = ctk.CTkEntry(
            self.manual_frame,
            placeholder_text="video_cortado.mp4",
            width=350,
            height=36,
            corner_radius=10
        )

        self.name_entry.pack(
            pady=(0, 14)
        )

        # =================================================
        # BOTÃO MANUAL
        # =================================================

        self.cut_button = ctk.CTkButton(
            self.manual_frame,
            text="✂️  CORTAR VÍDEO",
            width=CONTENT_MAX_WIDTH - 80,
            height=46,
            corner_radius=12,
            font=("Segoe UI", 15, "bold"),
            fg_color=COLOR_ACCENT,
            hover_color=COLOR_ACCENT_HOVER,
            command=self.start_cut
        )

        self.cut_button.pack(
            pady=(4, 16)
        )

        # =================================================
        # CANCELAR
        # =================================================

        self.cancel_button = ctk.CTkButton(
            self.manual_frame,
            text="⛔ Cancelar processamento",
            width=250,
            height=36,
            corner_radius=10,
            font=("Segoe UI", 12, "bold"),
            fg_color=COLOR_RED,
            hover_color=COLOR_RED_HOVER,
            state="disabled",
            command=self.cancel_processing
        )

        self.cancel_button.pack(
            pady=(0, 12)
        )

        # =================================================
        # STATUS
        # =================================================

        self.status_label = ctk.CTkLabel(
            self.manual_frame,
            text="Pronto",
            font=("Segoe UI", 12),
            text_color=COLOR_TEXT_MUTED
        )

        self.status_label.pack(
            pady=(0, 8)
        )

        # =================================================
        # PROGRESSO
        # =================================================

        self.progress = ctk.CTkProgressBar(
            self.manual_frame,
            width=CONTENT_MAX_WIDTH - 100,
            height=14,
            corner_radius=7,
            progress_color=COLOR_GREEN,
            fg_color=COLOR_CARD_2
        )

        self.progress.pack(
            pady=(0, 5)
        )

        self.progress.set(0)

        self.progress_percent_label = ctk.CTkLabel(
            self.manual_frame,
            text="0%",
            font=("Segoe UI", 12, "bold"),
            text_color=COLOR_GREEN
        )

        self.progress_percent_label.pack(
            pady=(0, 4)
        )

        self.progress_time_label = ctk.CTkLabel(
            self.manual_frame,
            text="Tempo restante: --",
            font=("Segoe UI", 11),
            text_color=COLOR_TEXT_MUTED
        )

        self.progress_time_label.pack(
            pady=(0, 18)
        )

        # =================================================
        # PRÉVIA ORIGINAL
        # =================================================

        self.scrub_frame = ctk.CTkFrame(
            self.content_frame,
            fg_color=COLOR_CARD,
            corner_radius=16,
            border_width=1,
            border_color=COLOR_BORDER
        )

        self.scrub_frame.pack(
            pady=(0, 18),
            padx=30,
            fill="x"
        )

        self.scrub_title = ctk.CTkLabel(
            self.scrub_frame,
            text="🎬  Prévia do vídeo original",
            font=("Segoe UI", 15, "bold"),
            text_color=COLOR_TEXT
        )

        self.scrub_title.pack(
            pady=(18, 12)
        )

        self.scrub_image_label = ctk.CTkLabel(
            self.scrub_frame,
            text="Selecione um vídeo para ver a prévia",
            font=("Segoe UI", 12),
            text_color=COLOR_TEXT_MUTED,
            fg_color=COLOR_BG,
            corner_radius=12,
            width=400,
            height=225
        )

        self.scrub_image_label.pack(
            pady=(0, 10)
        )

        self.scrub_time_label = ctk.CTkLabel(
            self.scrub_frame,
            text="00:00:00",
            font=("Segoe UI", 13, "bold"),
            text_color=COLOR_TEXT
        )

        self.scrub_time_label.pack(
            pady=(0, 4)
        )

        self.scrub_slider = ctk.CTkSlider(
            self.scrub_frame,
            from_=0,
            to=1,
            number_of_steps=200,
            state="disabled",
            progress_color=COLOR_ACCENT,
            button_color=COLOR_ACCENT,
            button_hover_color=COLOR_ACCENT_HOVER,
            command=self.on_scrub_slider_change
        )

        self.scrub_slider.pack(
            pady=(0, 14),
            padx=24,
            fill="x"
        )

        self.scrub_slider.set(0)

        self.scrub_buttons_frame = ctk.CTkFrame(
            self.scrub_frame,
            fg_color="transparent"
        )

        self.scrub_buttons_frame.pack(
            pady=(0, 18)
        )

        self.use_as_start_button = ctk.CTkButton(
            self.scrub_buttons_frame,
            text="⏪  Usar como Início",
            width=175,
            height=36,
            corner_radius=10,
            fg_color=COLOR_CARD_2,
            hover_color=COLOR_ACCENT,
            state="disabled",
            command=self.use_scrub_as_start
        )

        self.use_as_start_button.grid(
            row=0,
            column=0,
            padx=8
        )

        self.use_as_end_button = ctk.CTkButton(
            self.scrub_buttons_frame,
            text="Usar como Fim  ⏩",
            width=175,
            height=36,
            corner_radius=10,
            fg_color=COLOR_CARD_2,
            hover_color=COLOR_ACCENT,
            state="disabled",
            command=self.use_scrub_as_end
        )

        self.use_as_end_button.grid(
            row=0,
            column=1,
            padx=8
        )

        # =================================================
        # PRÉVIA DO RESULTADO
        # =================================================

        self.preview_frame = ctk.CTkFrame(
            self.content_frame,
            fg_color=COLOR_CARD,
            corner_radius=16,
            border_width=1,
            border_color=COLOR_BORDER
        )

        self.preview_frame.pack(
            pady=(0, 24),
            padx=30,
            fill="x"
        )

        self.preview_title = ctk.CTkLabel(
            self.preview_frame,
            text="🖼️  Prévia do resultado",
            font=("Segoe UI", 15, "bold"),
            text_color=COLOR_TEXT
        )

        self.preview_title.pack(
            pady=(18, 12)
        )

        self.preview_image_label = ctk.CTkLabel(
            self.preview_frame,
            text="Nenhum corte feito ainda",
            font=("Segoe UI", 12),
            text_color=COLOR_TEXT_MUTED,
            fg_color=COLOR_BG,
            corner_radius=12,
            width=320,
            height=180
        )

        self.preview_image_label.pack(
            pady=(0, 14)
        )

        self.play_button = ctk.CTkButton(
            self.preview_frame,
            text="▶️  Assistir vídeo cortado",
            width=260,
            height=40,
            corner_radius=12,
            font=("Segoe UI", 13, "bold"),
            fg_color=COLOR_ACCENT,
            hover_color=COLOR_ACCENT_HOVER,
            state="disabled",
            command=self.play_video
        )

        self.play_button.pack(
            pady=(0, 20)
        )

        # =================================================
        # REDIMENSIONAR
        # =================================================

        self.bind(
            "<Configure>",
            self.on_window_resize
        )

        self.after(
            50,
            lambda: self.on_window_resize(None)
        )

    # =========================================================
    # REDIMENSIONAR
    # =========================================================

    def on_window_resize(self, event):

        window_width = self.winfo_width()

        if window_width > CONTENT_MAX_WIDTH + 80:

            side_padding = (
                window_width - CONTENT_MAX_WIDTH
            ) // 2

        else:

            side_padding = 20

        self.content_frame.pack_configure(
            padx=side_padding
        )

    # =========================================================
    # DETECTAR GPU + NVENC
    # =========================================================

    def detect_gpu(self):

        threading.Thread(
            target=self._detect_gpu_worker,
            daemon=True
        ).start()

    def _detect_gpu_worker(self):

        try:

            # ---------------------------------------------
            # Procurar nvidia-smi
            # ---------------------------------------------

            nvidia_smi = shutil.which(
                "nvidia-smi"
            )

            if not nvidia_smi:

                self.after(
                    0,
                    lambda: self.gpu_label.configure(
                        text="🖥️ NVIDIA não encontrada",
                        text_color=COLOR_TEXT_MUTED
                    )
                )

                return

            # ---------------------------------------------
            # Listar GPUs
            # ---------------------------------------------

            result = subprocess.run(
                [
                    nvidia_smi,
                    "--query-gpu=index,name",
                    "--format=csv,noheader"
                ],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=5
            )

            if result.returncode != 0:

                raise Exception(
                    result.stderr
                )

            gpus = []

            for line in result.stdout.splitlines():

                line = line.strip()

                if not line:
                    continue

                if "," in line:

                    index, name = line.split(
                        ",",
                        1
                    )

                    gpus.append(
                        {
                            "index": index.strip(),
                            "name": name.strip()
                        }
                    )

            if not gpus:

                self.after(
                    0,
                    lambda: self.gpu_label.configure(
                        text="🖥️ Nenhuma GPU NVIDIA detectada",
                        text_color=COLOR_TEXT_MUTED
                    )
                )

                return

            self.nvidia_gpus = gpus

            # ---------------------------------------------
            # Verificar NVENC
            # ---------------------------------------------

            ffmpeg_path = shutil.which(
                "ffmpeg"
            )

            nvenc_available = False

            if ffmpeg_path:

                encoder_result = subprocess.run(
                    [
                        ffmpeg_path,
                        "-hide_banner",
                        "-encoders"
                    ],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=10
                )

                encoder_text = (
                    encoder_result.stdout
                    + encoder_result.stderr
                )

                nvenc_available = (
                    "h264_nvenc"
                    in encoder_text
                )

            # ---------------------------------------------
            # Atualizar interface
            # ---------------------------------------------

            labels = [
                "⚡ Rápido — Sem renderizar"
            ]

            if nvenc_available:

                for gpu in gpus:

                    labels.append(
                        f"🎮 GPU {gpu['index']} — "
                        f"{gpu['name']} — NVENC"
                    )

            labels.append(
                "🖥️ CPU — libx264"
            )

            def update_gpu_ui():

                self.render_menu.configure(
                    values=labels
                )

                self.render_menu.set(
                    labels[0]
                )

                if nvenc_available:

                    names = " | ".join(
                        gpu["name"]
                        for gpu in gpus
                    )

                    self.gpu_label.configure(
                        text=(
                            f"🎮 GPU detectada: {names}\n"
                            f"✅ NVENC disponível"
                        ),
                        text_color=COLOR_GREEN
                    )

                else:

                    self.gpu_label.configure(
                        text=(
                            "⚠️ GPU NVIDIA encontrada, "
                            "mas o FFmpeg não possui h264_nvenc."
                        ),
                        text_color="#FFB84D"
                    )

            self.after(
                0,
                update_gpu_ui
            )

        except FileNotFoundError:

            self.after(
                0,
                lambda: self.gpu_label.configure(
                    text="❌ FFmpeg/nvidia-smi não encontrado",
                    text_color=COLOR_RED
                )
            )

        except Exception as e:

            error_text = str(e)

            self.after(
                0,
                lambda: self.gpu_label.configure(
                    text=f"⚠️ Erro ao detectar GPU: {error_text}",
                    text_color="#FFB84D"
                )
            )

    # =========================================================
    # MUDAR MODO
    # =========================================================

    def change_render_mode(self, value):

        if "Rápido" in value:

            self.selected_render = "Rápido"

            self.render_description.configure(
                text=(
                    "⚡ Corte extremamente rápido. "
                    "Não reencoda o vídeo."
                )
            )

        elif "NVIDIA" in value:

            self.selected_render = "NVIDIA"

            self.render_description.configure(
                text=(
                    "🎮 Renderização usando "
                    "NVIDIA NVENC."
                )
            )

        elif "CPU" in value:

            self.selected_render = "CPU"

            self.render_description.configure(
                text=(
                    "🖥️ Renderização H.264 usando "
                    "o processador."
                )
            )

    # =========================================================
    # OBTER GPU SELECIONADA
    # =========================================================

    def get_selected_gpu_index(self):

        selected = self.render_menu.get()

        match = re.search(
            r"GPU\s+(\d+)",
            selected
        )

        if match:

            return match.group(1)

        return "0"

    # =========================================================
    # SELECIONAR VÍDEO
    # =========================================================

    def select_video(self):

        if self.is_processing:
            return

        file = filedialog.askopenfilename(
            title="Selecione um vídeo",
            filetypes=[
                (
                    "Vídeos",
                    "*.mp4 *.mkv *.avi *.mov *.webm"
                ),
                (
                    "Todos os arquivos",
                    "*.*"
                )
            ]
        )

        if not file:
            return

        self.video_path = file

        filename = os.path.basename(file)

        self.file_label.configure(
            text=f"🎬 {filename}"
        )

        name = os.path.splitext(filename)[0]

        self.name_entry.delete(
            0,
            "end"
        )

        self.name_entry.insert(
            0,
            f"{name}_cortado.mp4"
        )

        self.video_duration = 0

        self.duration_label.configure(
            text="⏱️ Duração: analisando..."
        )

        self.part_duration_label.configure(
            text="📦 Cada parte: --:--:--"
        )

        self.scrub_slider.configure(
            state="disabled"
        )

        self.scrub_slider.set(0)

        self.scrub_time_label.configure(
            text="00:00:00"
        )

        self.scrub_image_label.configure(
            image=None,
            text="Analisando vídeo..."
        )

        self.use_as_start_button.configure(
            state="disabled"
        )

        self.use_as_end_button.configure(
            state="disabled"
        )

        self.preview_image_label.configure(
            image=None,
            text="Nenhum corte feito ainda"
        )

        self.play_button.configure(
            state="disabled"
        )

        self.last_output_path = None

        self.progress.set(0)

        self.progress_percent_label.configure(
            text="0%"
        )

        self.progress_time_label.configure(
            text="Tempo restante: --"
        )

        threading.Thread(
            target=self.get_video_duration,
            daemon=True
        ).start()

    # =========================================================
    # DURAÇÃO
    # =========================================================

    def get_video_duration(self):

        try:

            ffprobe = shutil.which(
                "ffprobe"
            )

            if not ffprobe:

                raise FileNotFoundError(
                    "ffprobe"
                )

            command = [
                ffprobe,
                "-v",
                "error",
                "-show_entries",
                "format=duration",
                "-of",
                "default=noprint_wrappers=1:nokey=1",
                self.video_path
            ]

            result = subprocess.run(
                command,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
                errors="replace"
            )

            if result.returncode != 0:

                raise Exception(
                    result.stderr
                )

            duration = float(
                result.stdout.strip()
            )

            self.video_duration = duration

            formatted = self.format_time(
                duration
            )

            def update():

                self.duration_label.configure(
                    text=f"⏱️ Duração: {formatted}"
                )

                self.status_label.configure(
                    text="Vídeo analisado. Pronto para cortar."
                )

                self.scrub_slider.configure(
                    from_=0,
                    to=max(duration, 0.1),
                    state="normal"
                )

                self.scrub_slider.set(0)

                self.use_as_start_button.configure(
                    state="normal"
                )

                self.use_as_end_button.configure(
                    state="normal"
                )

            self.after(
                0,
                update
            )

            self.request_scrub_preview(0)

        except FileNotFoundError:

            self.after(
                0,
                lambda: messagebox.showerror(
                    "FFprobe não encontrado",
                    "O FFprobe não foi encontrado.\n\n"
                    "Verifique sua instalação do FFmpeg."
                )
            )

        except Exception as e:

            error_text = str(e)

            self.after(
                0,
                lambda: messagebox.showerror(
                    "Erro",
                    f"Não foi possível identificar "
                    f"a duração.\n\n{error_text}"
                )
            )

    # =========================================================
    # FORMATAR TEMPO
    # =========================================================

    def format_time(self, seconds):

        total_seconds = int(
            round(seconds)
        )

        hours = total_seconds // 3600

        minutes = (
            total_seconds % 3600
        ) // 60

        secs = total_seconds % 60

        return (
            f"{hours:02d}:"
            f"{minutes:02d}:"
            f"{secs:02d}"
        )

    # =========================================================
    # TEMPO → SEGUNDOS
    # =========================================================

    def time_to_seconds(self, time_str):

        time_str = time_str.strip()

        match = re.match(
            r"^(\d{1,2}):(\d{2}):(\d{2}(?:\.\d+)?)$",
            time_str
        )

        if not match:

            raise ValueError(
                f"Formato inválido: '{time_str}'. "
                "Use HH:MM:SS."
            )

        hours = int(
            match.group(1)
        )

        minutes = int(
            match.group(2)
        )

        seconds = float(
            match.group(3)
        )

        if minutes >= 60:

            raise ValueError(
                "Os minutos precisam estar entre 00 e 59."
            )

        if seconds >= 60:

            raise ValueError(
                "Os segundos precisam estar abaixo de 60."
            )

        return (
            hours * 3600
            + minutes * 60
            + seconds
        )

    # =========================================================
    # ATUALIZAR PROGRESSO
    # =========================================================

    def update_progress(
        self,
        fraction,
        status_text=None
    ):

        fraction = max(
            0,
            min(1, fraction)
        )

        def apply():

            self.progress.set(
                fraction
            )

            self.progress_percent_label.configure(
                text=f"{int(fraction * 100)}%"
            )

            if status_text:

                self.status_label.configure(
                    text=status_text
                )

        self.after(
            0,
            apply
        )

    # =========================================================
    # PROGRESSO COM TEMPO
    # =========================================================

    def update_render_progress(
        self,
        fraction,
        start_time,
        status_text
    ):

        fraction = max(
            0,
            min(1, fraction)
        )

        elapsed = (
            time.time()
            - start_time
        )

        if fraction > 0.001:

            total_estimated = (
                elapsed
                / fraction
            )

            remaining = max(
                0,
                total_estimated - elapsed
            )

            remaining_text = self.format_time(
                remaining
            )

        else:

            remaining_text = "--:--:--"

        def apply():

            self.progress.set(
                fraction
            )

            self.progress_percent_label.configure(
                text=f"{int(fraction * 100)}%"
            )

            self.progress_time_label.configure(
                text=f"Tempo restante: {remaining_text}"
            )

            self.status_label.configure(
                text=status_text
            )

        self.after(
            0,
            apply
        )

    # =========================================================
    # EXECUTAR FFMPEG
    # =========================================================

    def run_ffmpeg(
        self,
        command,
        target_duration,
        progress_callback
    ):

        # -----------------------------------------------------
        # IMPORTANTE:
        # O progresso agora é colocado ANTES do arquivo final.
        # -----------------------------------------------------

        output_path = command[-1]

        ffmpeg_command = command[:-1] + [
            "-progress",
            "pipe:1",
            "-stats_period",
            "0.2",
            "-nostats",
            output_path
        ]

        # Mostra no terminal o comando utilizado
        print("\n========================================")
        print("FFMPEG:")
        print(" ".join(
            f'"{x}"' if " " in x else x
            for x in ffmpeg_command
        ))
        print("========================================\n")

        process = subprocess.Popen(
            ffmpeg_command,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1
        )

        self.current_process = process

        last_fraction = 0

        while True:

            line = process.stdout.readline()

            if not line:

                if process.poll() is not None:
                    break

                continue

            line = line.strip()

            # -------------------------------------------------
            # FFmpeg pode retornar out_time_us
            # OU out_time_ms dependendo da versão.
            # -------------------------------------------------

            if line.startswith("out_time_us="):

                try:

                    value = int(
                        line.split(
                            "=",
                            1
                        )[1]
                    )

                    current_seconds = (
                        value / 1_000_000
                    )

                    if target_duration > 0:

                        fraction = (
                            current_seconds
                            / target_duration
                        )

                        fraction = max(
                            last_fraction,
                            min(
                                fraction,
                                1
                            )
                        )

                        last_fraction = fraction

                        progress_callback(
                            fraction
                        )

                except ValueError:
                    pass

            elif line.startswith("out_time_ms="):

                try:

                    value = int(
                        line.split(
                            "=",
                            1
                        )[1]
                    )

                    current_seconds = (
                        value / 1_000_000
                    )

                    if target_duration > 0:

                        fraction = (
                            current_seconds
                            / target_duration
                        )

                        fraction = max(
                            last_fraction,
                            min(
                                fraction,
                                1
                            )
                        )

                        last_fraction = fraction

                        progress_callback(
                            fraction
                        )

                except ValueError:
                    pass

            elif line == "progress=end":

                progress_callback(1)

        stderr_output = process.stderr.read()

        process.wait()

        self.current_process = None

        # -----------------------------------------------------
        # GARANTIR 100% SE DEU CERTO
        # -----------------------------------------------------

        if process.returncode == 0:

            progress_callback(1)

        return (
            process.returncode,
            stderr_output
        )

    # =========================================================
    # EXTRAIR FRAME
    # =========================================================

    def generate_frame_at(
        self,
        video_path,
        timestamp,
        width=320
    ):

        timestamp = max(
            0,
            timestamp
        )

        thumb_path = os.path.join(
            tempfile.gettempdir(),
            f"preview_{uuid.uuid4().hex}.jpg"
        )

        try:

            ffmpeg = shutil.which(
                "ffmpeg"
            )

            if not ffmpeg:
                return None

            command = [
                ffmpeg,
                "-y",
                "-ss",
                str(timestamp),
                "-i",
                video_path,
                "-frames:v",
                "1",
                "-vf",
                f"scale={width}:-1",
                "-q:v",
                "5",
                thumb_path
            ]

            result = subprocess.run(
                command,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE
            )

            if (
                result.returncode == 0
                and os.path.exists(thumb_path)
                and os.path.getsize(thumb_path) > 0
            ):

                return thumb_path

        except Exception:
            pass

        return None

    # =========================================================
    # SLIDER
    # =========================================================

    def on_scrub_slider_change(
        self,
        value
    ):

        self.scrub_time_label.configure(
            text=self.format_time(value)
        )

        if self._preview_after_id:

            try:

                self.after_cancel(
                    self._preview_after_id
                )

            except Exception:
                pass

        self._preview_after_id = self.after(
            350,
            lambda: self.request_scrub_preview(value)
        )

    # =========================================================
    # PRÉVIA
    # =========================================================

    def request_scrub_preview(
        self,
        timestamp
    ):

        if not self.video_path:
            return

        threading.Thread(
            target=self._scrub_preview_worker,
            args=(timestamp,),
            daemon=True
        ).start()

    def _scrub_preview_worker(
        self,
        timestamp
    ):

        thumb_path = self.generate_frame_at(
            self.video_path,
            timestamp,
            width=400
        )

        def apply():

            if thumb_path:

                try:

                    pil_image = Image.open(
                        thumb_path
                    )

                    width, height = (
                        pil_image.size
                    )

                    display_width = 400

                    display_height = (
                        int(
                            height
                            * display_width
                            / width
                        )
                        if width
                        else 225
                    )

                    self.scrub_ctk_image = ctk.CTkImage(
                        light_image=pil_image,
                        dark_image=pil_image,
                        size=(
                            display_width,
                            display_height
                        )
                    )

                    self.scrub_image_label.configure(
                        image=self.scrub_ctk_image,
                        text=""
                    )

                except Exception:
                    pass

            else:

                self.scrub_image_label.configure(
                    text="Não foi possível gerar a prévia.",
                    image=None
                )

        self.after(
            0,
            apply
        )

    # =========================================================
    # USAR SLIDER
    # =========================================================

    def use_scrub_as_start(self):

        value = self.scrub_slider.get()

        formatted = self.format_time(
            value
        )

        self.start_entry.delete(
            0,
            "end"
        )

        self.start_entry.insert(
            0,
            formatted
        )

    def use_scrub_as_end(self):

        value = self.scrub_slider.get()

        formatted = self.format_time(
            value
        )

        self.end_entry.delete(
            0,
            "end"
        )

        self.end_entry.insert(
            0,
            formatted
        )

    # =========================================================
    # MOSTRAR PRÉVIA DO RESULTADO
    # =========================================================

    def show_preview(
        self,
        video_path,
        timestamp=0.5
    ):

        thumb_path = self.generate_frame_at(
            video_path,
            timestamp,
            width=320
        )

        def apply():

            self.last_output_path = video_path

            if thumb_path:

                try:

                    pil_image = Image.open(
                        thumb_path
                    )

                    width, height = (
                        pil_image.size
                    )

                    display_height = (
                        int(
                            height
                            * 320
                            / width
                        )
                        if width
                        else 180
                    )

                    self.preview_ctk_image = ctk.CTkImage(
                        light_image=pil_image,
                        dark_image=pil_image,
                        size=(
                            320,
                            display_height
                        )
                    )

                    self.preview_image_label.configure(
                        image=self.preview_ctk_image,
                        text=""
                    )

                except Exception:
                    pass

            else:

                self.preview_image_label.configure(
                    text="Não foi possível gerar a prévia.",
                    image=None
                )

            self.play_button.configure(
                state="normal"
            )

        self.after(
            0,
            apply
        )

    # =========================================================
    # REPRODUZIR
    # =========================================================

    def play_video(self):

        if (
            not self.last_output_path
            or not os.path.exists(
                self.last_output_path
            )
        ):

            messagebox.showwarning(
                "Aviso",
                "Nenhum vídeo cortado disponível."
            )

            return

        try:

            if sys.platform.startswith("win"):

                os.startfile(
                    self.last_output_path
                )

            elif sys.platform == "darwin":

                subprocess.run(
                    [
                        "open",
                        self.last_output_path
                    ]
                )

            else:

                subprocess.run(
                    [
                        "xdg-open",
                        self.last_output_path
                    ]
                )

        except Exception as e:

            messagebox.showerror(
                "Erro",
                f"Não foi possível abrir o vídeo.\n\n{e}"
            )

    # =========================================================
    # CALCULAR PARTES
    # =========================================================

    def calculate_parts(self):

        if not self.video_path:

            messagebox.showwarning(
                "Aviso",
                "Selecione um vídeo primeiro."
            )

            return

        try:

            parts = int(
                self.parts_entry.get().strip()
            )

            if parts <= 0:
                raise ValueError

        except ValueError:

            messagebox.showwarning(
                "Aviso",
                "Digite um número válido de partes."
            )

            return

        if self.video_duration <= 0:

            messagebox.showwarning(
                "Aviso",
                "Aguarde o programa identificar "
                "a duração do vídeo."
            )

            return

        part_duration = (
            self.video_duration
            / parts
        )

        formatted = self.format_time(
            part_duration
        )

        self.part_duration_label.configure(
            text=(
                f"📦 {parts} partes → "
                f"{formatted} cada"
            )
        )

    # =========================================================
    # INICIAR AUTOMÁTICO
    # =========================================================

    def start_auto_cut(self):

        if self.is_processing:
            return

        if not self.video_path:

            messagebox.showwarning(
                "Aviso",
                "Selecione um vídeo primeiro."
            )

            return

        try:

            parts = int(
                self.parts_entry.get().strip()
            )

            if parts <= 0:
                raise ValueError

        except ValueError:

            messagebox.showwarning(
                "Aviso",
                "Digite um número válido de partes."
            )

            return

        if self.video_duration <= 0:

            messagebox.showwarning(
                "Aviso",
                "Aguarde o programa identificar "
                "a duração do vídeo."
            )

            return

        output_folder = os.path.join(
            os.path.dirname(
                self.video_path
            ),
            "Videos_Cortados"
        )

        os.makedirs(
            output_folder,
            exist_ok=True
        )

        threading.Thread(
            target=self.auto_cut,
            args=(
                parts,
                output_folder
            ),
            daemon=True
        ).start()

    # =========================================================
    # AUTOMÁTICO
    # =========================================================

    def auto_cut(
        self,
        parts,
        output_folder
    ):

        self.set_processing_state(True)

        render_start_time = time.time()

        self.update_progress(
            0,
            "Preparando cortes..."
        )

        try:

            part_duration = (
                self.video_duration
                / parts
            )

            base_name = os.path.splitext(
                os.path.basename(
                    self.video_path
                )
            )[0]

            last_output_path = None

            for i in range(parts):

                if not self.is_processing:

                    raise InterruptedError

                start = (
                    i
                    * part_duration
                )

                if i == parts - 1:

                    duration = (
                        self.video_duration
                        - start
                    )

                else:

                    duration = part_duration

                output_name = (
                    f"{base_name}_parte_"
                    f"{i + 1:02d}.mp4"
                )

                output_path = os.path.join(
                    output_folder,
                    output_name
                )

                command = self.build_ffmpeg_command(
                    start,
                    duration,
                    output_path
                )

                def make_callback(
                    part_index
                ):

                    def callback(
                        part_fraction
                    ):

                        overall = (
                            part_index
                            + part_fraction
                        ) / parts

                        self.update_render_progress(
                            overall,
                            render_start_time,
                            (
                                f"✂️ Parte "
                                f"{part_index + 1}/{parts} "
                                f"— "
                                f"{int(overall * 100)}%"
                            )
                        )

                    return callback

                returncode, stderr_output = (
                    self.run_ffmpeg(
                        command,
                        duration,
                        make_callback(i)
                    )
                )

                if not self.is_processing:

                    raise InterruptedError

                if returncode != 0:

                    error_message = (
                        stderr_output.strip()
                    )

                    if not error_message:

                        error_message = (
                            "O FFmpeg encerrou sem "
                            "informar o motivo."
                        )

                    raise Exception(
                        error_message[-4000:]
                    )

                last_output_path = output_path

                self.update_render_progress(
                    (i + 1) / parts,
                    render_start_time,
                    f"✅ Parte {i + 1}/{parts} concluída"
                )

            self.update_progress(
                1,
                "✅ Todos os vídeos foram cortados!"
            )

            self.after(
                0,
                lambda: self.progress_time_label.configure(
                    text="Tempo restante: concluído"
                )
            )

            if last_output_path:

                threading.Thread(
                    target=self.show_preview,
                    args=(
                        last_output_path,
                        min(
                            1.0,
                            part_duration / 2
                        )
                    ),
                    daemon=True
                ).start()

            self.after(
                0,
                lambda: messagebox.showinfo(
                    "Concluído",
                    f"O vídeo foi dividido em "
                    f"{parts} partes.\n\n"
                    f"Arquivos salvos em:\n\n"
                    f"{output_folder}"
                )
            )

        except InterruptedError:

            self.update_progress(
                0,
                "⛔ Processamento cancelado."
            )

            self.after(
                0,
                lambda: self.progress_time_label.configure(
                    text="Processamento cancelado"
                )
            )

        except FileNotFoundError:

            self.after(
                0,
                lambda: messagebox.showerror(
                    "FFmpeg não encontrado",
                    "O FFmpeg não foi encontrado no PATH."
                )
            )

        except Exception as e:

            error_text = str(e)

            self.update_progress(
                0,
                "❌ Erro ao cortar."
            )

            self.after(
                0,
                lambda: messagebox.showerror(
                    "Erro do FFmpeg",
                    error_text
                )
            )

        finally:

            self.set_processing_state(False)

    # =========================================================
    # INICIAR MANUAL
    # =========================================================

    def start_cut(self):

        if self.is_processing:
            return

        if not self.video_path:

            messagebox.showwarning(
                "Aviso",
                "Selecione um vídeo primeiro."
            )

            return

        start = self.start_entry.get().strip()
        end = self.end_entry.get().strip()
        output_name = self.name_entry.get().strip()

        if not start or not end:

            messagebox.showwarning(
                "Aviso",
                "Informe o tempo inicial e final."
            )

            return

        if not output_name:

            output_name = "video_cortado.mp4"

        if not output_name.lower().endswith(".mp4"):

            output_name += ".mp4"

        output_folder = os.path.join(
            os.path.dirname(
                self.video_path
            ),
            "Videos_Cortados"
        )

        os.makedirs(
            output_folder,
            exist_ok=True
        )

        output_path = os.path.join(
            output_folder,
            output_name
        )

        threading.Thread(
            target=self.cut_video,
            args=(
                start,
                end,
                output_path
            ),
            daemon=True
        ).start()

    # =========================================================
    # MANUAL
    # =========================================================

    def cut_video(
        self,
        start,
        end,
        output_path
    ):

        self.set_processing_state(True)

        render_start_time = time.time()

        self.update_progress(
            0,
            "Preparando corte..."
        )

        try:

            start_seconds = (
                self.time_to_seconds(
                    start
                )
            )

            end_seconds = (
                self.time_to_seconds(
                    end
                )
            )

            if (
                self.video_duration > 0
                and end_seconds > self.video_duration
            ):

                raise ValueError(
                    "O tempo final ultrapassa "
                    "a duração do vídeo."
                )

            target_duration = (
                end_seconds
                - start_seconds
            )

            if target_duration <= 0:

                raise ValueError(
                    "O tempo final precisa ser "
                    "maior que o inicial."
                )

            command = self.build_ffmpeg_command(
                start_seconds,
                target_duration,
                output_path
            )

            returncode, stderr_output = (
                self.run_ffmpeg(
                    command,
                    target_duration,
                    lambda fraction:
                    self.update_render_progress(
                        fraction,
                        render_start_time,
                        (
                            f"✂️ Processando... "
                            f"{int(fraction * 100)}%"
                        )
                    )
                )
            )

            if not self.is_processing:

                raise InterruptedError

            if returncode == 0:

                self.update_progress(
                    1,
                    "✅ Vídeo cortado com sucesso!"
                )

                self.after(
                    0,
                    lambda: self.progress_time_label.configure(
                        text="Tempo restante: concluído"
                    )
                )

                threading.Thread(
                    target=self.show_preview,
                    args=(
                        output_path,
                        min(
                            1.0,
                            target_duration / 2
                        )
                    ),
                    daemon=True
                ).start()

                self.after(
                    0,
                    lambda: messagebox.showinfo(
                        "Concluído",
                        f"Vídeo salvo em:\n\n"
                        f"{output_path}"
                    )
                )

            else:

                error_text = (
                    stderr_output.strip()
                )

                if not error_text:

                    error_text = (
                        "O FFmpeg encontrou um erro "
                        "sem informar detalhes."
                    )

                self.update_progress(
                    0,
                    "❌ Erro ao processar vídeo."
                )

                self.after(
                    0,
                    lambda: messagebox.showerror(
                        "Erro do FFmpeg",
                        error_text[-4000:]
                    )
                )

        except InterruptedError:

            self.update_progress(
                0,
                "⛔ Processamento cancelado."
            )

        except FileNotFoundError:

            self.after(
                0,
                lambda: messagebox.showerror(
                    "FFmpeg não encontrado",
                    "O FFmpeg não está instalado "
                    "ou não está no PATH."
                )
            )

        except Exception as e:

            error_text = str(e)

            self.update_progress(
                0,
                "❌ Erro."
            )

            self.after(
                0,
                lambda: messagebox.showerror(
                    "Erro",
                    error_text
                )
            )

        finally:

            self.set_processing_state(False)

    # =========================================================
    # MONTAR COMANDO FFMPEG
    # =========================================================

    def build_ffmpeg_command(
        self,
        start,
        duration,
        output_path
    ):

        ffmpeg = shutil.which(
            "ffmpeg"
        )

        if not ffmpeg:

            raise FileNotFoundError(
                "ffmpeg"
            )

        # =====================================================
        # ⚡ RÁPIDO
        # =====================================================

        if self.selected_render == "Rápido":

            return [
                ffmpeg,
                "-y",
                "-hide_banner",
                "-loglevel",
                "error",

                # Busca rápida
                "-ss",
                str(start),

                "-i",
                self.video_path,

                "-t",
                str(duration),

                "-map",
                "0:v:0",

                "-map",
                "0:a?",

                # Não reencoda
                "-c",
                "copy",

                "-avoid_negative_ts",
                "make_zero",

                output_path
            ]

        # =====================================================
        # 🎮 NVIDIA
        # =====================================================

        if self.selected_render == "NVIDIA":

            gpu_index = (
                self.get_selected_gpu_index()
            )

            return [
                ffmpeg,
                "-y",
                "-hide_banner",
                "-loglevel",
                "error",

                # Entrada
                "-i",
                self.video_path,

                # Corte preciso
                "-ss",
                str(start),

                "-t",
                str(duration),

                "-map",
                "0:v:0",

                "-map",
                "0:a?",

                # NVIDIA
                "-c:v",
                "h264_nvenc",

                # GPU selecionada
                "-gpu",
                gpu_index,

                # Preset NVENC
                "-preset",
                "p4",

                # Qualidade
                "-cq",
                "20",

                # Áudio
                "-c:a",
                "aac",

                "-b:a",
                "192k",

                "-pix_fmt",
                "yuv420p",

                "-movflags",
                "+faststart",

                output_path
            ]

        # =====================================================
        # 🖥️ CPU
        # =====================================================

        return [
            ffmpeg,
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",

            "-i",
            self.video_path,

            "-ss",
            str(start),

            "-t",
            str(duration),

            "-map",
            "0:v:0",

            "-map",
            "0:a?",

            "-c:v",
            "libx264",

            "-preset",
            "veryfast",

            "-crf",
            "20",

            "-c:a",
            "aac",

            "-b:a",
            "192k",

            "-pix_fmt",
            "yuv420p",

            "-movflags",
            "+faststart",

            output_path
        ]

    # =========================================================
    # CANCELAR
    # =========================================================

    def cancel_processing(self):

        if not self.is_processing:
            return

        self.is_processing = False

        process = self.current_process

        if process:

            try:

                process.terminate()

                time.sleep(0.2)

                if process.poll() is None:

                    process.kill()

            except Exception:
                pass

        self.after(
            0,
            lambda: self.status_label.configure(
                text="⛔ Cancelando..."
            )
        )

    # =========================================================
    # ESTADO
    # =========================================================

    def set_processing_state(
        self,
        processing
    ):

        self.is_processing = processing

        def update():

            if processing:

                self.cut_button.configure(
                    state="disabled"
                )

                self.cut_parts_button.configure(
                    state="disabled"
                )

                self.select_button.configure(
                    state="disabled"
                )

                self.calculate_button.configure(
                    state="disabled"
                )

                self.render_menu.configure(
                    state="disabled"
                )

                self.cancel_button.configure(
                    state="normal"
                )

                self.scrub_slider.configure(
                    state="disabled"
                )

                self.play_button.configure(
                    state="disabled"
                )

            else:

                self.cut_button.configure(
                    state="normal"
                )

                self.cut_parts_button.configure(
                    state="normal"
                )

                self.select_button.configure(
                    state="normal"
                )

                self.calculate_button.configure(
                    state="normal"
                )

                self.render_menu.configure(
                    state="normal"
                )

                self.cancel_button.configure(
                    state="disabled"
                )

                if self.video_duration > 0:

                    self.scrub_slider.configure(
                        state="normal"
                    )

        self.after(
            0,
            update
        )


# =========================================================
# INICIAR
# =========================================================

if __name__ == "__main__":

    app = VideoCutter()

    app.mainloop()