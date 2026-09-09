# jupyter-mkslides

Jupyter Notebook (`.ipynb`) を [mkslides](https://github.com/MartenBE/mkslides) 用の
Markdown に変換する `nbconvert` カスタムエクスポーターです。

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
