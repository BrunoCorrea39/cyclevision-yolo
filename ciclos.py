"""Conta as sequências de origem, extensão e retorno confirmadas em quadros consecutivos."""

from dataclasses import dataclass
from math import isfinite


@dataclass
class FiltroDePosicao:
    dentro: int = 0
    fora: int = 0
    ativa: bool = False

    def confirmar_entrada(self, presente, persistencia, rearme):
        if not presente:
            self.dentro = 0
            self.fora += 1
            if self.fora >= rearme:
                self.ativa = False
            return False

        self.fora = 0
        self.dentro += 1
        if self.ativa or self.dentro < persistencia:
            return False

        self.ativa = True
        return True


class AnalisadorDeCiclos:
    def __init__(self, ordem, *, persistencia, rearme, timeout_s):
        self.ordem = tuple(ordem)
        if self.ordem != ("origem", "extremo", "origem"):
            raise ValueError("O ciclo do braço deve seguir origem, extremo e origem.")
        if any(type(n) is not int or n < 1 for n in (persistencia, rearme)):
            raise ValueError("Persistência e rearme devem ser números inteiros positivos.")
        if not isfinite(timeout_s) or timeout_s <= 0:
            raise ValueError("O tempo máximo sem leitura deve ser positivo e finito.")
        self.persistencia = persistencia
        self.rearme = rearme
        self.timeout_s = timeout_s
        self.filtros = {nome: FiltroDePosicao() for nome in self.ordem}
        self.proxima = 0
        self.ultima_evidencia = None
        self.total = 0

    def observar(self, quadro, tempo, zona):
        if self.ultima_evidencia is not None and tempo - self.ultima_evidencia > self.timeout_s:
            self.proxima = 0
            self.ultima_evidencia = None
        if zona is not None:
            self.ultima_evidencia = tempo

        for nome, filtro in self.filtros.items():
            entrada = filtro.confirmar_entrada(zona == nome, self.persistencia, self.rearme)
            if entrada and nome == self.ordem[self.proxima]:
                self.proxima += 1
                if self.proxima == len(self.ordem):
                    self.total += 1
                    self.proxima = 1

        return {"quadro": quadro, "tempo_s": tempo, "conclusoes_sequencial": self.total}
