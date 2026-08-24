
# Jupyter Notebook to mkslides 変換ツール仕様書

## 1. 概要

Jupyter Notebook (`.ipynb`) ファイルを、プレゼンテーション作成ツール「mkslides」用の Markdown (`.md`) ファイルに変換するツールを作成する。
単なる独立したスクリプトではなく、Jupyter 標準の `nbconvert` の拡張機能（Custom Exporter）として実装し、`jupyter nbconvert --to mkslides` コマンドで実行できるようにする。

ノートブックファイルから変換したこのMarkdownファイルは maslides コマンドにそのまま入力できる形式にする。

MkSlidesの詳細は次のURLを参照 https://github.com/MartenBE/mkslides 

## 2. 全体アーキテクチャ

`nbconvert` のカスタムエクスポーターとして、以下の3つの要素を実装・パッケージ化する。

1. **カスタム Jinja2 テンプレート:** セルの描画時にメタデータを判定し、mkslides用の区切り文字を挿入する。
2. **カスタム Exporter クラス:** `MarkdownExporter` を継承し、カスタムテンプレートを読み込むPythonクラス。
3. **パッケージ設定 (pyproject.toml):** Entry Points を利用して `--to mkslides` オプションをJupyterに登録する。

## 3. 詳細仕様と実装コンポーネント

### 3.1 カスタム Jinja2 テンプレート (`mkslides.j2`)

* `nbconvert` に標準で組み込まれている Markdown 用のテンプレート（`markdown/index.j2.j2` など）を継承 (`extends`) する。
* 各セルのメタデータ `cell.metadata.slideshow.slide_type` の値を判定し、以下のようにMarkdownテキストを制御する。
* **`slide`**: セルの手前に `---` (mkslidesのスライド区切り) を挿入する。
* **`skip`**: そのセルの出力（コード、マークダウン問わず）をスキップし、Markdownに出力しない。
* **`subslide` / `fragment` / `notes**`: mkslides で特定の記法があればそれに従う（基本は `slide` の処理を優先して実装）。
* 設定なし (`-` またはキーが存在しない): 1セル、1ページになるように出力する。
* Notebook内のコードセルの出力結果（グラフ画像など）は、適切なディレクトリ（例: `imgs/`）に自動で保存され、Markdown内に `![png](...)` の形式でリンクが張られていること。



### 3.2 カスタム Exporter クラス (`exporter.py` など)

* `nbconvert.exporters.markdown.MarkdownExporter` を継承した `MkSlidesExporter` クラスを作成する。
* クラス内で、先ほど作成したカスタムテンプレート (`mkslides.j2`) を使用するようにパスやファイル名を設定する (`_template_file_default` などのオーバーライド)。
* グラフなどの画像出力 (`image/png` 等) があるセルに対応するため、画像ファイルを別ファイルとして切り出して保存する処理は `nbconvert` 標準の `ExtractOutputPreprocessor` が機能する状態を維持する。

### 3.3 パッケージングとエントリーポイント (`pyproject.toml`)

* ツールを `pip install .` でインストール可能なPythonパッケージとして構成する。
* `pyproject.toml` の `[project.entry-points."nbconvert.exporters"]` に設定を追加し、コマンドラインから以下のように呼び出せるようにする。
```toml
[project.entry-points."nbconvert.exporters"]
mkslides = "your_package_name.exporter:MkSlidesExporter"

```


* 依存関係 (`dependencies`) には `nbconvert` を含めること。

## 4. 期待される動作

以下のコマンドを実行した際、正常に `presentation.md` が生成されること。

```bash
# インストール
pip install -e .

# 変換の実行
jupyter nbconvert --to mkslides presentation.ipynb

```