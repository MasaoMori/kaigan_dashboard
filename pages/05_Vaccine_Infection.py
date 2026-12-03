import os
import pathlib
import pandas as pd
import plotly.express as px
import streamlit as st
import plotly as pl

text="""
### 情報源
#### ワクチン接種者（1〜6回目接種者全て）
+ デジタル庁 ワクチン接種記録システム（VRS）
+ https://info.vrs.digital.go.jp/dashboard/

都道府県によっては接種者のデータがないものがあります。

#### COVID19新規陽性者
+ 厚生労働省 新型コロナウィルス感染症について・オープンデータ
+ https://www.mhlw.go.jp/stf/covid-19/open-data.html

### データの期間について
+ 新規陽性者数は 2023年5月8日まで、接種者数は 2023年5月14日までです。
+ 2023年5月8日の5類移行で全数把握が終わり、デジタル庁のVRSの公表も終了したため、これ以降のデータはありません(2026年12月に確認)。

### ワクチン接種開始時期
+ 第1,2回 2021年 2月17日
+ 第３回 2021年12月 1日
+ 第４回 2022年 5月27日
+ 第５回 2022年10月21日
+ 第６回 2023年 5月11日

接種者の分布と新規陽性者の分布（山のある時期）がほぼ同期していることに注意。ワクチン接種後、しばらくすると免疫力がさがることがあるようだ。
"""

cpath = os.getcwd()
ppath = str(pathlib.Path(cpath))

vc = pd.read_csv(ppath + '/data/vc.csv')
vc['日付']=pd.to_datetime(vc['日付'])

pref = pd.read_csv(ppath + '/data/pref.csv', dtype=str)

vc = vc[(vc['日付']>='2021/4/1')&(vc['日付']<='2023/5/31')]

gtitle =  '接種者と新規陽性者 2021/4 ~ 2023/5'
st.subheader(gtitle)

w = st.sidebar.selectbox('都道府県名',list(pref['都道府県名']))

#cl=['#EF553B','#00CC96','#636EFA',]
cl=['#EF553B','aqua','#636EFA',]

#fig = px.line(vc[vc['都道府県名']==w], x='日付', y='人数', color='カテゴリ',
fig = px.bar(vc[vc['都道府県名']==w], x='日付', y='人数', color='カテゴリ',
              width=1400,height=800, title=w+'の'+gtitle,
              color_discrete_sequence=cl)
fig.update_xaxes(dtick="M1",tickformat="%m\n%Y")
fig.update_yaxes(tickformat=',')
fig.add_annotation(x='2021-12-1', y=0,text="第3回接種開始",showarrow=True, ay=30)
fig.add_annotation(x='2022-5-27', y=0,text="第4回接種開始",showarrow=True, ay=30)
fig.add_annotation(x='2022-9-30', y=0,text="第5回接種開始",showarrow=True, ay=30)
fig.update_layout(legend=dict(yanchor="top",y=0.99,xanchor="left",x=0.8))

st.plotly_chart(fig, use_container_width=True)

st.markdown(text)


