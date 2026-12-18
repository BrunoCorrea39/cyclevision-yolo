"""Recorta a região de interesse e classifica a postura do braço com YOLO."""

import json

import numpy as np


def ler_configuracao(caminho):
    with caminho.open(encoding="utf-8-sig") as arquivo:
        cfg = json.load(arquivo)
    x1, y1, x2, y2 = cfg["roi"]
    if not (0 <= x1 < x2 <= 1 and 0 <= y1 < y2 <= 1):
        raise ValueError("Os limites normalizados da região de interesse devem estar entre 0 e 1.")
    if not 0 < cfg["confianca"] <= 1 or type(cfg["imagem"]) is not int or cfg["imagem"] < 32:
        raise ValueError("Confira a confiança mínima e o tamanho da imagem do classificador.")
    return cfg


def limites_roi(imagem, roi):
    altura, largura = imagem.shape[:2]
    return tuple(round(valor * lado) for valor, lado in zip(roi, (largura, altura, largura, altura)))


def recortar_roi(imagem, roi):
    x1, y1, x2, y2 = limites_roi(imagem, roi)
    if x1 >= x2 or y1 >= y2:
        raise ValueError("A região de interesse está vazia para as dimensões deste quadro.")
    return np.ascontiguousarray(imagem[y1:y2, x1:x2])


def observar_postura(imagem, modelo, cfg):
    recorte = recortar_roi(imagem, cfg["roi"])
    resultado = modelo.predict(recorte, imgsz=cfg["imagem"], device="cpu", verbose=False)[0]
    indice = resultado.probs.top1
    confianca = float(resultado.probs.top1conf.item())
    postura = modelo.names[indice]
    valida = confianca >= cfg["confianca"]
    zona = postura if valida and postura in cfg["ordem"] else None
    return {"postura": postura, "confianca": confianca, "valida": valida, "zona": zona}
