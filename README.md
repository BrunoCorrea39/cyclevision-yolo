# CycleVision — contagem de ciclos de robôs industriais com visão computacional

> 🇬🇧 [English summary below](#english-summary)

Conta automaticamente quantos ciclos um braço robótico fez usando só uma câmera fixa e um classificador **YOLOv8** leve, rodando em CPU. Não precisa mexer no robô, no CLP nem instalar sensores. Na gravação de teste, de 65,6 s, de um braço FANUC em um centro de distribuição, o CycleVision contou **21 de 21 ciclos**, sem erro de contagem.

![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)
![OpenCV](https://img.shields.io/badge/OpenCV-5C3EE8?logo=opencv&logoColor=white)
![YOLOv8](https://img.shields.io/badge/YOLOv8n--cls-Ultralytics-blue)
![PyTorch](https://img.shields.io/badge/PyTorch-CPU-EE4C2C?logo=pytorch&logoColor=white)

![CycleVision](docs/img/capa.jpg)

🎤 **[Pitch completo (PDF)](docs/CycleVision-Pitch.pdf)**

---

## O problema

"Quantos ciclos o seu robô fez hoje?" Em muitas fábricas essa pergunta não tem resposta rápida. Robôs antigos não exportam dados de produção, a contagem manual é cansativa e sujeita a erro, e sensores extras exigem instalação e manutenção dentro da célula. Sem esse número, é difícil medir produtividade, achar gargalos e planejar manutenção por uso.

## Como funciona

![Três posturas](docs/img/posturas.jpg)

1. **Leitura do vídeo:** o OpenCV lê os quadros (854 × 480, 10 quadros/s).
2. **Recorte:** como a câmera é fixa, só a região onde o braço se move (291 × 290 px) vai para o modelo.
3. **Classificação:** um YOLOv8n-cls ajustado classifica cada recorte em **recolhido**, **em transição** ou **estendido**.
4. **Contagem robusta:** uma postura só é aceita depois de duas leituras seguidas com confiança ≥ 0,62. Um ciclo só é somado quando o braço sai do recolhido, chega ao estendido e volta. Ficar parado recolhido não soma nada, o que evita contagem dupla.

## Resultados

![Resultados](docs/img/resultados.jpg)

- **21/21 ciclos** batem com as marcações visuais (tolerância de ±0,25 s).
- Erro médio de cerca de **0,1 s** no início de cada retorno, aproximadamente um quadro.
- Tempo de ciclo mediano de **2,85 s**, um dado de produção que sai de graça.
- Modelo de **3 MB**, rodando em PC comum sem GPU.
- Tudo auditável: as [previsões quadro a quadro](resultados/observacoes.csv) e os [instantes dos ciclos](resultados/ciclos.csv) ficam em CSV.

![Demonstração](docs/img/demo.jpg)

### Limite honesto

Treino, ajuste dos pesos e demonstração usaram trechos da mesma gravação. As marcações de referência foram feitas por inspeção visual com ajuda de IA, antes de consultar as previsões do modelo. O próximo passo é validar num vídeo novo, com o modelo congelado e contagem manual feita por pessoas.

---

## Como rodar

Python 3.12+ (64 bits). No Windows dá para usar `INSTALAR_DEPENDENCIAS.cmd` e `CONTAR_EM_TEMPO_REAL.cmd`.

```bash
pip install -r requirements.txt
python acompanhar.py                     # abre a janela com recorte, postura e contador (Q ou Esc para sair)
python acompanhar.py --sem-janela --csv minha_execucao.csv
python avaliar.py --observacoes minha_execucao.csv   # compara com a referência visual
```

**Treinar de novo (opcional):** baixe o peso base `yolov8n-cls.pt` (link em [`dados/fontes.json`](dados/fontes.json)) para `modelos/` e rode `python treinar.py`. O treino usa 115 quadros dos primeiros 20 s (3 recortes deslocados por quadro, 345 exemplos) e 43 quadros entre 20,4 s e 27,7 s para selecionar os pesos, em 24 épocas.

## Estrutura

| Arquivo | Função |
| --- | --- |
| `acompanhar.py` | lê o vídeo, chama o modelo e mostra a contagem sincronizada |
| `processar.py` | recorta a região de interesse e extrai classe e confiança do YOLO |
| `ciclos.py` | máquina de estados que confirma as posturas e soma os ciclos |
| `avaliar.py` | compara os ciclos detectados com as marcações de referência |
| `treinar.py` | prepara os recortes e faz o ajuste fino do classificador |
| `dados/` | configuração (região, limiares), rótulos, referência visual e fontes |
| `modelos/postura_fanuc.pt` | pesos ajustados para o braço FANUC |
| `videos/fanuc.mp4` | gravação usada na demonstração |

---

## Créditos

- **Autores:** Bruno Correa Borges Silva ([@BrunoCorrea39](https://github.com/BrunoCorrea39)) e Rafael Ribas de Lima ([@ribasmar](https://github.com/ribasmar)), na disciplina de Processamento Digital de Imagens (Engenharia de Computação, UTFPR Apucarana, 2026/2).
- **Vídeo:** "Fanuc robot sorting in BRS2 Amazon fulfilment centre in Swindon", de Marc Auledas Noguera, [Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Fanuc_robot_sorting_in_BRS2_Amazon_fulfilment_centre_in_Swindon.webm), licença [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Convertido para MP4 a 10 quadros/s, sem áudio.
- **Modelo:** YOLOv8n-cls da [Ultralytics](https://docs.ultralytics.com/tasks/classify/), licença AGPL-3.0 ([cópia](licencas/Ultralytics.txt)).

---

## English summary

CycleVision counts the work cycles of an industrial robot arm from a fixed camera, with no wiring to the robot or PLC. OpenCV crops the arm's region, a fine-tuned YOLOv8n-cls (3 MB, CPU only) classifies each frame as retracted, in transition or extended, and a debounced state machine (two consecutive readings, confidence ≥ 0.62) adds one cycle for every extend-and-return. On a 65.6 s recording of a FANUC arm it counted **21/21 cycles** with ~0.1 s timing error and a 2.85 s median cycle time. Training and evaluation used the same recording; the next step is validating on a new video with human labels. Built by Bruno Correa Borges Silva and Rafael Ribas de Lima (UTFPR).
