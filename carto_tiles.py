"""CARTO ベースマップ(タイル)の設定。API キーは次の順に探す。

1. 環境変数 CARTO_API_KEY(Render などのホスティングはこちら)
2. .streamlit/secrets.toml / Streamlit Community Cloud の Secrets の CARTO_API_KEY
キーはコードや Git に書かない。
"""
import os

import streamlit as st

_URL = 'https://basemaps.cartocdn.com/rastertiles/light_all/{z}/{x}/{y}.png'
CARTO_ATTR = ('&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors '
              '&copy; <a href="https://carto.com/attributions">CARTO</a>')


def get_carto_key():
    key = os.environ.get('CARTO_API_KEY', '').strip()
    if key:
        return key
    try:
        return str(st.secrets['CARTO_API_KEY']).strip()
    except (KeyError, FileNotFoundError):   # secrets.toml が無い / キー未設定
        return ''


def carto_tiles():
    """(タイルURL, 出典表示) を返す。キーが無いときは画面に警告を出す(地図の背景は表示されない)。"""
    key = get_carto_key()
    if not key:
        st.warning('CARTO の API キーが未設定のため、地図の背景が表示されません。'
                   '環境変数 CARTO_API_KEY か .streamlit/secrets.toml に設定してください。')
    return _URL + '?key=' + key, CARTO_ATTR
