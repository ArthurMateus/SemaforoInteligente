# Semáforo Inteligente

Simulação de um cruzamento com semáforo adaptativo, feita para estudar **programação concorrente** em Python. Sensores medem o fluxo de veículos de cada via e um controlador ajusta a fase e o tempo de verde conforme o tráfego.

![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white)
![Threads](https://img.shields.io/badge/threading-concorr%C3%AAncia-555?style=flat-square)

## Arquitetura

```
Sensor-NS ──┐
            ├──> Queue (fila_sensores) ──> Controlador ──> estado compartilhado (Lock) ──> Display
Sensor-EW ──┘
```

- **Sensores (2 threads):** simulam a contagem de veículos por minuto em cada via, com horário de pico, e enviam as leituras para uma fila.
- **Controlador (1 thread):** consome a fila (padrão produtor/consumidor). Se mais de 60% do fluxo estiver em uma via, abre o verde para ela e calcula o tempo de verde entre 10 e 30 segundos.
- **Display (1 thread):** lê o estado compartilhado e mostra um painel colorido no terminal.
- **Sincronização:** o estado fica num dicionário protegido por `threading.Lock`, e a comunicação entre threads usa `queue.Queue`.

## Como executar

```bash
python semaforo_inteligente.py
```

Não precisa de dependências externas. Pressione `Ctrl+C` para encerrar.
