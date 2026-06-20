"""
Controle de Semáforo Inteligente com Threads
=============================================

Arquitetura:
  - Thread Sensor: lê fluxo de veículos de cada via
  - Thread Controlador: decide a fase do semáforo com base no fluxo
  - Memória compartilhada: dicionário `estado` (protegido por Lock)
  - Queue: sensores enviam leituras para o controlador
"""

import threading
import time
import random
import queue
from datetime import datetime

# ─── MEMÓRIA COMPARTILHADA ────────────────────────────────────────────────────
estado = {
    "fase_ativa": "NS",          # NS = Norte-Sul aberto | EW = Leste-Oeste aberto
    "tempo_fase": 10,            # segundos de verde para a fase ativa
    "fluxo": {"NS": 0, "EW": 0}, # veículos/minuto detectados
    "ciclos": 0,
    "rodando": True,
}
lock = threading.Lock()          # protege leituras/escritas em `estado`
fila_sensores = queue.Queue()    # canal sensor → controlador

VERDE  = "\033[92m"
AMARELO = "\033[93m"
VERMELHO = "\033[91m"
RESET  = "\033[0m"
AZUL   = "\033[94m"
BOLD   = "\033[1m"

def log(prefixo, msg, cor=RESET):
    ts = datetime.now().strftime("%H:%M:%S.%f")[:-3]
    print(f"{cor}{BOLD}[{ts}] {prefixo}{RESET} {msg}")


# ─── THREAD SENSORES (uma por via) ────────────────────────────────────────────
def thread_sensor(via: str):
    """
    Simula sensor de contagem de veículos.
    Produz uma leitura a cada 2 s e coloca na fila_sensores (Queue).
    """
    while True:
        with lock:
            if not estado["rodando"]:
                break

        # Simula variação de tráfego (rush hour às :30)
        segundo_atual = int(time.time()) % 60
        fator = 2.5 if 28 <= segundo_atual <= 35 else 1.0
        fluxo_lido = int(random.gauss(20, 5) * fator)
        fluxo_lido = max(0, fluxo_lido)

        # Coloca leitura na fila compartilhada (produtor)
        fila_sensores.put({"via": via, "fluxo": fluxo_lido})
        log(f"SENSOR-{via}", f"fluxo detectado: {fluxo_lido} veíc/min", AZUL)
        time.sleep(2)


# ─── THREAD CONTROLADOR ───────────────────────────────────────────────────────
def thread_controlador():
    """
    Consome leituras da fila_sensores (consumidor).
    Ajusta a fase e o tempo de verde com base no fluxo relativo das vias.
    Usa Lock para escrever no estado compartilhado.
    """
    while True:
        with lock:
            if not estado["rodando"]:
                break

        try:
            leitura = fila_sensores.get(timeout=1)
        except queue.Empty:
            continue

        via   = leitura["via"]
        fluxo = leitura["fluxo"]

        # Atualiza fluxo na memória compartilhada (seção crítica)
        with lock:
            estado["fluxo"][via] = fluxo
            fluxo_ns = estado["fluxo"]["NS"]
            fluxo_ew = estado["fluxo"]["EW"]
            fase_atual = estado["fase_ativa"]

        total = fluxo_ns + fluxo_ew
        if total == 0:
            continue

        # Calcula razão de desequilíbrio
        razao = fluxo_ns / total  # % do tráfego que está em NS

        # Decisão: se >60% do fluxo está na outra via, troca fase
        nova_fase = fase_atual
        if razao > 0.60:
            nova_fase = "NS"
            novo_tempo = min(30, max(10, int(fluxo_ns / 3)))
        elif razao < 0.40:
            nova_fase = "EW"
            novo_tempo = min(30, max(10, int(fluxo_ew / 3)))
        else:
            novo_tempo = 15  # equilíbrio → tempo padrão

        with lock:
            if nova_fase != estado["fase_ativa"]:
                estado["ciclos"] += 1
                ciclo = estado["ciclos"]
                estado["fase_ativa"] = nova_fase
                estado["tempo_fase"] = novo_tempo
                fase_str = nova_fase
            else:
                estado["tempo_fase"] = novo_tempo
                ciclo = estado["ciclos"]
                fase_str = None

        if fase_str:
            log("CTRL", f"ciclo #{ciclo}  VERDE → {fase_str}  ({novo_tempo}s)  "
                        f"[NS={fluxo_ns} | EW={fluxo_ew}]", VERDE)

        fila_sensores.task_done()


# ─── THREAD DISPLAY ───────────────────────────────────────────────────────────
def thread_display():
    """
    Lê o estado compartilhado (read-only com Lock) e imprime o painel.
    """
    while True:
        time.sleep(3)
        with lock:
            if not estado["rodando"]:
                break
            fase  = estado["fase_ativa"]
            tempo = estado["tempo_fase"]
            fns   = estado["fluxo"]["NS"]
            few   = estado["fluxo"]["EW"]
            ciclos = estado["ciclos"]

        ns_cor = VERDE if fase == "NS" else VERMELHO
        ew_cor = VERDE if fase == "EW" else VERMELHO

        print(f"\n{'─'*50}")
        print(f"  {BOLD}PAINEL DO SEMÁFORO{RESET}  (ciclos: {ciclos})")
        print(f"  Norte-Sul   {ns_cor}{'● VERDE' if fase=='NS' else '● VERMELHO'}{RESET}  |  fluxo: {fns} veíc/min")
        print(f"  Leste-Oeste {ew_cor}{'● VERDE' if fase=='EW' else '● VERMELHO'}{RESET}  |  fluxo: {few} veíc/min")
        print(f"  Tempo de verde: {tempo}s")
        print(f"{'─'*50}\n")


# ─── MAIN ──────────────────────────────────────────────────────────────────────
def main():
    print(f"\n{BOLD}{'='*50}")
    print("  SEMÁFORO INTELIGENTE — Controle Concorrente")
    print(f"{'='*50}{RESET}\n")
    print("Threads ativas: Sensor-NS, Sensor-EW, Controlador, Display")
    print("Pressione Ctrl+C para encerrar.\n")

    threads = [
        threading.Thread(target=thread_sensor, args=("NS",), name="Sensor-NS", daemon=True),
        threading.Thread(target=thread_sensor, args=("EW",), name="Sensor-EW", daemon=True),
        threading.Thread(target=thread_controlador, name="Controlador", daemon=True),
        threading.Thread(target=thread_display,    name="Display",     daemon=True),
    ]

    for t in threads:
        t.start()
        log("MAIN", f"thread iniciada: {t.name}", AMARELO)

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        with lock:
            estado["rodando"] = False
        print(f"\n{AMARELO}Encerrando simulação...{RESET}")
        time.sleep(1)
        print(f"{VERDE}Simulação encerrada com sucesso.{RESET}\n")


if __name__ == "__main__":
    main()
