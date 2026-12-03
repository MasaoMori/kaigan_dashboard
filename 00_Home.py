"""入口(ルーター)。左ペインのメニュー名と並びをここで決める。

ページ本体は home.py と pages/ にある。ファイル名を変えずに表示名だけ日本語にするため
st.navigation を使っている(この場合 pages/ の自動検出は使われない)。
URL は従来どおり(/Election, /Population, /Ward_Population ...)。
"""
import streamlit as st

pg = st.navigation([
    st.Page('home.py', title='ホーム', default=True),
    st.Page('pages/01_Election.py', title='区議会選挙結果', url_path='Election'),
    st.Page('pages/06_Togi.py', title='都議会選挙結果', url_path='Togi'),
    st.Page('pages/02_Population.py', title='人口分布（老齢者・若年者）', url_path='Population'),
    st.Page('pages/03_Ward_Population.py', title='東京23区年代別人口分布', url_path='Ward_Population'),
    st.Page('pages/04_Ward_Households.py', title='東京23区世帯数分布', url_path='Ward_Households'),
    st.Page('pages/05_Vaccine_Infection.py', title='ワクチン接種者・陽性者', url_path='Vaccine_Infection'),
])
pg.run()
