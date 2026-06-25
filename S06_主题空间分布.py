# -*- coding: utf-8 -*-
"""
S06: 主题空间分布分析
- 各主题散点分布图
- 各主题核密度图
- DBSCAN空间聚类（识别高发聚集区）
- 叠加用户已有格网做空间统计
"""
import pandas as pd
import numpy as np
import os, warnings
warnings.filterwarnings('ignore')

WORK_DIR = r'C:\Users\17907\Desktop\copilot毕业论文'
os.chdir(WORK_DIR)

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
plt.rcParams['font.sans-serif'] = ['SimSun', 'SimHei', 'Microsoft YaHei']
plt.rcParams['axes.unicode_minus'] = False
from sklearn.cluster import DBSCAN
from scipy.stats import gaussian_kde

# ========== 1. 读取数据 ==========
print("=" * 60)
print("读取数据...")
print("=" * 60)
df = pd.read_excel('12345_主题分析结果.xlsx')
print(f"读取文档数: {len(df)}")
best_k = df['主主题'].nunique()
print(f"主题数: {best_k}")

# 使用坐标列
lng_col = '新的84lng' if '新的84lng' in df.columns else 'F84lng'
lat_col = '新的84lat' if '新的84lat' in df.columns else 'F84lat'
print(f"使用坐标列: {lng_col}, {lat_col}")

topic_ids = sorted(df['主主题'].unique())

# 主题标签
topic_labels = {
    0: '社区管理', 1: '违建安全', 2: '噪音扰民',
    3: '小区门禁', 4: '停车管理', 5: '物业维修', 6: '垃圾环境'
}

# ========== 2. 各主题空间散点图（使用主题名） ==========
print("\n=== 各主题空间散点图 ===")
fig, ax = plt.subplots(figsize=(14, 10))
colors = plt.cm.tab10(np.linspace(0, 1, best_k))

for tid, color in zip(topic_ids, colors):
    subset = df[df['主主题'] == tid]
    label = topic_labels.get(tid, f'主题{tid}')
    ax.scatter(subset[lng_col], subset[lat_col], s=8, c=[color],
               label=f'{label}({len(subset)})', alpha=0.6)

ax.set_xlabel('经度', fontsize=12)
ax.set_ylabel('纬度', fontsize=12)
ax.set_title('各主题投诉空间分布散点图', fontsize=14)
ax.legend(loc='upper right', markerscale=2, fontsize=8)
ax.set_aspect('equal')
plt.tight_layout()
plt.savefig('可视化_主题空间散点图.png', dpi=200, bbox_inches='tight')
plt.close()
print("[OK] 散点图已保存")

# ========== 3. 各主题核密度图（统一边界+底图） ==========
print("\n=== 各主题核密度图（统一范围+底图）===")

# 计算所有数据的统一边界
lng_margin = (df[lng_col].max() - df[lng_col].min()) * 0.1
lat_margin = (df[lat_col].max() - df[lat_col].min()) * 0.1
lng_min_all = df[lng_col].min() - lng_margin
lng_max_all = df[lng_col].max() + lng_margin
lat_min_all = df[lat_col].min() - lat_margin
lat_max_all = df[lat_col].max() + lat_margin

# 统一网格
xi_uniform = np.linspace(lng_min_all, lng_max_all, 100)
yi_uniform = np.linspace(lat_min_all, lat_max_all, 100)
XI, YI = np.meshgrid(xi_uniform, yi_uniform)

# 获取底图
import contextily as ctx

rows = int(np.ceil(best_k / 4))
fig, axes = plt.subplots(rows, 4, figsize=(20, 5 * rows))
axes = axes.flatten()

for tid in topic_ids:
    ax = axes[tid]
    subset = df[df['主主题'] == tid]
    label = topic_labels.get(tid, f'主题{tid}')
    
    # Step 1: 先设置边界，再添加底图（底图会覆盖坐标轴）
    ax.set_xlim(lng_min_all, lng_max_all)
    ax.set_ylim(lat_min_all, lat_max_all)
    
    # Step 2: 添加底图（高德地图，国内可访问）
    basemap_added = False
    gaode_url = 'https://webrd01.is.autonavi.com/appmaptile?lang=zh_cn&size=1&scale=1&style=8&x={x}&y={y}&z={z}'
    for src_url in [gaode_url]:
        try:
            ctx.add_basemap(ax, crs='EPSG:4326', url=src_url, alpha=0.6, attribution='')
            basemap_added = True
            break
        except:
            continue
    
    if not basemap_added:
        ax.set_facecolor('#f0f0f0')
        ax.grid(True, linestyle=':', alpha=0.3, color='#999999')
    else:
        # 移除contextily自动添加的版权文字
        for txt in ax.texts:
            txt.set_visible(False)
    
    # Step 3: 恢复边界（add_basemap有时会改变边界）
    ax.set_xlim(lng_min_all, lng_max_all)
    ax.set_ylim(lat_min_all, lat_max_all)
    
    # Step 4: 在底图之上画KDE
    if len(subset) > 10:
        x = subset[lng_col].values
        y = subset[lat_col].values
        
        try:
            xy = np.vstack([x, y])
            kde = gaussian_kde(xy)
            zi = kde(np.vstack([XI.flatten(), YI.flatten()])).reshape(XI.shape)
            
            ax.contourf(XI, YI, zi, levels=10, cmap='Reds', alpha=0.5)
            ax.scatter(x, y, s=3, c='darkred', alpha=0.15)
        except:
            ax.scatter(x, y, s=3, c='red', alpha=0.3)
    else:
        ax.scatter(subset[lng_col], subset[lat_col], s=5, c='red', alpha=0.5)
    
    ax.set_title(f'{label} (n={len(subset)})', fontsize=12)
    ax.set_aspect('equal')
    ax.tick_params(labelsize=7)
    ax.set_xlabel('经度', fontsize=8)
    ax.set_ylabel('纬度', fontsize=8)

for i in range(best_k, len(axes)):
    axes[i].set_visible(False)
plt.suptitle('各主题投诉核密度分布', fontsize=16, y=1.02)
plt.tight_layout()
plt.savefig('可视化_各主题核密度图.png', dpi=200, bbox_inches='tight')
plt.close()
print("[OK] 核密度图已保存（统一边界+底图）")

# ========== 4. DBSCAN空间聚类 ==========
print("\n=== DBSCAN空间聚类（识别各主题高发区域）===")
mean_lat = df[lat_col].mean()
lat_scale = 111000
lng_scale = 111000 * np.cos(np.radians(mean_lat))

dbscan_results = []
for tid in topic_ids:
    subset = df[df['主主题'] == tid]
    if len(subset) < 10:
        continue
    
    coords = subset[[lng_col, lat_col]].values
    coords_scaled = coords * [lng_scale, lat_scale]
    
    clustering = DBSCAN(eps=100, min_samples=5).fit(coords_scaled)
    n_clusters = len(set(clustering.labels_)) - (1 if -1 in clustering.labels_ else 0)
    n_noise = list(clustering.labels_).count(-1)
    
    cluster_stats = []
    for label in set(clustering.labels_):
        if label == -1:
            continue
        mask = clustering.labels_ == label
        center_lng = coords[mask, 0].mean()
        center_lat = coords[mask, 1].mean()
        cluster_stats.append({
            '主题': tid,
            '主题名': topic_labels.get(tid, f'主题{tid}'),
            '簇编号': label,
            '点数': mask.sum(),
            '中心经度': round(center_lng, 6),
            '中心纬度': round(center_lat, 6)
        })
    
    dbscan_results.extend(cluster_stats)
    print(f"  {topic_labels.get(tid, f'主题{tid}'):6s}: {n_clusters}个热点簇 + {n_noise}个离散点")
    for cs in cluster_stats[:3]:
        print(f"    簇{cs['簇编号']}: {cs['点数']}条, ({cs['中心经度']:.4f}, {cs['中心纬度']:.4f})")

if dbscan_results:
    dbscan_df = pd.DataFrame(dbscan_results)
    dbscan_df.to_excel('主题_DBSCAN热点簇.xlsx', index=False)
    print(f"[OK] DBSCAN结果已保存: {len(dbscan_results)}个热点簇")

# ========== 5. 叠加用户格网 ==========
print("\n" + "=" * 60)
print("叠加用户格网做空间统计")
print("=" * 60)

gdb_path = r'C:\Users\17907\Documents\ArcGIS\Projects\MyProject1\MyProject1.gdb'
grid_name = 'T_100m社交媒体合并0604__栅格'

try:
    import geopandas as gpd
    from shapely.geometry import Point
    
    grid = gpd.read_file(gdb_path, layer=grid_name)
    print(f"格网读取成功: {len(grid)}个格网, CRS={grid.crs}")
    
    # 将投诉点转为GeoDataFrame
    geometry = [Point(xy) for xy in zip(df[lng_col], df[lat_col])]
    gdf_points = gpd.GeoDataFrame(df, geometry=geometry, crs='EPSG:4326')
    
    # 统一投影（格网是32651，点是4326）
    if str(grid.crs) != 'EPSG:4326':
        gdf_points_proj = gdf_points.to_crs(grid.crs)
    else:
        gdf_points_proj = gdf_points
    
    # 每个点做50m缓冲区，再与格网叠加
    print("正在生成50m缓冲区并叠加格网...")
    gdf_buffered = gdf_points_proj.copy()
    gdf_buffered['geometry'] = gdf_points_proj.buffer(50)  # 50m缓冲区
    gdf_buffered['point_id'] = range(len(gdf_buffered))
    
    # 空间关联：缓冲区与格网相交
    joined = gpd.sjoin(gdf_buffered, grid, how='left', predicate='intersects')
    
    # 去重：同一点可能关联多个格网，每个点-格网对只计一次
    joined = joined.drop_duplicates(subset=['point_id', 'SOURCE_ID'])
    
    matched = joined['SOURCE_ID'].notna().sum()
    print(f"匹配到格网的投诉点: {matched}/{len(df)} ({matched/len(df)*100:.1f}%)")
    
    # 统计每个格网的投诉情况
    grid_stats = joined.groupby('SOURCE_ID').agg(
        投诉总数=('主主题', 'count'),
        平均情绪=('投诉情绪', 'mean'),
        噪音扰民=('主主题', lambda x: (x == 2).sum()),
        垃圾环境=('主主题', lambda x: (x == 6).sum()),
        停车管理=('主主题', lambda x: (x == 4).sum()),
        违建安全=('主主题', lambda x: (x == 1).sum()),
        物业维修=('主主题', lambda x: (x == 5).sum()),
        社区管理=('主主题', lambda x: (x == 0).sum()),
        小区门禁=('主主题', lambda x: (x == 3).sum()),
    ).reset_index().fillna(0)
    
    # 找出主导主题
    topic_cols = ['噪音扰民', '垃圾环境', '停车管理', '违建安全', '物业维修', '社区管理', '小区门禁']
    grid_stats['主导主题'] = grid_stats[topic_cols].idxmax(axis=1)
    grid_stats['主导主题占比'] = grid_stats[topic_cols].max(axis=1) / grid_stats['投诉总数']
    
    # 标记高投诉网格（前20%）
    threshold = grid_stats['投诉总数'].quantile(0.8)
    grid_stats['高投诉网格'] = grid_stats['投诉总数'] >= threshold
    
    # 标记低情绪网格（后20%）
    emotion_threshold = grid_stats['平均情绪'].quantile(0.2)
    grid_stats['低情绪网格'] = grid_stats['平均情绪'] <= emotion_threshold
    
    # 热点格网
    grid_stats['热点类型'] = '普通'
    grid_stats.loc[grid_stats['高投诉网格'] & grid_stats['低情绪网格'], '热点类型'] = '高投诉-低情绪'
    grid_stats.loc[grid_stats['高投诉网格'] & ~grid_stats['低情绪网格'], '热点类型'] = '高投诉-高情绪'
    
    print(f"\n格网统计完成:")
    print(f"  有投诉的格网: {(grid_stats['投诉总数'] > 0).sum()} / {len(grid_stats)}")
    print(f"  平均每格网投诉: {grid_stats['投诉总数'].mean():.1f}")
    print(f"  高投诉-低情绪热点格网: {(grid_stats['热点类型'] == '高投诉-低情绪').sum()}")
    
    grid_stats.to_excel('主题_空间格网分析.xlsx', index=False)
    print("[OK] 格网分析结果已保存")
    
    # 可视化：格网热力图
    # 合并格网几何和统计结果
    grid_merged = grid.merge(grid_stats, on='SOURCE_ID', how='left')
    grid_merged = grid_merged.fillna(0)
    
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(18, 7))
    
    # 左图：投诉数量
    grid_merged.plot(column='投诉总数', cmap='Reds', ax=ax1,
                     legend=True, edgecolor='gray', linewidth=0.3,
                     legend_kwds={'label': '投诉数量'})
    ax1.set_title('格网投诉数量分布', fontsize=14)
    ax1.set_aspect('equal')
    
    # 右图：平均情绪
    grid_merged.plot(column='平均情绪', cmap='RdYlBu_r', ax=ax2,
                     legend=True, edgecolor='gray', linewidth=0.3,
                     legend_kwds={'label': '平均情绪值'})
    # 标记热点
    hotspots = grid_merged[grid_merged['热点类型'] == '高投诉-低情绪']
    if len(hotspots) > 0:
        hotspots.boundary.plot(ax=ax2, color='red', linewidth=2)
    ax2.set_title('格网平均情绪分布 (红=高投诉-低情绪)', fontsize=14)
    ax2.set_aspect('equal')
    
    plt.tight_layout()
    plt.savefig('可视化_空间格网热力图.png', dpi=200, bbox_inches='tight')
    plt.close()
    print("[OK] 格网热力图已保存")
    
except Exception as e:
    print(f"格网处理失败: {e}")
    print("跳过格网分析，继续其他步骤")

# ========== 6. 网页版核密度图（Folium HeatMap） ==========
print("\n" + "=" * 60)
print("生成网页版核密度图（Folium HeatMap）")
print("=" * 60)
try:
    import folium
    from folium.plugins import HeatMap
    from scipy.stats import gaussian_kde
    
    os.makedirs('可视化_核密度网页', exist_ok=True)
    
    # 高德卫星底图（用于folium）
    gaode_tile = folium.TileLayer(
        tiles='https://webrd01.is.autonavi.com/appmaptile?lang=zh_cn&size=1&scale=1&style=8&x={x}&y={y}&z={z}',
        attr='高德地图',
        name='高德底图',
        control=False
    )
    
    center_lat, center_lng = df[lat_col].mean(), df[lng_col].mean()
    
    # 为每个主题生成独立HTML
    html_pages = []
    for tid in topic_ids:
        subset = df[df['主主题'] == tid]
        label = topic_labels.get(tid, f'主题{tid}')
        
        m = folium.Map(location=[center_lat, center_lng], zoom_start=14, control_scale=True)
        gaode_tile.add_to(m)
        
        # 添加核密度热力
        if len(subset) > 10:
            heat_data = [[r[lat_col], r[lng_col]] for _, r in subset.iterrows()]
            HeatMap(heat_data, radius=20, blur=15, max_zoom=15, 
                    gradient={0.2: 'blue', 0.4: 'lime', 0.6: 'yellow', 0.8: 'orange', 1: 'red'}
            ).add_to(m)
        
        # 添加散点
        fg = folium.FeatureGroup(name='投诉点', show=False)
        for _, r in subset.iterrows():
            folium.CircleMarker(
                location=[r[lat_col], r[lng_col]], radius=3,
                color='darkred', fill=True, fillOpacity=0.3
            ).add_to(fg)
        fg.add_to(m)
        
        folium.LayerControl().add_to(m)
        
        fname = f'可视化_核密度网页/{label}.html'
        m.save(fname)
        html_pages.append((label, f'{label}.html'))
        print(f"  {label}: {fname}")
    
    # 生成索引页
    index_html = '''<!DOCTYPE html><html><head><meta charset="utf-8">
    <title>各主题投诉核密度分布</title>
    <style>
        body { font-family: sans-serif; margin: 20px; background: #f5f5f5; }
        h1 { text-align: center; color: #333; }
        .grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(500px, 1fr)); gap: 15px; }
        .card { background: white; border-radius: 8px; box-shadow: 0 2px 8px rgba(0,0,0,0.1); overflow: hidden; }
        .card iframe { width: 100%; height: 450px; border: none; }
        .card h3 { margin: 10px; color: #555; font-size: 14px; }
    </style></head><body>
    <h1>各主题投诉核密度分布</h1>
    <div class="grid">\n'''
    
    for label, fname in html_pages:
        index_html += f'    <div class="card"><iframe src="{fname}"></iframe><h3>{label}</h3></div>\n'
    
    index_html += '''    </div></body></html>'''
    
    with open('可视化_核密度网页/index.html', 'w', encoding='utf-8') as f:
        f.write(index_html)
    print(f"[OK] 核密度网页已生成: 可视化_核密度网页/index.html")
    
except Exception as e:
    print(f"网页生成失败: {e}")

print("\n" + "=" * 60)
print("[OK] S06 主题空间分布分析完成！")
print("=" * 60)
