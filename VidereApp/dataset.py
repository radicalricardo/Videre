"""Classes COCO (80 objetos) e cores associadas."""
from __future__ import annotations

from pathlib import Path

_CORES = [
    (255, 0, 0),
    (255, 163, 0),
    (255, 39, 220),
    (0, 39, 220),
    (0, 248, 85),
    (109, 51, 64),
    (253, 250, 247),
    (1, 142, 41),
]

_classes_raw: dict[int, str] = {}
_cores: dict[int, tuple[int, int, int]] = {}


def _carregar() -> None:
    """Carrega os nomes das classes a partir de coco.names local, com fallback embutido."""
    coco = Path(__file__).resolve().parent / "yolo" / "coco.names"
    if coco.exists():
        linhas = [x.strip() for x in coco.read_text(encoding="utf-8").splitlines() if x.strip()]
    else:
        linhas = _CLASSES_COCO_FALLBACK

    for idx, nome in enumerate(linhas):
        _classes_raw[idx] = nome
        _cores[idx] = _CORES[(idx // 10) % len(_CORES)]


_CLASSES_COCO_FALLBACK = [
    "person", "bicycle", "car", "motorbike", "aeroplane", "bus", "train", "truck", "boat",
    "traffic light", "fire hydrant", "stop sign", "parking meter", "bench", "bird", "cat",
    "dog", "horse", "sheep", "cow", "elephant", "bear", "zebra", "giraffe", "backpack",
    "umbrella", "handbag", "tie", "suitcase", "frisbee", "skis", "snowboard", "sports ball",
    "kite", "baseball bat", "baseball glove", "skateboard", "surfboard", "tennis racket",
    "bottle", "wine glass", "cup", "fork", "knife", "spoon", "bowl", "banana", "apple",
    "sandwich", "orange", "broccoli", "carrot", "hot dog", "pizza", "donut", "cake", "chair",
    "sofa", "pottedplant", "bed", "diningtable", "toilet", "tvmonitor", "laptop", "mouse",
    "remote", "keyboard", "cell phone", "microwave", "oven", "toaster", "sink", "refrigerator",
    "book", "clock", "vase", "scissors", "teddy bear", "hair drier", "toothbrush",
]

_carregar()

classes: dict[int, str] = dict(sorted(_classes_raw.items(), key=lambda item: item[1]))
classes_cores: dict[int, tuple[int, int, int]] = _cores


def cor_bgr(class_id: int) -> tuple[int, int, int]:
    """Devolve a cor no formato BGR esperado pelo OpenCV."""
    r, g, b = classes_cores.get(class_id, (200, 200, 200))
    return (b, g, r)
