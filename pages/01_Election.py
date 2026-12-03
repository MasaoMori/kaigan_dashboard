#! /usr/bin/env python3

import streamlit as st
import pandas as pd
import plotly.express as px
import st_aggrid as AgGrid
import os
import pathlib

cpath = os.getcwd()
ppath = str(pathlib.Path(cpath))

#####
parties = pd.read_csv(ppath + '/data/parties.csv')
tkcode = pd.read_csv(ppath + '/data/tkcode.csv')
summary = pd.read_csv(ppath + '/data/summary.csv')
data = pd.read_csv(ppath + '/data/election.csv',
                   dtype={'得票数': float,
                          '得票率%': float,
                          '年': str})
#####

st.set_page_config(layout="wide")

# 党派の略称が無い行は「諸派」にまとめる
data['略称党名'] = data['略称党名'].fillna('諸派')

# 党派の並び順(党順序)。表・凡例・積み上げの順に使う
party_order = (parties.groupby('略称党名')['党順序'].min().sort_values().index.tolist())
for p in data['略称党名'].unique():
    if p not in party_order:
        party_order.append(p)

# 党派の色(同じ党は全ページで同じ色)。ここに無い党は plotly の標準色
party_color = {
    '自民': '#d6336c', '立憲': '#1c7ed6', '民主': '#4dabf7', '維新': '#2f9e44',
    '公明': '#f08c00', '共産': '#e03131', '国民': '#fcc419', 'れいわ': '#e64980',
    '社民': '#74c0fc', 'NHK': '#868e96', '参政': '#ff922b', '無所属': '#adb5bd',
    '諸派': '#ced4da',
}

#### サイドバーでパラメータを決める
wardlist = list(tkcode[(131000 < tkcode['自治体コード']) & (tkcode['自治体コード'] < 132000)]['区名'])
wardlist = [x.replace('区', '') for x in wardlist]

wardname = st.sidebar.selectbox("対象区名", wardlist)

d_ward = data[data['区名'] == wardname]
sum_tmp = summary[summary['区名'] == wardname]

st.title(wardname + '区')

if d_ward.empty:
    st.info('この区の選挙結果データはまだありません。')
    st.stop()

yearlist = sorted(d_ward['年'].unique(), reverse=True)   # 新しい順
year = yearlist[0]

if wardname == '葛飾' and '2025' in yearlist:
    st.warning('2025年(11月執行)は、区選管の確定PDFの得票順で上位40人を当選としています(当選人名簿は未確認)。'
               '選挙の効力に関する異議申出の決定結果は未確認で、当落が変わる可能性があります。'
               '氏名は届出表記(ひらがな混じり)で、年齢・性別・新旧・肩書きはありません。')


def aggregate_party(df):
    """区×年×党派で、議席数・候補者数・得票数・得票率%(党の得票÷全候補者の得票)を集計する。"""
    total = df.groupby(['区名', '年'])['得票数'].sum().rename('総得票数')
    g = (df.groupby(['区名', '年', '略称党名'])
           .agg(議席数=('当落', lambda s: int((s == '当').sum())),
                候補者数=('氏名', 'count'),
                得票数=('得票数', 'sum'))
           .reset_index())
    g = g.merge(total.reset_index(), on=['区名', '年'])
    g['得票率%'] = (g['得票数'] / g['総得票数'] * 100).round(2)
    g['党順'] = g['略称党名'].map({p: i for i, p in enumerate(party_order)})
    return g.sort_values(['区名', '年', '党順']).drop(columns='党順')


tab_cand, tab_party, tab_all = st.tabs(['候補者別', '政党別', '全23区の比較'])

# ------------------------------------------------------------------
# ① 候補者別
# ------------------------------------------------------------------
with tab_cand:
    st.subheader('選挙概要')
    show_summary = sum_tmp[['年', '区名', '定数', '候補者数', '有権者数', '投票率%', '投票者数']]
    AgGrid.AgGrid(show_summary, fit_columns_on_grid_load=True, height=120, key='summary_grid')

    c1, c2, c3 = st.columns(3)
    obj_value = c1.radio('実数か割合を選んでください', ('得票数', '得票率%'), horizontal=True, key='cand_obj')
    with_loser = c2.checkbox('落選者も含める', value=False, key='cand_loser')
    plist = [p for p in party_order if p in set(d_ward['略称党名'])]
    sel_party = c3.multiselect('党派で絞り込み(未選択は全党派)', plist, key='cand_party')

    pivot_columns = ['年', '区名', '氏名', '得票数', '得票率%', '略称党名', '当落', '自治体コード']
    m = d_ward if with_loser else d_ward[d_ward['当落'] == '当']
    if sel_party:
        m = m[m['略称党名'].isin(sel_party)]
    m = m.loc[:, pivot_columns]

    # 同じ年に同姓同名がいると pivot が失敗するので、党派つきの表示名にする
    dup = m.duplicated(['年', '氏名'], keep=False)
    m = m.assign(氏名=m['氏名'].where(~dup, m['氏名'] + '(' + m['略称党名'] + ')'))

    # 凡例の出現順序を決める(最新の選挙結果の降順)
    sorted_candidate = list(m[m['年'] == year].sort_values(obj_value, ascending=False)['氏名'])
    # 最新の選挙に出ていない人は後ろに
    sorted_candidate += [x for x in m['氏名'].unique() if x not in sorted_candidate]

    fig = px.line(
        m.sort_values('年'),
        x='年',
        y=obj_value,
        text=obj_value,
        color='氏名',
        category_orders={'氏名': sorted_candidate, '年': sorted(yearlist)},
        markers=True,
        height=1200,
    )

    mm = (m.pivot_table(index='氏名', columns='年', values=obj_value)
           .reindex(sorted_candidate)
           .reset_index())
    pt = m.drop_duplicates('氏名').set_index('氏名')['略称党名']
    mm.insert(1, '党派', mm['氏名'].map(pt))
    if year in mm.columns:
        mm = mm.sort_values(year, ascending=False, na_position='last')

    st.subheader(obj_value + 'グラフ')
    st.write("凡例は最新の選挙結果を降順に並べています。既定では当選者のみです。凡例の候補者名をダブルクリックすると、グラフ全体が消え、その候補者だけを表示できます。その状態で、他の候補者をシングルクリックすると、その候補者のグラフが出現します。")
    st.plotly_chart(fig, use_container_width=True)

    st.subheader(obj_value + '表')
    st.write("最新の選挙結果を降順に並べています。ヘッダの年をクリックすると、その年のデータで並び替えられます。空欄は実績がないことを意味します。")
    AgGrid.AgGrid(mm, fit_columns_on_grid_load=True, height=600, key='cand_grid')

# ------------------------------------------------------------------
# ② 政党別
# ------------------------------------------------------------------
with tab_party:
    pa = aggregate_party(d_ward)
    metric = st.radio('指標', ('議席数', '得票率%', '得票数', '候補者数'), horizontal=True, key='party_metric')

    st.subheader(f'政党別の{metric}の推移')
    if metric == '議席数':
        fig_p = px.bar(pa, x='年', y='議席数', color='略称党名',
                       category_orders={'略称党名': party_order, '年': sorted(yearlist)},
                       color_discrete_map=party_color, text='議席数', height=500)
        fig_p.update_layout(barmode='stack')
        fig_p.update_traces(textposition='inside')
    else:
        fig_p = px.line(pa, x='年', y=metric, color='略称党名', markers=True,
                        category_orders={'略称党名': party_order, '年': sorted(yearlist)},
                        color_discrete_map=party_color, height=500)
    st.plotly_chart(fig_p, use_container_width=True)

    st.subheader(f'政党別の{metric}表')
    st.write('得票率は、各党の候補者の得票数合計 ÷ 全候補者の得票数合計です(無効票・白票は含みません)。'
             '党名の変遷(例: 民主→立憲)は統合していません。')
    tbl = (pa.pivot_table(index='略称党名', columns='年', values=metric)
             .reindex([p for p in party_order if p in set(pa['略称党名'])])
             .reset_index())
    AgGrid.AgGrid(tbl, fit_columns_on_grid_load=True, height=420, key='party_grid')

# ------------------------------------------------------------------
# ③ 全23区の比較(各区の最新の選挙)
# ------------------------------------------------------------------
with tab_all:
    st.subheader('各区の最新の選挙結果(政党別)')
    allp = aggregate_party(data)
    latest = allp[allp['年'] == allp.groupby('区名')['年'].transform('max')]
    metric_all = st.radio('指標', ('議席数', '得票率%', '得票数', '候補者数'), horizontal=True, key='all_metric')
    wide = latest.pivot_table(index='区名', columns='略称党名', values=metric_all, fill_value=0)
    wide = wide[[p for p in party_order if p in wide.columns]]
    yr = latest.groupby('区名')['年'].first().rename('選挙年')
    wide = wide.join(yr).reset_index()
    # 区の並びは標準の並び(都の団体コード順)
    order = {w: i for i, w in enumerate(wardlist)}
    wide = wide.sort_values('区名', key=lambda s: s.map(order))
    st.write('区ごとに最新の選挙年が異なります(「選挙年」の列)。')
    AgGrid.AgGrid(wide, fit_columns_on_grid_load=True, height=800, key='all_grid')

    if metric_all in ('議席数', '得票率%'):
        long = latest.copy()
        long['区名'] = pd.Categorical(long['区名'], categories=[w for w in wardlist if w in set(long['区名'])], ordered=True)
        fig_a = px.bar(long.sort_values('区名'), x='区名', y=metric_all, color='略称党名',
                       category_orders={'略称党名': party_order},
                       color_discrete_map=party_color, height=500)
        st.plotly_chart(fig_a, use_container_width=True)
