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

#
# 世代
#
fiveband = ['0~4歳', '5~9歳', '10~14歳', '15~19歳', '20~24歳', '25~29歳', '30~34歳',
 '35~39歳', '40~44歳', '45~49歳', '50~54歳', '55~59歳', '60~64歳', '65~69歳',
 '70~74歳', '75~79歳', '80~84歳', '85~89歳', '90~94歳', '95~99歳'] #, '100~104歳',
# '105~109歳', '110~114歳', '115~119歳', '120~124歳', '125~129歳']#, '130歳以上']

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
# 人口分布データ(年別)
#   data/population/<年>/for_bi.csv        町丁目×5歳階級
#   data/population/<年>/for_bi_rough.csv  全世代の総数のみの区(年齢別が公表されていない区)
#   data/population/<年>/reference_date.csv 区ごとのデータ基準日・外国人の扱い
#   年のフォルダを追加すると、選択肢に自動で増える。
#
popdir = d + '/data/population/'
years = sorted([x for x in os.listdir(popdir) if os.path.isdir(popdir + x)], reverse=True)


@st.cache_data
def load_population(year):
    base = popdir + year + '/'
    final = pd.read_csv(base + 'for_bi.csv')
    rough_final = pd.read_csv(base + 'for_bi_rough.csv')
    rf = pd.read_csv(base + 'reference_date.csv')
    return final, rough_final, rf


year = st.sidebar.selectbox('データの年', years, format_func=lambda y: y + '年')
final, rough_final, rf = load_population(year)

refd = dict(zip(rf['区名'], rf['データ基準日']))
foreign = dict(zip(rf['区名'], rf['外国人の扱い']))

ward = ['千代田区', '中央区', '港区', '新宿区', '文京区', '台東区',
        '墨田区', '江東区', '品川区', '目黒区', '大田区', '世田谷区',
        '渋谷区', '中野区', '杉並区', '豊島区', '北区', '荒川区',
        '板橋区', '練馬区', '足立区', '葛飾区', '江戸川区']

#ward=['港区','目黒区','大田区','品川区','渋谷区',
#      '中央区','台東区','千代田区','練馬区','世田谷区',
#      '北区','葛飾区','板橋区','江戸川区','墨田区','新宿区','文京区',
#      '中野区','杉並区','豊島区','江東区','足立区','荒川区']

# 年齢別が無く全世代の総数だけの区(データの年ごとに for_bi_rough.csv から決まる)
rough_ward = sorted(rough_final['区'].unique())

# ['北区','葛飾区','板橋区','江戸川区','墨田区','新宿区','文京区',
# '中野区','杉並区','豊島区','江東区','足立区','荒川区']
#
# 板橋区桜川一丁目と二丁目は合算
# 

w = st.sidebar.selectbox("区名", ward) # 区を選択

if w in rough_ward: #w == '中央区':
    # 中央区、文京区、中野区は全世代のデータしかないので、fb = ['全世代']に設定するためallを真に
    all = True
else:
    all = st.sidebar.checkbox('全世代の総和で可視化') # 全世代で見る場合のチェックボックス


if all:
    # 全世代チェックボックスを選ぶと、マルチセレクトボックスが表示されない
    fb = ['全世代'] 
else:
    # 世代を複数可選択
    fb = st.sidebar.multiselect('世代', fiveband, ['15~19歳', '20~24歳'])
    st.sidebar.write('世代は複数選べます。')


# 地図の色目を決める
cclr = st.sidebar.radio('地図の色',['赤','青','緑','黒','橙','紫'],horizontal=True)

if fb == []:
    # 世代が一つも選ばれなかったら、警告
    st.warning('少なくとも1つの世代を選んでください。')    
else:
    if w in rough_ward: #w == '中央区':
        # 中央区、文京区、中野区はすでに全世代データはでているのでgroupbyはしないでqoqに代入
        pop = rough_final
    else:
        # 中央区以外は区名で抽出
        pop = final[final['区']==w]
        qoq = pd.DataFrame()

    if fb == ['全世代']:
        gen = '全世代'
        qoq = pop
    else:
        gen = ','.join(fb)
        for g in fb:
            qoq = pd.concat([qoq, pop[pop['世代']==g]])

    #
    # 指定された区で町丁目別に指定年齢で人口を集計
    #
    qoq = qoq.groupby(['区','町丁目名'])['人口'].sum().reset_index()

    #
    # Geoデータ（地図データ）読み込み
    #
    gdf = gpd.read_file(geodir + w + '.geojson')
    gdf = gdf[gdf['HCODE']==8101]

    #
    # Geoデータと人口データを併合
    #
    result = pd.merge(qoq, gdf, left_on=['区','町丁目名'], right_on=['CITY_NAME','S_NAME'])
    result['世代'] = gen

    result = gpd.GeoDataFrame(result)

    #
    # 地図の描画データを生成
    #
    result_map = result.explore(column=result['人口'],
                                cmap=mapcolor[cclr],
                                tooltip=['町丁目名','世代','人口'],
                                tiles=CARTO_TILES,
                                attr=CARTO_ATTR)

    st.subheader(w)
    st.caption(f'データの年: {year}年 ／ 基準日(区発表): {refd.get(w, "不明")} ／ 外国人: {foreign.get(w, "不明")}')

    for f in fb:
        st.write(f)

    #
    # 描画
    #
    st_folium(result_map, width='100%')

    #
    # 表データを生成表示
    #
    ag_res = result.sort_values('KEY_CODE')[['町丁目名','世代','人口']]
    AgGrid.AgGrid(ag_res, fit_columns_on_grid_load=True)
