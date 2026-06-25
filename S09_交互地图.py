# -*- coding: utf-8 -*-
"""
S09: Folium交互式主题地图
- 各主题散点图层（可开关）
- 各主题HeatMap热力图（可开关）
- 点击弹出投诉文本+情绪
"""
import pandas as pd
import numpy as np
import os, warnings
warnings.filterwarnings('ignore')

WORK_DIR = r'C:\Users\17907\Desktop\copilot毕业论文'
os.chdir(WORK_DIR)

df = pd.read_excel('12345_主题分析结果.xlsx')
lng_col = '新的84lng' if '新的84lng' in df.columns else 'F84lng'
lat_col = '新的84lat' if '新的84lat' in df.columns else 'F84lat'

topic_labels = {0: '社区管理', 1: '违建安全', 2: '噪音扰民', 3: '小区门禁', 4: '停车管理', 5: '物业维修', 6: '垃圾环境'}
topic_ids = sorted(df['主主题'].unique())

import folium
from folium.plugins import HeatMap

m = folium.Map(location=[df[lat_col].mean(), df[lng_col].mean()],
               zoom_start=14, tiles='CartoDB positron', control_scale=True)

colors_list = ['#e6194b', '#3cb44b', '#ffe119', '#4363d8', '#f58231', '#911eb4', '#42d4f4']
tcolors = {tid: colors_list[i % len(colors_list)] for i, tid in enumerate(topic_ids)}

# 散点图层
print("添加散点图层...")
for tid in topic_ids:
    sub = df[df['主主题'] == tid]
    label = topic_labels.get(tid, f'主题{tid}')
    fg = folium.FeatureGroup(name=f"{label} 散点", show=False)
    for _, r in sub.iterrows():
        emoji = "😡" if r['投诉情绪'] <= -2 else "😟" if r['投诉情绪'] == -1 else "😐"
        popup = folium.Popup(f"""
        <div style="font-family:sans-serif;width:250px">
            <b>{label}</b> {emoji} 情绪{r['投诉情绪']}<br>
            <hr style="margin:4px 0">
            <span style="font-size:11px;color:#666">{str(r['问题描述'])[:200]}</span><br>
            <span style="font-size:10px;color:#999">概率: {r['主主题概率']:.1%}</span>
        </div>""", max_width=300)
        folium.CircleMarker(location=[r[lat_col], r[lng_col]], radius=4,
            color=tcolors[tid], fill=True, fillColor=tcolors[tid],
            fillOpacity=0.7, popup=popup, weight=1).add_to(fg)
    fg.add_to(m)

# HeatMap图层（KDE平滑效果，原配色）
print("添加热力图图层...")
for tid in topic_ids:
    sub = df[df['主主题'] == tid]
    if len(sub) < 10:
        continue
    label = topic_labels.get(tid, f'主题{tid}')
    heat_data = [[r[lat_col], r[lng_col]] for _, r in sub.iterrows()]
    fg_heat = folium.FeatureGroup(name=f"{label} 热力图", show=False)
    HeatMap(heat_data, radius=35, blur=30, max_zoom=13).add_to(fg_heat)
    fg_heat.add_to(m)

# 全量热力图（KDE平滑效果，原配色）
print("添加全量热力图...")
all_heat = [[r[lat_col], r[lng_col]] for _, r in df.iterrows()]
fg_all = folium.FeatureGroup(name="全部投诉 热力图", show=True)
HeatMap(all_heat, radius=35, blur=30, max_zoom=13).add_to(fg_all)
fg_all.add_to(m)

folium.LayerControl().add_to(m)
m.save('可视化_投诉主题交互地图.html')
print("[OK] 交互地图已保存: 可视化_投诉主题交互地图.html")
