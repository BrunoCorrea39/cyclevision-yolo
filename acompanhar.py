"""Lê o vídeo com OpenCV, reconhece as posturas com YOLO e exibe a contagem de ciclos."""

import argparse
import csv
import os
from contextlib import ExitStack
from math import isfinite
from pathlib import Path
from time import perf_counter, sleep

import cv2
import numpy as np

from ciclos import AnalisadorDeCiclos
from processar import ler_configuracao, limites_roi, observar_postura


RAIZ = Path(__file__).resolve().parent
JANELA = "PDI | Contagem de ciclos com YOLO"
POSTURAS = {"origem": "Recolhido", "extremo": "Estendido", "transito": "Em movimento"}
COLUNAS = ("quadro", "tempo_s", "postura", "confianca", "zona", "conclusoes_sequencial")


def carregar_modelo(pesos):
    if not pesos.is_file():
        raise FileNotFoundError(f"Pesos de classificação ausentes: {pesos}")
    os.environ.setdefault("YOLO_OFFLINE", "true")
    os.environ.setdefault("YOLO_AUTOINSTALL", "false")
    from ultralytics import YOLO

    modelo = YOLO(str(pesos))
    if modelo.task != "classify" or set(modelo.names.values()) != set(POSTURAS):
        raise ValueError("O modelo deve classificar as posturas origem, extremo e transito.")
    return modelo


def desenhar(imagem, roi, obs, total, tempo, quadro, ultimo_ciclo):
    altura = imagem.shape[0]
    x1, y1, x2, y2 = limites_roi(imagem, roi)
    cor = (110, 235, 129) if tempo - ultimo_ciclo < 0.65 else (208, 211, 105)
    tela = cv2.copyMakeBorder(imagem, 0, 85, 0, 0, cv2.BORDER_CONSTANT, value=(42, 39, 27))
    cv2.rectangle(tela, (x1, y1), (x2 - 1, y2 - 1), cor, 2)
    postura = POSTURAS[obs["postura"]] if obs["valida"] else "Sem leitura"
    cv2.putText(tela, f"Ciclos: {total}", (16, altura + 54),
                cv2.FONT_HERSHEY_SIMPLEX, 1.4, cor, 3, cv2.LINE_AA)
    cv2.putText(tela, f"Postura: {postura}   |   Confianca: {obs['confianca']:.2f}",
                (246, altura + 31), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (240, 245, 246), 2, cv2.LINE_AA)
    cv2.putText(tela, f"{tempo:.1f} s   |   Quadro {quadro}   |   Esc/Q para sair",
                (246, altura + 61), cv2.FONT_HERSHEY_SIMPLEX, 0.58, (229, 228, 215), 1, cv2.LINE_AA)
    return tela


def pediu_saida():
    if cv2.waitKey(1) & 0xFF in (27, ord("q"), ord("Q")):
        return True
    try:
        return cv2.getWindowProperty(JANELA, cv2.WND_PROP_VISIBLE) < 1
    except cv2.error:
        return True


def acompanhar(sem_janela=False, caminho_csv=None):
    cfg = ler_configuracao(RAIZ / "dados/config_fanuc.json")
    analise = AnalisadorDeCiclos(cfg["ordem"], persistencia=cfg["persistencia"],
                                rearme=cfg["rearme"], timeout_s=cfg["timeout_s"])
    entrada = RAIZ / "videos/fanuc.mp4"
    if not entrada.is_file():
        raise FileNotFoundError(f"Vídeo ausente: {entrada}")
    modelo = carregar_modelo(RAIZ / "modelos/postura_fanuc.pt")
    with ExitStack() as recursos:
        cap = cv2.VideoCapture(str(entrada))
        recursos.callback(cap.release)
        fps = cap.get(cv2.CAP_PROP_FPS)
        quadros_previstos = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        if not cap.isOpened() or not isfinite(fps) or fps <= 0 or quadros_previstos < 1:
            raise OSError("O OpenCV não conseguiu ler o vídeo e sua taxa de quadros.")
        gravador = None
        if caminho_csv is not None:
            arquivo = recursos.enter_context(caminho_csv.open("x", newline="", encoding="utf-8"))
            gravador = csv.DictWriter(arquivo, fieldnames=COLUNAS)
            gravador.writeheader()
        if not sem_janela:
            preparo = np.zeros((cfg["imagem"], cfg["imagem"], 3), dtype=np.uint8)
            modelo.predict(preparo, imgsz=cfg["imagem"], device="cpu", verbose=False)
            cv2.namedWindow(JANELA, cv2.WINDOW_AUTOSIZE)
            recursos.callback(cv2.destroyAllWindows)

        print(f"FANUC | {quadros_previstos} quadros | {fps:g} quadros/s | YOLO em CPU", flush=True)
        inicio = perf_counter()
        total_anterior = 0
        ultimo_ciclo = float("-inf")
        for quadro in range(quadros_previstos):
            tempo = quadro / fps
            ok, imagem = cap.read()
            if not ok:
                raise OSError(f"Leitura interrompida no quadro {quadro} do vídeo.")
            obs = observar_postura(imagem, modelo, cfg)
            estado = analise.observar(quadro, tempo, obs["zona"])
            total = estado["conclusoes_sequencial"]
            if gravador is not None:
                gravador.writerow({**estado, "postura": obs["postura"],
                                   "confianca": obs["confianca"], "zona": obs["zona"]})
            if total != total_anterior:
                ultimo_ciclo = tempo
                print(f"Ciclo {total:02d} confirmado | Q{quadro} | vídeo {tempo:.1f} s", flush=True)
                total_anterior = total
            if not sem_janela:
                tela = desenhar(imagem, cfg["roi"], obs, total, tempo, quadro, ultimo_ciclo)
                sleep(max(0, inicio + tempo - perf_counter()))
                cv2.imshow(JANELA, tela)
                if pediu_saida():
                    print(f"Reprodução interrompida | {quadro + 1} quadros | {total} ciclos.")
                    return
        if not sem_janela:
            cv2.waitKey(max(1, round(1000 / fps)))
        print(f"Fim | {quadros_previstos} quadros | {total} ciclos | vídeo {quadros_previstos / fps:.1f} s.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--sem-janela", action="store_true",
                     help="Processa o vídeo integralmente, sem janela ou esperas de reprodução.")
    cli.add_argument("--csv", metavar="ARQUIVO", type=Path,
                     help="Cria um novo CSV com as previsões e o total acumulado por quadro.")
    argumentos = cli.parse_args()
    acompanhar(argumentos.sem_janela, argumentos.csv)
