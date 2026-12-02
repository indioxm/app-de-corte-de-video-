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