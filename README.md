# 東京区議会議員選挙分析


## ファイル構成

+ README.md このファイル
+ 00_twea.py アプリケーショントップ
+ pages 分析アプリのフォルダ
+ jupyter クレンジングのためのjupyter labファイル
+ data 分析データ

## 目的
過去3回の東京都区議会議員選挙における候補者への投票数を表示する。

## 情報源

* [政治山](https://seijiyama.jp/)
* [選挙ドットコム](https://go2senkyo.com/)


## 方法

1. [政治山](https://seijiyama.jp/) からChrome＋Table Capture拡張機能を使って表データをCSV（またはExcel）データとしてスクレープ。
2. 選挙概要は政治山では不十分なことがあるので、[選挙ドットコム](https://go2senkyo.com/) で補完。
3. jupyterフォルダにあるnotebook(lab)ファイルを使ってクレンジング。
4. 可視化は、各区ごとに当選者の得票数を過去3回の選挙を追って折れ線グラフ、表で示した。最上部には選挙の概要を示した。



## 実行環境(セットアップ)

Python 3.13 で動作確認済み(3.14 は geopandas などの依存ライブラリが未対応の可能性があるため非推奨)。

```bash
cd kaigan_dashboard
python3.13 -m venv .venv          # pyenv の場合: PYENV_VERSION=3.13.2 python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run 00_Home.py          # 必ず kaigan_dashboard 直下で実行(データのパスがカレントディレクトリ基準)
```

* `.venv` は Git に含めない(`.gitignore` 済み)。
* pandas は 3 未満に固定している(`requirements.txt` のコメント参照)。

## Streamlit Community Cloud での公開

1. https://share.streamlit.io で「Create app」→ このリポジトリ(`MasaoMori/kaigan_dashboard`)、ブランチ `main`、Main file path に `00_Home.py` を指定。
2. 「Advanced settings」で **Python version は 3.13**、**Secrets** に次を貼り付ける(キーは https://www.carto.com/basemaps/apikey/ で取得):

   ```toml
   CARTO_API_KEY = "取得したAPIキー"
   ```
3. Deploy。キーを変えたいときは、アプリの Settings → Secrets を編集する。

* API キーは Git に入れない。ローカルでは `.streamlit/secrets.toml`(`.gitignore` 済み。見本は `secrets.toml.example`)。
* リポジトリは公開なので、`data/` の内容もすべて公開される。
* CARTO のキー管理画面で、使えるドメインをアプリの URL(`*.streamlit.app`)に限定すると安全。

## 人口データ(Ward Population)の年別管理

`data/population/<年>/` に年ごとのフォルダを置くと、サイドバー「データの年」の選択肢に自動で増える(新しい年が既定)。

| ファイル | 内容 |
|---|---|
| `for_bi.csv` | 町丁目×5歳階級。列: `区,町丁目名,大字町丁目コード,世代,gord,人口` |
| `for_bi_rough.csv` | 年齢別が公表されていない区の全世代総数。列: `区,町丁目名,世代(=全世代),人口` |
| `reference_date.csv` | 区ごとの `データ基準日`・`外国人の扱い`(画面に表示される) |

* `2023`: 従来のデータ(各区の基準日は 2022年1月〜2023年1月。基準日が分からない区は「不明」)。
* `2026`: 2026年に各区サイトから取得して整形したデータ。基準日は区ごとに異なる。
* 町丁目名は地図データ(`geoshape/*.geojson` の `S_NAME`)と一致させる(丁目は漢数字)。
* 年を追加するときは、フォルダを作って上の3ファイルを置くだけ(コード変更は不要)。

## 世帯数データ(Ward Households)の年別管理

`data/households/<年>/` に年ごとのフォルダを置くと、サイドバー「データの年」の選択肢に自動で増える。

| ファイル | 内容 |
|---|---|
| `households.csv` | 町丁目別の世帯数。列: `index,町丁目名,世帯数,区` |
| `reference_date.csv` | 区ごとの `データ基準日`・`外国人の扱い`(画面に表示される) |

* `2023`: 従来のデータ(品川区のみ。基準日不明)。
* `2026`: 2026年に各区サイトから取得した全23区のデータ。世帯数は総世帯数(外国人を含む)。基準日は区ごとに異なる(10月〜12月)。
* 町丁目名は地図データ(`geoshape/*.geojson` の `S_NAME`)と一致させる。

## Render(無料 Web サービス)での公開

`render.yaml` を用意してある。

1. https://render.com で GitHub を連携し、「New → Blueprint」でこのリポジトリを選ぶ(手動なら「New → Web Service」)。
2. 作成時に `CARTO_API_KEY` の値を入力する(キーは https://www.carto.com/basemaps/apikey/ で取得。Git には入れない)。
3. 手動で設定する場合: Build Command `pip install -r requirements.txt` / Start Command
   `streamlit run 00_Home.py --server.port $PORT --server.address 0.0.0.0 --server.headless true` /
   環境変数 `PYTHON_VERSION=3.13.2`、`CARTO_API_KEY` / Health Check Path `/_stcore/health`。

* CARTO のキーは、環境変数 `CARTO_API_KEY` → `.streamlit/secrets.toml`(または Community Cloud の Secrets)の順に探す(`carto_tiles.py`)。
* `PYTHON_VERSION` は Render が読む設定で、ソースコード側の対応は不要。
* 無料プランはメモリ約512MB。geopandas を使う Ward Population ページが落ちないか公開前に確認する。
* 15分ほどアクセスがないと停止し、次のアクセスで再起動する(初回表示に1分ほどかかる)。
* `requirements.txt` は動作確認済みのバージョンに固定している。
