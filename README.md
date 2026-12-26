# AA

画像を文字アート（AA）に変換するPythonツールです。JPEG/JFIF、PNG、WEBP、BMPなど、Pillowが読み込める画像形式に対応します。

## セットアップ

```powershell
python -m pip install -r requirements.txt
```

## 使い方

画像を指定（`--image` / `-i` は必須）：

```powershell
python aa.py --image "flandre.jfif"
python aa.py -i "flandre.jfif" --width 300
```

既定ではTXT・HTML・ANSIの3形式を出力します。出力ファイル名は入力画像名をもとに `*_aa.txt`、`*_aa.html`、`*_aa.ans` になります。

## オプション

| オプション | 説明 | 既定値 |
| --- | --- | --- |
| `-i, --image` | 入力画像のパス（必須） | — |
| `--width` | AAの横幅（10〜1000文字） | `160` |
| `--mode` | `brightness` / `edge` / `hybrid` | `hybrid` |
| `--format` | `txt` / `html` / `ansi` / `all` | `all` |
| `-o, --output` | 出力ファイル名のベース | 入力画像名 |
| `--contrast` | コントラスト倍率 | `1.25` |\n| `--sharpness` | 鮮明度・シャープ化（0で無効） | `2.0` |
| `--edge-strength` | hybrid時の輪郭寄与（0〜1） | `0.30` |
| `--background` | HTML/ANSIの背景（`black` / `white`） | `black` |

## 実行例

```powershell
# 300文字幅、輪郭を強めて全形式出力
python aa.py -i "flandre.jfif" --width 1000 --mode hybrid --sharpness 2.5 --contrast 1.35 --edge-strength 0.4

# HTMLだけ出力
python aa.py -i "flandre.jfif" --format html -o "output/flandre"

# 白背景向けのANSIアート
python aa.py -i "flandre.jfif" --format ansi --background white
```

## 鮮明度の調整\n\n`--sharpness` は画像の輪郭を強調します。高解像度のAAでは、例えば `--sharpness 2.5 --contrast 1.35` から調整してください。強くしすぎると輪郭にノイズが出る場合があります。元画像の解像度が低い場合、シャープ化だけで失われた細部を復元することはできません。\n\n## 出力について

- **TXT**: モノクロ文字アート。一般的な等幅フォントで表示してください。
- **HTML**: 元画像の色を文字ごとに適用した24-bitカラー表示です。
- **ANSI**: 24-bitカラーのエスケープシーケンスを含む `.ans` ファイルです。対応ターミナルで表示してください。

## 注意

- ターミナルやフォントによって文字幅・見た目が変わります。
- 大きな画像を高い `--width` で変換すると、出力ファイルも大きくなります。
- JFIFはJPEG画像として読み込みます。
