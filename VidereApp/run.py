"""Ponto de entrada do servidor Videre."""
from __future__ import annotations

import sys
from pathlib import Path

_RAIZ = Path(__file__).resolve().parent
if str(_RAIZ) not in sys.path:
    sys.path.insert(0, str(_RAIZ))


def main() -> None:
    import uvicorn

    from config import definicoes

    uvicorn.run(
        "app:app",
        host=definicoes.host,
        port=definicoes.port,
        reload=definicoes.reload,
        log_level="info",
    )


if __name__ == "__main__":
    main()
