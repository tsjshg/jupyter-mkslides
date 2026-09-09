"""検証用のサンプルノートブック examples/presentation.ipynb を生成する。

matplotlib なしで済むよう、コードセルの画像出力には
純 Python で生成した小さな PNG を埋め込んでおく。
"""

import base64
import json
import struct
import zlib
from pathlib import Path


def make_png(width=200, height=100):
    def chunk(tag, data):
        c = tag + data
        return struct.pack(">I", len(data)) + c + struct.pack(">I", zlib.crc32(c))

    raw = b""
    for y in range(height):
        raw += b"\x00"  # filter: none
        for x in range(width):
            raw += bytes((x * 255 // width, y * 255 // height, 128))
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", zlib.compress(raw))
        + chunk(b"IEND", b"")
    )


_cell_count = 0


def _next_id():
    global _cell_count
    _cell_count += 1
    return f"cell-{_cell_count}"


def md_cell(source, slide_type=None):
    meta = {"slideshow": {"slide_type": slide_type}} if slide_type else {}
    return {"cell_type": "markdown", "id": _next_id(), "metadata": meta, "source": source}


def code_cell(source, outputs, slide_type=None):
    meta = {"slideshow": {"slide_type": slide_type}} if slide_type else {}
    return {
        "cell_type": "code",
        "id": _next_id(),
        "execution_count": 1,
        "metadata": meta,
        "source": source,
        "outputs": outputs,
    }


png_b64 = base64.b64encode(make_png()).decode("ascii")

# polars が出力する DataFrame の HTML 表現(実物と同じ構造)
POLARS_HTML = (
    "<div><style>\n"
    ".dataframe > thead > tr,\n"
    ".dataframe > tbody > tr {\n"
    "  text-align: right;\n"
    "  white-space: pre-wrap;\n"
    "}\n"
    "</style>\n"
    '<small>shape: (2, 1)</small><table border="1" class="dataframe">'
    "<thead><tr><th>date_col</th></tr><tr><td>datetime[ns]</td></tr></thead>"
    "<tbody><tr><td>2026-09-10 09:00:00</td></tr><tr><td>2026-09-11 09:00:00</td></tr></tbody>"
    "</table></div>"
)

nb = {
    "nbformat": 4,
    "nbformat_minor": 5,
    "metadata": {
        "kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"},
        "language_info": {"name": "python"},
    },
    "cells": [
        md_cell("# サンプルプレゼンテーション\n\njupyter-mkslides の動作確認", "slide"),
        md_cell("これは発表者用のメモです。スライドには表示されません。", "notes"),
        md_cell("## 通常のセル\n\nslide_type 未設定のセルは 1 セル 1 ページになります。"),
        code_cell(
            "print('Hello, mkslides!')",
            [{"output_type": "stream", "name": "stdout", "text": "Hello, mkslides!\n"}],
            "slide",
        ),
        md_cell("これは fragment セル。前のスライドに続けて表示されます。", "fragment"),
        md_cell("### サブスライド\n\n`-v-` で縦方向に区切られます。", "subslide"),
        code_cell(
            "plot()  # グラフを描画",
            [
                {
                    "output_type": "execute_result",
                    "execution_count": 1,
                    "metadata": {},
                    "data": {
                        "image/png": png_b64,
                        "text/plain": "<Figure size 200x100>",
                    },
                }
            ],
            "slide",
        ),
        code_cell(
            "df  # polars の DataFrame を表示",
            [
                {
                    "output_type": "execute_result",
                    "execution_count": 2,
                    "metadata": {},
                    "data": {
                        "text/html": POLARS_HTML,
                        "text/plain": "shape: (2, 1)\n┌─────────────────────┐\n│ date_col            │\n└─────────────────────┘",
                    },
                }
            ],
            "slide",
        ),
        md_cell("この skip セルは出力されないはずです。", "skip"),
        md_cell("## まとめ\n\n- ここが最後のスライドです", "slide"),
    ],
}

out = Path(__file__).parent / "presentation.ipynb"
out.write_text(json.dumps(nb, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"wrote {out}")
