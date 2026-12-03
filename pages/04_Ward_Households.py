import pandas as pd
import geopandas as gpd
import folium
import matplotlib
import mapclassify
import numpy as np
import os
import streamlit as st
import st_aggrid as AgGrid
from streamlit_folium import st_folium

# CARTO ベースマップ(API キー必須)。キーは .streamlit/secrets.toml か環境変数 CARTO_API_KEY から読む。
try:
    _carto_key = st.secrets['CARTO_API_KEY']
except (KeyError, FileNotFoundError):   # secrets.toml が無い/キー未設定のときは環境変数
    _carto_key = os.environ.get('CARTO_API_KEY', '')
CARTO_TILES = 'https://basemaps.cartocdn.com/rastertiles/light_all/{z}/{x}/{y}.png?key=' + _carto_key
CARTO_ATTR = '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors &copy; <a href="https://carto.com/attributions">CARTO</a>'
if not _carto_key:
    st.warning('CARTO の API キーが未設定のため、地図の背景が表示されません。.streamlit/secrets.toml を確認してください。')


### 各種定数の設定
#
# ファイルのありか
#
d = os.getcwd()
geodir = d + '/geoshape/'
datadir = d + '/data/'

#
# 地図の色目
#
mapcolor = {'赤':'Reds',
         '青':'Blues',
         '緑':'Greens',
         '黒':'Greys',
         '橙':'Oranges',
         '紫':'Purples'
         }

#
# 世帯分布データ(年別)
#   data/households/<年>/households.csv     列: index,町丁目名,世帯数,区
#   data/households/<年>/reference_date.csv 区ごとのデータ基準日・外国人の扱い
#   年のフォルダを追加すると、選択肢に自動で増える。
#
hhdir = d + '/data/households/'
years = sorted([x for x in os.listdir(hhdir) if os.path.isdir(hhdir + x)], reverse=True)


@st.cache_data
def load_households(year):
    base = hhdir + year + '/'
    return pd.read_csv(base + 'households.csv'), pd.read_csv(base + 'reference_date.csv')


year = st.sidebar.selectbox('データの年', years, format_func=lambda y: y + '年')
households, rf = load_households(year)
refd = dict(zip(rf['区名'], rf['データ基準日']))
foreign = dict(zip(rf['区名'], rf['外国人の扱い']))

# その年のデータがある区だけを、標準の並びで選択肢にする
all_ward = ['千代田区', '中央区', '港区', '新宿区', '文京区', '台東区',
            '墨田区', '江東区', '品川区', '目黒区', '大田区', '世田谷区',
            '渋谷区', '中野区', '杉並区', '豊島区', '北区', '荒川区',
            '板橋区', '練馬区', '足立区', '葛飾区', '江戸川区']
ward = [x for x in all_ward if x in set(households['区'])]

w = st.sidebar.selectbox("区名", ward) # 区を選択

# 地図の色目を決める
cclr = st.sidebar.radio('地図の色',['赤','青','緑','黒','橙','紫'],horizontal=True)

# 選んだ市区のgeoデータ
gdf = gpd.read_file(geodir + w + '.geojson')
gdf = gdf[gdf['HCODE']==8101]

# Geoとデータのまーじ
result_tmp = pd.merge(households[households['区']==w], gdf,
                      left_on=['区','町丁目名'],
                      right_on=['CITY_NAME','S_NAME'])

result = gpd.GeoDataFrame(result_tmp)

result_map = result.explore(column=result['世帯数'],
                            cmap=mapcolor[cclr],
                            tooltip=['町丁目名','世帯数'],
                            tiles=CARTO_TILES,
                            attr=CARTO_ATTR)

st.subheader(w+'世帯数分布')
st.caption(f'データの年: {year}年 ／ 基準日(区発表): {refd.get(w, "不明")} ／ 外国人: {foreign.get(w, "不明")}')

    
st_folium(result_map, width='100%')

# 飛び地などで地図の図形が複数に分かれた町丁目は、表では1行にする
ag_res = result.sort_values('KEY_CODE')[['町丁目名','世帯数']].drop_duplicates('町丁目名')
AgGrid.AgGrid(ag_res, fit_columns_on_grid_load=True)
#st.table(ag_res)
