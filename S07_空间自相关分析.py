# -*- coding: utf-8 -*-
"""
S07: 空间自相关分析（类ArcGIS）
- ANN平均最近邻分析
- Global Moran's I
- Local Moran's I (LISA)
- Getis-Ord Gi* 热点分析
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
from scipy.spatial.distance import cdist
import numpy as np

# ========== 1. 读取数据 ==========
df = pd.read_excel('12345_主题分析结果.xlsx')
lng_col = '新的84lng' if '新的84lng' in df.columns else 'F84lng'
lat_col = '新的84lat' if '新的84lat' in df.columns else 'F84lat'

topic_labels = {0: '社区管理', 1: '违建安全', 2: '噪音扰民', 3: '小区门禁', 4: '停车管理', 5: '物业维修', 6: '垃圾环境'}
topic_ids = sorted(df['主主题'].unique())

# 创建GeoDataFrame
import geopandas as gpd
from shapely.geometry import Point
gdf = gpd.GeoDataFrame(df, geometry=[Point(xy) for xy in zip(df[lng_col], df[lat_col])], crs='EPSG:4326')
gdf_proj = gdf.to_crs('EPSG:32650')
print(f"总记录数: {len(gdf_proj)}")

# ========== 2. ANN平均最近邻分析 ==========
print("\n" + "=" * 60)
print("1. 平均最近邻分析 (ANN)")
print("=" * 60)

from scipy.spatial.distance import pdist, cdist
import libpysal as ps
from esda.moran import Moran

for tid in topic_ids:
    sub = gdf_proj[gdf_proj['主主题'] == tid]
    if len(sub) < 10:
        continue
    coords = np.array([(p.x, p.y) for p in sub.geometry])
    # 计算平均最近邻距离
    dist_matrix = cdist(coords, coords)
    np.fill_diagonal(dist_matrix, np.inf)
    min_dists = dist_matrix.min(axis=1)
    ann = min_dists.mean()
    # 期望最近邻距离
    area = gdf_proj.unary_union.convex_hull.area
    expected = 0.5 / np.sqrt(len(sub) / area) if area > 0 else 0
    ratio = ann / expected if expected > 0 else 0
    label = topic_labels.get(tid, f'主题{tid}')
    cluster = "聚集" if ratio < 1 else "离散" if ratio > 1 else "随机"
    print(f"  {label:8s}: ANN={ratio:.3f}, 平均距离={ann:.0f}m -> {cluster}")

# ========== 3. Global Moran's I ==========
print("\n" + "=" * 60)
print("2. 全局空间自相关 (Global Moran's I)")
print("=" * 60)

import libpysal as ps
from esda.moran import Moran

k = 20
wk = ps.weights.KNN.from_dataframe(gdf_proj, k=k)
wk.transform = 'r'
y = gdf_proj['投诉情绪'].values
mi = Moran(y, wk)
print(f"  投诉情绪 Global Moran's I: {mi.I:.4f}")
print(f"  期望值 E[I]: {mi.EI:.4f}")
print(f"  z-score: {mi.z[0]:.4f}")
print(f"  p-value: {mi.p_sim:.4f}")
print(f"  结论: {'存在显著空间自相关' if mi.p_sim < 0.05 else '无显著空间自相关'}")

# ===== 小提琴图：各主题情绪分布 =====
fig, ax = plt.subplots(figsize=(10, 6))

topic_ids_sorted = sorted(df['主主题'].unique())
bp_data = [df[df['主主题'] == tid]['投诉情绪'].values for tid in topic_ids_sorted]
topic_names = [topic_labels.get(tid, f'主题{tid}') for tid in topic_ids_sorted]

# 小提琴图（不加中位数线）
parts = ax.violinplot(bp_data, positions=range(len(topic_ids_sorted)),
                      showmeans=True, showmedians=False, widths=0.6)

# 配色
colors_violin = ['#e74c3c', '#e67e22', '#f1c40f', '#2ecc71', '#3498db', '#9b59b6', '#1abc9c']
for i, pc in enumerate(parts['bodies']):
    pc.set_facecolor(colors_violin[i % len(colors_violin)])
    pc.set_alpha(0.6)

# 均值用散点标注（LineCollection不能set_marker，改用scatter覆盖）
means = [np.mean(d) for d in bp_data]
ax.scatter(range(len(topic_ids_sorted)), means, color='darkred', s=50, zorder=5, label='均值')
# 在每个均值点上标注具体数值
for i, (pos, mean) in enumerate(zip(range(len(topic_ids_sorted)), means)):
    ax.annotate(f'{mean:.2f}', xy=(pos, mean), xytext=(pos + 0.2, mean + 0.15),
                fontsize=9, color='darkred', fontweight='bold',
                arrowprops=dict(arrowstyle='->', color='darkred', alpha=0.5))

ax.set_xticks(range(len(topic_ids_sorted)))
ax.set_xticklabels(topic_names, rotation=15, ha='right', fontsize=10)
ax.set_ylabel('投诉情绪值', fontsize=12)
ax.set_title('各主题投诉情绪分布小提琴图', fontsize=14)
overall_mean = df['投诉情绪'].mean()
ax.axhline(y=overall_mean, color='gray', linestyle='--', alpha=0.5, linewidth=1)
ax.text(len(topic_ids_sorted) - 0.5, overall_mean + 0.05, f'整体均值={overall_mean:.2f}',
        fontsize=9, color='gray', ha='right')
plt.tight_layout()
plt.savefig('可视化_MoransI散点图.png', dpi=150)
plt.close()
print("  [OK] Moran散点图已保存")

# ========== 4. Local Moran's I ==========
print("\n" + "=" * 60)
print("3. 各主题LISA空间自相关")
print("=" * 60)

from esda.moran import Moran_Local

for tid in topic_ids:
    sub = gdf_proj[gdf_proj['主主题'] == tid].copy()
    if len(sub) < 20:
        continue
    wk_sub = ps.weights.KNN.from_dataframe(sub, k=min(k, len(sub)-1))
    wk_sub.transform = 'r'
    y_sub = sub['投诉情绪'].values
    mi_local = Moran_Local(y_sub, wk_sub)
    n_hot = np.sum((mi_local.q == 1) & (mi_local.p_sim < 0.05))
    n_cold = np.sum((mi_local.q == 3) & (mi_local.p_sim < 0.05))
    label = topic_labels.get(tid, f'主题{tid}')
    print(f"  {label:8s}: 热点={n_hot}个, 冷点={n_cold}个 ({len(sub)}条)")

# ========== 5. Getis-Ord Gi* ==========
print("\n" + "=" * 60)
print("4. Getis-Ord Gi* 热点分析")
print("=" * 60)

from esda.getisord import G_Local

fig, axes = plt.subplots(3, 3, figsize=(15, 15))
axes = axes.flatten()

for idx, tid in enumerate(topic_ids):
    if idx >= 9:
        break
    sub = gdf_proj[gdf_proj['主主题'] == tid].copy()
    if len(sub) < 20:
        axes[idx].text(0.5, 0.5, '样本不足', ha='center', va='center')
        continue
    wk_sub = ps.weights.KNN.from_dataframe(sub, k=min(15, len(sub)-1))
    wk_sub.transform = 'r'
    gi = G_Local(sub['投诉情绪'].values, wk_sub, transform='r')
    sub = sub.copy()
    sub['GiZ'] = gi.z_sim
    
    def classify_giz(z):
        if z > 1.96: return '热点(99%)'
        if z > 1.65: return '热点(95%)'
        if z < -1.96: return '冷点(99%)'
        if z < -1.65: return '冷点(95%)'
        return '不显著'
    
    sub['热点类型'] = sub['GiZ'].apply(classify_giz)
    stats = sub['热点类型'].value_counts()
    label = topic_labels.get(tid, f'主题{tid}')
    
    colors_map = {'热点(99%)': 'red', '热点(95%)': 'orange',
                  '不显著': 'lightgray', '冷点(95%)': 'lightblue', '冷点(99%)': 'blue'}
    ax = axes[idx]
    for cat, color in colors_map.items():
        pts = sub[sub['热点类型'] == cat]
        if len(pts) > 0:
            ax.scatter(pts.geometry.x, pts.geometry.y, s=8, c=color, label=cat, alpha=0.6)
    ax.set_title(f'{label}\n' + ', '.join([f'{k}={v}' for k, v in stats.items()]))
    ax.legend(fontsize=6)

for i in range(len(topic_ids), 9):
    axes[i].set_visible(False)

plt.suptitle('Getis-Ord Gi* 热点分析', fontsize=16)
plt.tight_layout()
plt.savefig('可视化_GiStar热点分析.png', dpi=200, bbox_inches='tight')
plt.close()
print("[OK] Gi*热点分析图已保存")

# ========== 5. 双变量空间自相关（主题间空间关联） ==========
print("\n" + "=" * 60)
print("5. 主题间双变量空间自相关分析")
print("=" * 60)
print("说明: 检查不同主题的投诉量在格网间是否空间相关")
print("  正值=空间正相关(此主题多->彼主题也多)")
print("  负值=空间负相关(此主题多->彼主题少)")
print("  绝对值>0.3为有一定相关性\n")

try:
    # 读取格网统计（S06生成的）
    grid_stats = pd.read_excel('主题_空间格网分析.xlsx')
    
    topic_cols = ['噪音扰民', '垃圾环境', '停车管理', '违建安全', '物业维修', '社区管理', '小区门禁']
    topic_names_short = {'噪音扰民': '噪音', '垃圾环境': '垃圾', '停车管理': '停车',
                          '违建安全': '违建', '物业维修': '维修', '社区管理': '社区', '小区门禁': '门禁'}
    
    # 只保留有投诉的格网
    grid_data = grid_stats[grid_stats['投诉总数'] > 0].copy()
    
    # 读取格网几何（用于构建空间权重）
    gdb_path = r'C:\Users\17907\Documents\ArcGIS\Projects\MyProject1\MyProject1.gdb'
    grid_name = 'T_100m社交媒体合并0604__栅格'
    
    grid_gdf = gpd.read_file(gdb_path, layer=grid_name)
    grid_merged = grid_gdf.merge(grid_data, on='SOURCE_ID', how='inner')
    
    if len(grid_merged) > 10:
        # 构建空间权重（基于格网邻接关系）
        from libpysal.weights import Queen
        w_grid = Queen.from_dataframe(grid_merged, silence_warnings=True)
        w_grid.transform = 'r'
        
        n_topics = len(topic_cols)
        
        # 计算双变量Moran's I矩阵
        # BV Moran's I(x,y) = 变量x在格网i的值 × 变量y在邻域格网的平均值 的相关系数
        print("\n双变量空间自相关矩阵 (Bivariate Moran's I):")
        print("行=此主题多, 列=邻域格网彼主题多")
        print("-" * 80)
        
        # 计算标准化矩阵
        Z = np.zeros((len(grid_merged), n_topics))
        for j, col in enumerate(topic_cols):
            vals = grid_merged[col].values
            Z[:, j] = (vals - vals.mean()) / vals.std()
        
        # 计算空间滞后
        Z_lag = np.zeros_like(Z)
        for j in range(n_topics):
            Z_lag[:, j] = ps.weights.spatial_lag.lag_spatial(w_grid, Z[:, j])
        
        # 双变量Moran's I矩阵
        bv_moran = np.zeros((n_topics, n_topics))
        for i in range(n_topics):
            for j in range(n_topics):
                bv_moran[i, j] = np.corrcoef(Z[:, i], Z_lag[:, j])[0, 1]
        
        # 打印矩阵（带简化名）
        short = [topic_names_short.get(c, c[:2]) for c in topic_cols]
        header = f"{'':8s}" + "".join([f"{s:8s}" for s in short])
        print(header)
        print("-" * 80)
        for i in range(n_topics):
            row = f"{short[i]:8s}"
            for j in range(n_topics):
                val = bv_moran[i, j]
                if abs(val) > 0.3:
                    row += f"{val:7.3f}* "
                else:
                    row += f"{val:7.3f}  "
            print(row)
        
        print("\n* 标记 |绝对值|>0.3 有一定空间相关性")
        
        # 保存矩阵
        bv_df = pd.DataFrame(bv_moran, index=short, columns=short)
        bv_df.to_excel('主题_双变量空间自相关矩阵.xlsx')
        print("[OK] 双变量空间自相关矩阵已保存")
        
        # 可视化：热力图
        fig, ax = plt.subplots(figsize=(8, 7))
        im = ax.imshow(bv_moran, cmap='RdBu_r', vmin=-0.5, vmax=0.5, aspect='equal')
        
        ax.set_xticks(range(n_topics))
        ax.set_yticks(range(n_topics))
        ax.set_xticklabels(short, fontsize=9)
        ax.set_yticklabels(short, fontsize=9)
        ax.set_xlabel('邻域格网中彼主题的投诉量', fontsize=11)
        ax.set_ylabel('此格网中此主题的投诉量', fontsize=11)
        ax.set_title('主题间双变量空间自相关矩阵', fontsize=13)
        
        # 格子内标注数值
        for i in range(n_topics):
            for j in range(n_topics):
                val = bv_moran[i, j]
                color = 'white' if abs(val) > 0.3 else 'black'
                ax.text(j, i, f'{val:.2f}', ha='center', va='center', fontsize=8, color=color)
        
        plt.colorbar(im, ax=ax, shrink=0.8, label="Bivariate Moran's I")
        plt.tight_layout()
        plt.savefig('可视化_双变量空间自相关矩阵.png', dpi=200, bbox_inches='tight')
        plt.close()
        print("[OK] 双变量空间自相关热力图已保存")
        
except Exception as e:
    print(f"双变量分析跳过: {e}")

print("\n" + "=" * 60)
print("[OK] S07 空间自相关分析完成！")
print("=" * 60)
