# jupyter-mkslides

Jupyter Notebook (`.ipynb`) を [mkslides](https://github.com/MartenBE/mkslides) 用の
Markdown に変換する `nbconvert` カスタムエクスポーターです。
[Marp](https://marp.app) 用の出力にも試験的に対応しています。

## インストール

```bash
pip install jupyter-mkslides
```

## 使い方

```bash
jupyter nbconvert --to mkslides presentation.ipynb
```

`presentation.md` と、画像出力を格納した `presentation_files/` が生成されます。
生成された Markdown はそのまま mkslides に入力できます。このとき `.md` ファイル
単体ではなく、**それを含むディレクトリ**を渡してください。

```bash
mkslides serve .
# または
mkslides build .
```

mkslides に `.md` ファイル単体を渡すと、出力サイトには mkslides 標準のアセットしか
コピーされないため、`presentation_files/` の画像や、Markdown セル内で参照している
画像(`<img src="photo.jpg">` など)が表示されません。ディレクトリを渡せば
その中のファイルがすべてコピーされます。逆に言えば何でもコピーされるので、
プロジェクトのルート(`.venv` などがある場所)ではなく、Markdown と画像だけを
入れたスライド専用のフォルダで実行してください。

## セルメタデータの扱い

各セルの `metadata.slideshow.slide_type`(Jupyter の Slideshow ツールバーで設定)
に応じて次のように変換されます。

| slide_type | 変換結果 |
|---|---|
| `slide` | セルの前に `---`(新しいスライド) |
| `subslide` | デフォルトは `slide` と同じ(`---`)。オプションで `-v-`(下記参照) |
| `fragment` | 直前のスライドに続けて出力 |
| `notes` | `Note:` を付けて直前のスライドのスピーカーノートに |
| `skip` | 出力しない |
| 未設定 / `-` | 1セル = 1スライドとなるよう `---` を挿入 |

### subslide を縦方向のスライドにする

mkslides(reveal.js)のデフォルト設定には縦方向スライドの区切り文字がないため、
`subslide` は標準では通常のスライド区切り(`---`)として出力します。
縦方向スライドを使う場合は、変換時にオプションを指定し、

```bash
jupyter nbconvert --to mkslides --MkSlidesExporter.subslide_as_vertical=True presentation.ipynb
```

mkslides 側の `mkslides.yml` で縦区切りを有効にしてください。

```yaml
slides:
  separator_vertical: '^\s*-v-\s*$'
```

コードセルの画像出力(`image/png` など)は nbconvert 標準の
`ExtractOutputPreprocessor` により `{ノートブック名}_files/` に保存され、
`![png](...)` 形式でリンクされます。

### HTML 出力(DataFrame の表など)

pandas / polars の DataFrame 表示のような `text/html` 出力は、スライドに収まるよう
全体を1つの `<small>` で囲んで出力します。出力に元から含まれる `<small>` タグ
(polars は `shape:` の行に付けています)は、二重に縮小されないよう取り除きます。
HTML をそのまま出力したい場合は次のオプションで無効化できます。

```bash
jupyter nbconvert --to mkslides --MkSlidesExporter.html_output_small=False presentation.ipynb
```

どちらの場合も、HTML 出力に含まれる空行は取り除きます。Markdown では空行で HTML
ブロックが終わり、残りが Markdown として解釈されてしまうためです(pandas が表と一緒に
出力する CSS が壊れる原因になっていました)。`<pre>` の中の空行は保持します。

## Marp 向けに変換する(試作版)

同じノートブックを [Marp](https://marp.app) 用の Markdown にも変換できます。
PDF や PowerPoint で配布したい場合はこちらが便利です。

```bash
jupyter nbconvert --to marp presentation.ipynb
marp --pdf --allow-local-files presentation.md
```

`--allow-local-files` は、`presentation_files/` の画像を PDF / PPTX に含めるために必要です。
内容を信頼できる Markdown にだけ使ってください。

mkslides 向けとの違いは次のとおりです。

- 先頭に `marp: true` を含む front matter を出力します。
- `notes` は HTML コメント(Marp の発表者ノート)になります。
- Marp には縦方向スライドがないため、`subslide` は常に `---` になります。
- `text/html` 出力からは `<style>` を取り除きます。Marp は許可リストにある HTML 要素
  しか表示しないため、それ以外の要素(スクリプト・SVG・フォーム部品・`<progress>` など。
  例: Plotly)を含む出力は、画像やテキストなど別の形式の出力で代用し、警告を表示します。
  別の形式がなければ何も出力しません。
- Marp は `style` 属性と `id` 属性も取り除くため、pandas の `Styler` や `rich` の
  色付けは失われます。表そのものは残ります。

| オプション | 内容 |
|---|---|
| `--MarpExporter.theme=gaia` | テーマ |
| `--MarpExporter.size=4:3` | スライドの比率 |
| `--MarpExporter.paginate=True` | ページ番号を表示 |
| `--MarpExporter.font_size=22px` | 全スライドの基本の文字サイズ |
| `--MarpExporter.html_output_small=False` | HTML 出力を `<small>` で囲まない |

Marp は縦に長い内容を自動では縮小しません。下にはみ出す場合は `font_size` を
小さくするか、セルを分けてください。

## 開発

```bash
uv run pytest
```

で `tests/` のテストを実行します。`examples/` にある変換済みファイルが現在のコードの
出力と一致するかも確認するので、出力を変えたときは作り直してください
(サンプルのノートブックは `examples/make_example.py` で生成します)。
