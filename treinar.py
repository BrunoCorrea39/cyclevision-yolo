"""Prepara recortes rotulados do vídeo e ajusta o classificador de posturas YOLOv8n-cls."""

import argparse
import csv
import json
import shutil
from pathlib import Path
from tempfile import mkdtemp

import cv2


RAIZ = Path(__file__).resolve().parent


def preparar_imagens(video, anotacoes, roi, destino):
    captura = cv2.VideoCapture(str(video))
    if not captura.isOpened():
        raise OSError(f"Não foi possível abrir o vídeo {video}.")
    conjuntos = {"treino": "train", "ajuste": "val"}
    contagem = {"treino": 0, "ajuste": 0}
    try:
        largura = int(captura.get(cv2.CAP_PROP_FRAME_WIDTH))
        altura = int(captura.get(cv2.CAP_PROP_FRAME_HEIGHT))
        x1, y1, x2, y2 = (round(v * dim) for v, dim in zip(roi, (largura, altura, largura, altura)))
        with anotacoes.open(encoding="utf-8-sig", newline="") as arquivo:
            for linha in csv.DictReader(arquivo):
                uso = linha["uso"]
                categoria = linha["postura"]
                pasta = destino / conjuntos[uso] / categoria
                pasta.mkdir(parents=True, exist_ok=True)
                deslocamentos = ((0, 0), (-14, 3), (14, -3)) if uso == "treino" else ((0, 0),)
                inicio, fim, passo = (int(linha[k]) for k in ("inicio_quadro", "fim_quadro", "passo"))
                for numero in range(inicio, fim + 1, passo):
                    captura.set(cv2.CAP_PROP_POS_FRAMES, numero)
                    ok, imagem = captura.read()
                    if not ok:
                        raise OSError(f"Quadro {numero} indisponível no vídeo.")
                    for i, (dx, dy) in enumerate(deslocamentos):
                        recorte = imagem[y1 + dy:y2 + dy, x1 + dx:x2 + dx]
                        ok, jpg = cv2.imencode(".jpg", recorte)
                        if not ok:
                            raise OSError(f"Não foi possível codificar o recorte do quadro {numero}.")
                        (pasta / f"q{numero:04d}_{i}.jpg").write_bytes(jpg.tobytes())
                        contagem[uso] += 1
    finally:
        captura.release()
    return contagem


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--saida", type=Path, help="Nova pasta para as imagens, o histórico e os pesos.")
    cli.add_argument("--epocas", type=int, default=24, help="Número de épocas. Padrão de 24.")
    args = cli.parse_args()
    if args.epocas < 1:
        cli.error("--epocas deve ser positivo.")
    pesos_base = RAIZ / "modelos/yolov8n-cls.pt"
    if not pesos_base.is_file():
        raise FileNotFoundError(pesos_base)
    cfg = json.loads((RAIZ / "dados/config_fanuc.json").read_text(encoding="utf-8"))
    if args.saida is None:
        treinos = RAIZ / "treinamentos"
        treinos.mkdir(exist_ok=True)
        pasta = Path(mkdtemp(prefix="ensaio-", dir=treinos))
    else:
        pasta = args.saida.resolve()
        pasta.mkdir(parents=True, exist_ok=False)
    imagens = pasta / "imagens"
    totais = preparar_imagens(RAIZ / "videos/fanuc.mp4", RAIZ / "dados/posturas_fanuc.csv", cfg["roi"], imagens)
    print(f"Recortes de treino: {totais['treino']}. Recortes de ajuste: {totais['ajuste']}.")
    from ultralytics import YOLO

    modelo = YOLO(str(pesos_base))
    modelo.train(
        data=str(imagens), epochs=args.epocas, imgsz=cfg["imagem"], batch=16,
        device="cpu", workers=0, optimizer="AdamW", lr0=0.0015, warmup_epochs=2,
        freeze=3, patience=0, scale=0.07, fliplr=0, auto_augment=None, erasing=0,
        seed=21, deterministic=True, amp=False, plots=False,
        project=str(pasta), name="treino", verbose=False,
    )
    peso_final = pasta / "postura_fanuc.pt"
    shutil.copyfile(modelo.trainer.best, peso_final)
    print(f"Classificador treinado salvo em {peso_final}")


if __name__ == "__main__":
    main()
