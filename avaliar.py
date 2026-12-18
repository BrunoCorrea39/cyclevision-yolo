"""Compara os retornos registrados pelo contador às marcações visuais do vídeo FANUC."""
import argparse
import csv
from pathlib import Path
from statistics import median

RAIZ = Path(__file__).resolve().parent


def ler_retornos(caminho):
    eventos = []
    primeiro_recolhido = None
    with caminho.open(encoding="utf-8-sig", newline="") as arquivo:
        for i, linha in enumerate(csv.DictReader(arquivo)):
            quadro = int(linha["quadro"])
            if quadro != i:
                raise ValueError("O CSV precisa conter quadros consecutivos a partir do zero.")
            tempo = float(linha["tempo_s"])
            if linha["zona"] != "origem":
                primeiro_recolhido = None
            elif primeiro_recolhido is None:
                primeiro_recolhido = tempo
            total = int(linha["conclusoes_sequencial"])
            if total == len(eventos):
                continue
            if primeiro_recolhido is None or total != len(eventos) + 1:
                raise ValueError(f"Incremento incompatível com a leitura no quadro {quadro}.")
            eventos.append((primeiro_recolhido, quadro, tempo))
    return eventos


def comparar(eventos, marcas):
    pares = []
    i = j = 0
    while i < len(eventos) and j < len(marcas):
        inicio, quadro, confirmacao = eventos[i]
        retorno_visual, tolerancia = marcas[j]
        erro = inicio - retorno_visual
        if erro < -tolerancia:
            i += 1
        elif erro > tolerancia:
            j += 1
        else:
            pares.append((i + 1, quadro, round(inicio, 3), round(confirmacao, 3),
                          j + 1, retorno_visual, round(erro, 3)))
            i += 1
            j += 1
    return pares


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--observacoes", type=Path, default=RAIZ / "resultados/observacoes.csv")
    cli.add_argument("--referencia", type=Path, default=RAIZ / "dados/referencia_visual_fanuc.csv")
    cli.add_argument("--exportar", type=Path, help="Grava os pares em um novo arquivo CSV.")
    args = cli.parse_args()
    eventos = ler_retornos(args.observacoes)
    with args.referencia.open(encoding="utf-8-sig", newline="") as arquivo:
        marcas = [(float(r["retorno_primeira_postura_recolhida_s"]), float(r["incerteza_visual_s"]))
                  for r in csv.DictReader(arquivo)]
    pares = comparar(eventos, marcas)
    print(f"{len(eventos)} ciclos registrados. {len(marcas)} marcas de referência. {len(pares)} pares.")
    print(f"{len(eventos) - len(pares)} registros sem marca. {len(marcas) - len(pares)} marcas sem registro.")
    if eventos:
        print(f"Primeira confirmação: {eventos[0][2]:.1f} s. Última: {eventos[-1][2]:.1f} s.")
    if len(eventos) >= 2:
        intervalos = [b[2] - a[2] for a, b in zip(eventos, eventos[1:])]
        print(f"Mediana do intervalo entre confirmações: {median(intervalos):.2f} s.")
    if args.exportar:
        with args.exportar.open("x", encoding="utf-8", newline="") as arquivo:
            saida = csv.writer(arquivo)
            saida.writerow(("ciclo", "quadro_confirmacao", "inicio_retorno_s", "confirmacao_s",
                            "marca", "referencia_s", "erro_inicio_s"))
            saida.writerows(pares)


if __name__ == "__main__":
    main()
