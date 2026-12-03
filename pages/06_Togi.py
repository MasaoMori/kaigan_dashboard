#! /usr/bin/env python3
"""東京都議会議員選挙の結果(2017・2021・2025年)。

データ: 東京都選挙管理委員会「候補者別得票数(全候補)」の帳票を整形したもの
(data/togi_candidates.csv, togi_summary.csv)。当落は得票順で定数まで「当」とし、
公式の「党派別当選人数」と照合済み。2021年の小平市は無投票(得票数なし)。
"""
import os
import pandas as pd
import plotly.express as px
import st_aggrid as AgGrid
import streamlit as st

st.set_page_config(layout="wide")

cpath = os.getcwd()
cand = pd.read_csv(cpath + '/data/togi_candidates.csv', dtype={'年': str})
summ = pd.read_csv(cpath + '/data/togi_summary.csv', dtype={'年': str})

party_order = (cand.groupby('略称党名')['党順序'].min().sort_values().index.tolist())
party_color = {
    '自民': '#d6336c', '都民ファ': '#12b886', '公明': '#f08c00', '共産': '#e03131',
    '立憲': '#1c7ed6', '民進': '#4dabf7', '維新': '#2f9e44', '国民': '#fcc419',
    'れいわ': '#e64980', '社民': '#74c0fc', '参政': '#ff922b', '保守': '#7950f2',
    '生活者NW': '#a9e34b', '再生の道': '#845ef7', '無所属': '#adb5bd', '諸派': '#ced4da',
}

# 選挙区の並び: 区部 → 市部(単独) → 市郡部・島部(帳票の並び)
distlist = list(summ[summ['年'] == summ['年'].max()]['選挙区'])

st.title('東京都議会議員選挙')
st.caption('出典: 東京都選挙管理委員会 都議会議員選挙 投開票結果(2017年7月2日・2021年7月4日・2025年6月22日執行)。'
           '補欠選挙は含みません。')

dist = st.sidebar.selectbox('選挙区', distlist)
d = cand[cand['選挙区'] == dist]
s = summ[summ['選挙区'] == dist]
yearlist = sorted(d['年'].unique(), reverse=True)
latest = yearlist[0]


def aggregate_party(df):
    """選挙区×年×党派の 議席数・候補者数・得票数・得票率%(党の得票÷全候補者の得票)。"""
    tot = df.groupby(['選挙区', '年'])['得票数'].sum().rename('総得票数').reset_index()
    g = (df.groupby(['選挙区', '年', '略称党名'])
           .agg(議席数=('当落', lambda x: int((x == '当').sum())), 候補者数=('氏名', 'count'),
                得票数=('得票数', 'sum'))
           .reset_index().merge(tot, on=['選挙区', '年']))
    g['得票率%'] = (g['得票数'] / g['総得票数'] * 100).round(2)
    g['党順'] = g['略称党名'].map({p: i for i, p in enumerate(party_order)})
    return g.sort_values(['選挙区', '年', '党順']).drop(columns=['党順', '総得票数'])


tab_cand, tab_party, tab_all = st.tabs(['候補者別', '政党別', '全選挙区の比較'])

# ① 候補者別
with tab_cand:
    st.subheader(f'{dist}選挙区の選挙概要' if dist.endswith(('区', '市')) else f'{dist}の選挙概要')
    AgGrid.AgGrid(s[['年', '選挙区', '定数', '候補者数', '合計得票数', '法定得票数', '無投票']],
                  fit_columns_on_grid_load=True, height=150, key='togi_sum')
    if s['無投票'].any():
        st.info('無投票の年は、得票数がありません(候補者が定数と同数で、全員が当選)。')

    y = st.selectbox('年', yearlist, key='togi_year')
    show = d[d['年'] == y].sort_values(['当落', '得票数'], ascending=[False, False], na_position='last')
    show = show[['当落', '氏名', '略称党名', '党派', '得票数', '得票率%']]
    st.subheader(f'{y}年 候補者別得票')
    AgGrid.AgGrid(show, fit_columns_on_grid_load=True, height=420, key='togi_cand')

    obj = st.radio('グラフの指標', ('得票数', '得票率%'), horizontal=True, key='togi_obj')
    w = d[(d['当落'] == '当') & d['得票数'].notna()]
    if w['年'].nunique() >= 1 and not w.empty:
        fig = px.bar(w.sort_values(['年', obj], ascending=[True, False]), x='氏名', y=obj, color='略称党名',
                     facet_col='年', category_orders={'略称党名': party_order, '年': sorted(yearlist)},
                     color_discrete_map=party_color, height=450)
        fig.update_xaxes(matches=None, showticklabels=True)
        st.subheader(f'当選者の{obj}')
        st.plotly_chart(fig, use_container_width=True)

# ② 政党別
with tab_party:
    pa = aggregate_party(d)
    metric = st.radio('指標', ('議席数', '得票率%', '得票数', '候補者数'), horizontal=True, key='togi_pm')
    st.subheader(f'{dist}: 政党別の{metric}')
    if metric == '議席数':
        fig_p = px.bar(pa, x='年', y='議席数', color='略称党名', text='議席数',
                       category_orders={'略称党名': party_order, '年': sorted(yearlist)},
                       color_discrete_map=party_color, height=450)
    else:
        fig_p = px.line(pa, x='年', y=metric, color='略称党名', markers=True,
                        category_orders={'略称党名': party_order, '年': sorted(yearlist)},
                        color_discrete_map=party_color, height=450)
    st.plotly_chart(fig_p, use_container_width=True)
    tbl = (pa.pivot_table(index='略称党名', columns='年', values=metric)
             .reindex([p for p in party_order if p in set(pa['略称党名'])]).reset_index())
    st.write('得票率は、各党の候補者の得票数合計 ÷ 全候補者の得票数合計です。党名の変遷(民進→立憲など)は統合していません。')
    AgGrid.AgGrid(tbl, fit_columns_on_grid_load=True, height=380, key='togi_party')

# ③ 全選挙区の比較
with tab_all:
    ya = st.selectbox('年', sorted(cand['年'].unique(), reverse=True), key='togi_all_year')
    ma = st.radio('指標', ('議席数', '得票率%', '得票数', '候補者数'), horizontal=True, key='togi_am')
    allp = aggregate_party(cand[cand['年'] == ya])
    wide = allp.pivot_table(index='選挙区', columns='略称党名', values=ma, fill_value=0)
    wide = wide[[p for p in party_order if p in wide.columns]]
    wide = wide.reindex([x for x in distlist if x in wide.index]).reset_index()
    st.subheader(f'{ya}年 選挙区別・政党別の{ma}')
    AgGrid.AgGrid(wide, fit_columns_on_grid_load=True, height=800, key='togi_all')
    if ma in ('議席数', '得票率%'):
        lg = allp.assign(選挙区=pd.Categorical(allp['選挙区'], categories=distlist, ordered=True)).sort_values('選挙区')
        st.plotly_chart(px.bar(lg, x='選挙区', y=ma, color='略称党名',
                               category_orders={'略称党名': party_order},
                               color_discrete_map=party_color, height=500), use_container_width=True)
    tot = allp.groupby('略称党名')[['議席数', '得票数']].sum().reindex(party_order).dropna(how='all')
    st.subheader(f'{ya}年 都全体の党派別議席')
    st.dataframe(tot.reset_index())
