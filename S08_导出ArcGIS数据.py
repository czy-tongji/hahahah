# -*- coding: utf-8 -*-
"""
S08: 导出ArcGIS可用格式
- Shapefile（全部+按主题拆分）
- GeoJSON
- CSV含XY坐标
"""
import pandas as pd
import numpy as np
import os

WORK_DIR = r'C:\Users\17907\Desktop\copilot毕业论文'
os.chdir(WORK_DIR)

df = pd.read_excel('12345_主题分析结果.xlsx')
lng_col = '新的84lng' if '新的84lng' in df.columns else 'F84lng'
lat_col = '新的84lat' if '新的84lat' in df.columns else 'F84lat'

topic_labels = {0: '社区管理', 1: '违建安全', 2: '噪音扰民', 3: '小区门禁', 4: '停车管理', 5: '物业维修', 6: '垃圾环境'}

import geopandas as gpd
from shapely.geometry import Point

os.makedirs('ArcGIS_导出', exist_ok=True)

# 1. 全部数据
print("=== 导出全部数据 ===")
geometry = [Point(xy) for xy in zip(df[lng_col], df[lat_col])]
gdf = gpd.GeoDataFrame(df, geometry=geometry, crs='EPSG:4326')
gdf.to_file('ArcGIS_导出/12345主题分析结果.shp', encoding='utf-8')
gdf.to_file('ArcGIS_导出/12345主题分析结果.geojson', driver='GeoJSON', encoding='utf-8')
print("[OK] Shapefile + GeoJSON")

# 2. 按主题拆分
print("\n=== 按主题拆分导出 ===")
os.makedirs('ArcGIS_导出/分主题', exist_ok=True)
for tid in sorted(df['主主题'].unique()):
    sub = df[df['主主题'] == tid].copy()
    if len(sub) < 5:
        continue
    label = topic_labels.get(tid, f'主题{tid}')
    geo = [Point(xy) for xy in zip(sub[lng_col], sub[lat_col])]
    sgdf = gpd.GeoDataFrame(sub, geometry=geo, crs='EPSG:4326')
    sgdf = sgdf.rename(columns={'问题描述': 'text', '投诉情绪': 'emotion', '主主题': 'topic', '主主题概率': 'prob'})
    sgdf.to_file(f'ArcGIS_导出/分主题/主题{tid}_{label}.shp', encoding='utf-8')
    print(f"  主题{tid} {label}: {len(sub)}条")

# 3. CSV含坐标
print("\n=== 导出CSV（ArcGIS添加XY数据用）===")
export_cols = ['问题描述', '主主题', '主主题概率', '投诉情绪', '案件大类', '案件小类', '时间', lng_col, lat_col]
for extra in ['情绪类型_新', '情绪类型']:
    if extra in df.columns and extra not in export_cols:
        export_cols.append(extra)
df_out = df[[c for c in export_cols if c in df.columns]].copy()
col_map = {'问题描述': 'text', '主主题': 'topic', '主主题概率': 'prob', '投诉情绪': 'emotion',
           '情绪类型_新': 'emotion_type', '情绪类型': 'emotion_type_old', '案件大类': 'category', '案件小类': 'subcat', '时间': 'year'}
df_out = df_out.rename(columns={k: v for k, v in col_map.items() if k in df_out.columns})
df_out.to_csv('ArcGIS_导出/12345_XY数据.csv', index=False, encoding='utf-8-sig')
print("[OK] CSV已导出")
print("  在ArcGIS中: 添加数据 -> 添加XY数据 -> X=lng, Y=lat")

print("\n[OK] S08 导出完成！")
