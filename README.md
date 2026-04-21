# Videre

Servidor web para **deteção de objetos em streams, imagens e vídeos** com
[Ultralytics YOLO](https://docs.ultralytics.com). Escolhe automaticamente o
melhor acelerador disponível — **CUDA**, **ROCm**, **MPS**, **Intel XPU** ou CPU.

Reescrito em 2026 sobre **FastAPI + SQLAlchemy 2 async + Ultralytics/PyTorch**.
Projeto original de fim de curso (UAL, 2021) por
[@brunu97](https://github.com/brunu97), [@DiogoFreeDom](https://github.com/DiogoFreeDom),
[@Reinaldo1998](https://github.com/Reinaldo1998) e Ricardo Cardoso.

---

## Funcionalidades

- 🎥 Câmaras em tempo real (RTSP/HTTP/webcam) com deteção contínua
- 🖼️ Processamento de imagens (PNG/JPG/JPEG)
- 🎞️ Processamento de vídeos (MP4 → WebM anotado)
- 🖥️ Interface web completa: login/registo, painel, galeria, upload
- 🧠 Modelo YOLOv8/v11 via Ultralytics (descarregado automaticamente)
- ⚡ Aceleração automática em qualquer GPU — sem mudar código

## Requisitos

- **Python 3.11+**
- Suporte opcional de GPU (ver tabela abaixo)

## Início rápido (testar)

Para experimentar em CPU em poucos comandos:

```bash
git clone <este-repo>
cd Videre-main

python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # macOS / Linux

pip install -e .
python VidereApp/run.py
```

Abre <http://127.0.0.1:5000>, regista uma conta e:

1. **Carregar** → escolhe um PNG/JPG ou MP4, ativa filtros, processa.
2. **Câmaras** → *Nova câmara* com link RTSP (`rtsp://...`), HTTP, ou `0` para a webcam local.
3. **Galeria** → vê frames e vídeos guardados.

> Na primeira execução, o Ultralytics descarrega `yolov8n.pt` (~6 MB).
> O dispositivo de inferência ativo (CUDA/ROCm/MPS/XPU/CPU) aparece como
> badge na barra do topo. Para acelerar, instala o PyTorch da tua GPU **antes**
> de `pip install -e .` — ver a próxima secção.

## Instalação

```bash
git clone <este-repo>
cd Videre-main
python -m venv .venv
# Windows:  .venv\Scripts\activate
# Unix:     source .venv/bin/activate

pip install -e .
```

A instalação base usa o build de **CPU** do PyTorch. Para GPU, instala o PyTorch
adequado **antes** de `pip install -e .` (ou força depois com `pip install --upgrade --force-reinstall ...`):

| Plataforma | Comando |
|---|---|
| **NVIDIA (CUDA 12.1)** | `pip install torch torchvision --index-url https://download.pytorch.org/whl/cu121` |
| **NVIDIA (CUDA 11.8)** | `pip install torch torchvision --index-url https://download.pytorch.org/whl/cu118` |
| **AMD (ROCm 6.1, Linux)** | `pip install torch torchvision --index-url https://download.pytorch.org/whl/rocm6.1` |
| **Apple Silicon (MPS)** | `pip install torch torchvision` (MPS já vem no build oficial no macOS) |
| **Intel Arc (XPU)** | `pip install torch --index-url https://download.pytorch.org/whl/xpu` |
| **CPU** | `pip install torch torchvision` |

Consulta sempre <https://pytorch.org/get-started/locally/> para o comando atual.

## Executar

```bash
python VidereApp/run.py
```

Ou, equivalente, via script instalado:

```bash
videre
```

A aplicação arranca em <http://127.0.0.1:5000>. Na primeira execução, o
Ultralytics descarrega o modelo (`yolov8n.pt`, ~6 MB).

## Configuração

Tudo é configurável via variáveis de ambiente (prefixo `VIDERE_`) ou
ficheiro `.env` na raiz do projeto:

```ini
# .env
VIDERE_PORT=5000
VIDERE_DEBUG=false
VIDERE_MODELO_YOLO=yolov8n.pt        # ou yolov8s.pt, yolo11n.pt, etc.
VIDERE_DISPOSITIVO=auto              # auto, cuda, rocm, mps, xpu, cpu
VIDERE_CONFIANCA_CAMARA=0.5
VIDERE_RESOLUCAO_INFERENCIA_CAMARA=320
VIDERE_BASE_DADOS=sqlite+aiosqlite:///videre.db
```

O dispositivo ativo é mostrado na barra superior de cada página.

## Estrutura do projeto

```
VidereApp/
├── app.py              # App FastAPI (lifespan, middleware, rotas)
├── run.py              # Entrypoint uvicorn
├── config.py           # Pydantic Settings
├── dispositivo.py      # Seleção multi-backend (CUDA/ROCm/MPS/XPU/CPU)
├── detector.py         # Motor Ultralytics YOLO
├── dataset.py          # Classes COCO
├── modelos.py          # Modelos ORM (SQLAlchemy 2.x)
├── videredb.py         # Operações BD async
├── utilizador.py       # Câmaras, imagens e vídeos em memória
├── dependencias.py     # Dependencies FastAPI + templates
├── rotas/              # Rotas agrupadas por contexto
│   ├── autenticacao.py
│   ├── painel.py
│   ├── camara.py
│   ├── nova_camara.py
│   ├── galeria.py
│   └── carregar_ficheiros.py
├── templates/          # Jinja2 (Bootstrap 5)
└── static/
```

## Alterações face à versão original de 2021

- **Flask → FastAPI** (async nativo, OpenAPI, Pydantic)
- **OpenCV DNN + YOLOv3** → **PyTorch + Ultralytics YOLOv8/v11**
  - Antes: só CUDA. Agora: **CUDA, ROCm, MPS, XPU, CPU**.
- **PostgreSQL → SQLite** (sem necessidade de instalar PG — fica em `VidereApp/videre.db`)
- **SQLAlchemy 1.4 raw SQL → SQLAlchemy 2.x ORM async**
  - Corrigidas **múltiplas vulnerabilidades de SQL injection**
- **Threading bruto → asyncio** com `run_in_executor` para I/O bloqueante
- **Sessão Flask → Starlette `SessionMiddleware`**
- **Bootstrap 4 + jQuery → Bootstrap 5 (vanilla JS)**
- `requirements.txt` → `pyproject.toml`
- Config via **Pydantic Settings** (env vars / `.env`)

## API / documentação automática

Porque é FastAPI, também tens documentação interativa:

- Swagger UI: <http://127.0.0.1:5000/docs>
- ReDoc: <http://127.0.0.1:5000/redoc>

## Licença

MIT.
