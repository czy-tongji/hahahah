# -*- coding: utf-8 -*-
"""双变量空间自相关：有/无缓冲区对比"""
import pandas as pd, numpy as np, os, warnings, geopandas as gpd, libpysal as ps
from libpysal.weights import Queen
from shapely.geometry import Point
warnings.filterwarnings('ignore')
os.chdir(r'C:\Users\17907\Desktop\copilot毕业论文')

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
plt.rcParams['font.sans-serif'] = ['SimSun', 'SimHei', 'Microsoft YaHei']
plt.rcParams['axes.unicode_minus'] = False

# ===== 读数据 =====
df = pd.read_excel('12345_主题分析结果.xlsx')
lng, lat = '新的84lng', '新的84lat'
gdb = r'C:\Users\17907\Documents\ArcGIS\Projects\MyProject1\MyProject1.gdb'
grid_gdf = gpd.read_file(gdb, layer='T_100m社交媒体合并0604__栅格')

topic_cols = ['噪音扰民', '垃圾环境', '停车管理', '违建安全', '物业维修', '社区管理', '小区门禁']
short_names = ['噪音', '垃圾', '停车', '违建', '维修', '社区', '门禁']
n = len(topic_cols)

def compute_bv_moran(grid_stats_df, label):
    """计算双变量Moran's I矩阵（基于比例，而非数量）"""
    merged = grid_gdf.merge(grid_stats_df, on='SOURCE_ID', how='inner')
    merged = merged[merged['投诉总数'] > 0]
    
    # 用数量（原始投诉计数）
    Z = np.zeros((len(merged), n))
    for j, col in enumerate(topic_cols):
        vals = merged[col].values.astype(float)
        Z[:, j] = (vals - vals.mean()) / vals.std()
    
    w = Queen.from_dataframe(merged, silence_warnings=True)
    w.transform = 'r'
    
    Z_lag = np.zeros_like(Z)
    for j in range(n):
        Z_lag[:, j] = ps.weights.spatial_lag.lag_spatial(w, Z[:, j])
    
    M = np.zeros((n, n))
    P = np.ones((n, n))  # p-values
    n_perm = 499  # 快速置换
    
    # 先算完整矩阵
    for i in range(n):
        for j in range(n):
            obs = np.corrcoef(Z[:, i], Z_lag[:, j])[0, 1]
            M[i, j] = obs
            # 置换检验
            count = 0
            zi = Z[:, i].copy()
            for _ in range(n_perm):
                np.random.shuffle(zi)
                sim = np.corrcoef(zi, Z_lag[:, j])[0, 1]
                if abs(sim) >= abs(obs):
                    count += 1
            P[i, j] = (count + 1) / (n_perm + 1)
    
    # 对称化
    for i in range(n):
        for j in range(i+1, n):
            avg = (M[i, j] + M[j, i]) / 2
            M[i, j] = M[j, i] = avg
            avg_p = (P[i, j] + P[j, i]) / 2
            P[i, j] = P[j, i] = avg_p
    
    n_grids = len(merged)
    print(f'{label}: {n_grids}个格网, 匹配率{n_grids}/{len(grid_gdf)}')
    return M, P, n_grids

# ===== 方式1：无缓冲区（点直接落格网） =====
print('=== 无缓冲区 ===')
pts = gpd.GeoDataFrame(df, geometry=[Point(xy) for xy in zip(df[lng], df[lat])], crs='EPSG:4326')
pts_proj = pts.to_crs(grid_gdf.crs)
joined = gpd.sjoin(pts_proj, grid_gdf, how='left', predicate='within')
joined = joined.reset_index()
joined['pid'] = joined.index
joined = joined.drop_duplicates(subset=['pid', 'SOURCE_ID'])
stats_no_buf = joined.groupby('SOURCE_ID').agg(
    投诉总数=('主主题', 'count'),
    噪音扰民=('主主题', lambda x: (x == 2).sum()),
    垃圾环境=('主主题', lambda x: (x == 6).sum()),
    停车管理=('主主题', lambda x: (x == 4).sum()),
    违建安全=('主主题', lambda x: (x == 1).sum()),
    物业维修=('主主题', lambda x: (x == 5).sum()),
    社区管理=('主主题', lambda x: (x == 0).sum()),
    小区门禁=('主主题', lambda x: (x == 3).sum()),
).reset_index().fillna(0)

M_no, P_no, n1 = compute_bv_moran(stats_no_buf, '无缓冲区')

# ===== 方式2：50m缓冲区 =====
print('\n=== 50m缓冲区 ===')
pts_buf = pts_proj.copy()
pts_buf['geometry'] = pts_proj.buffer(50)
pts_buf['pid'] = range(len(pts_buf))
joined_buf = gpd.sjoin(pts_buf, grid_gdf, how='left', predicate='intersects')
joined_buf = joined_buf.drop_duplicates(subset=['pid', 'SOURCE_ID'])
stats_buf = joined_buf.groupby('SOURCE_ID').agg(
    投诉总数=('主主题', 'count'),
    噪音扰民=('主主题', lambda x: (x == 2).sum()),
    垃圾环境=('主主题', lambda x: (x == 6).sum()),
    停车管理=('主主题', lambda x: (x == 4).sum()),
    违建安全=('主主题', lambda x: (x == 1).sum()),
    物业维修=('主主题', lambda x: (x == 5).sum()),
    社区管理=('主主题', lambda x: (x == 0).sum()),
    小区门禁=('主主题', lambda x: (x == 3).sum()),
).reset_index().fillna(0)

M_buf, P_buf, n2 = compute_bv_moran(stats_buf, '50m缓冲区')

# ===== 对比图 =====
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 7.5))
vmax = 0.8

for ax, M, P, title, n_g in [(ax1, M_no, P_no, f'无缓冲区（{n1}格网）', n1), 
                            (ax2, M_buf, P_buf, f'50m缓冲区（{n2}格网）', n2)]:
    # 画下半三角
    for i in range(n):
        for j in range(i+1):
            x, y = j, n-1-i
            cw, ch = 0.9, 0.9
            if i == j:
                v_self = M[i, i]
                p_self = P[i, i]
                star = '**' if p_self < 0.01 else '*' if p_self < 0.05 else ''
                intensity = min(abs(v_self)/0.8, 1)
                bg = plt.cm.YlOrRd(intensity * 0.85 + 0.15) if v_self >= 0 else plt.cm.Blues(intensity * 0.85 + 0.15)
                ax.add_patch(plt.Rectangle((x-cw/2, y-ch/2), cw, ch, facecolor=bg, edgecolor='white', linewidth=1))
                tc = 'white' if abs(v_self) > 0.4 else 'black'
                ax.text(x, y, f'{v_self:.2f}{star}', ha='center', va='center', fontsize=10, color=tc, fontweight='bold')
            else:
                v = M[i, j]
                p = P[i, j]
                intensity = min(abs(v)/vmax, 1)
                bg = plt.cm.YlOrRd(intensity * 0.85 + 0.15) if v >= 0 else plt.cm.Blues(intensity * 0.85 + 0.15)
                ax.add_patch(plt.Rectangle((x-cw/2, y-ch/2), cw, ch, facecolor=bg, edgecolor='white', linewidth=1))
                # 显著性标记
                if p < 0.01: star = '**'
                elif p < 0.05: star = '*'
                else: star = ''
                tc = 'white' if abs(v) > 0.4 else 'black'
                ax.text(x, y, f'{v:.2f}{star}', ha='center', va='center', fontsize=11, color=tc, fontweight='bold')
    
    # 标签
    ax.set_xticks(range(n))
    ax.set_yticks(range(n))
    ax.set_xticklabels(short_names, fontsize=10)
    ax.set_yticklabels(reversed(short_names), fontsize=10)
    ax.set_xlim(-0.5, n-0.5)
    ax.set_ylim(-0.5, n-0.5)
    ax.set_title(title, fontsize=13, fontweight='bold', pad=10)
    ax.invert_yaxis()

plt.suptitle('双变量空间自相关矩阵对比（有/无缓冲区）', fontsize=14, y=1.01)
plt.tight_layout()
plt.savefig('可视化_双变量空间自相关对比.png', dpi=250, bbox_inches='tight', facecolor='white')
plt.close()
print('\n[OK] 对比图已保存')
