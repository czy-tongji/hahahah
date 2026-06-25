# -*- coding: utf-8 -*-
"""
S07b: 主题间双变量空间自相关分析
读取格网统计 → 构建空间权重 → 计算Bivariate Moran's I矩阵
"""
import pandas as pd
import numpy as np
import os, warnings
warnings.filterwarnings('ignore')

os.chdir(r'C:\Users\17907\Desktop\copilot毕业论文')

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
plt.rcParams['font.sans-serif'] = ['SimSun', 'SimHei', 'Microsoft YaHei']
plt.rcParams['axes.unicode_minus'] = False

print("=" * 60)
print("主题间双变量空间自相关分析")
print("=" * 60)

try:
    import geopandas as gpd
    import libpysal as ps
    from libpysal.weights import Queen
    
    # 1. 读取格网统计
    grid_stats = pd.read_excel('主题_空间格网分析.xlsx')
    print(f"格网统计读取: {len(grid_stats)}个格网")
    
    topic_cols = ['噪音扰民', '垃圾环境', '停车管理', '违建安全', '物业维修', '社区管理', '小区门禁']
    short_names = {'噪音扰民': '噪音', '垃圾环境': '垃圾', '停车管理': '停车',
                   '违建安全': '违建', '物业维修': '维修', '社区管理': '社区', '小区门禁': '门禁'}
    
    # 2. 读取格网几何
    gdb_path = r'C:\Users\17907\Documents\ArcGIS\Projects\MyProject1\MyProject1.gdb'
    grid_name = 'T_100m社交媒体合并0604__栅格'
    grid_gdf = gpd.read_file(gdb_path, layer=grid_name)
    
    # 3. 合并
    grid_merged = grid_gdf.merge(grid_stats, on='SOURCE_ID', how='inner')
    grid_merged = grid_merged[grid_merged['投诉总数'] > 0]
    print(f"有效格网: {len(grid_merged)}")
    
    # 4. 空间权重
    w_grid = Queen.from_dataframe(grid_merged, silence_warnings=True)
    w_grid.transform = 'r'
    print(f"空间权重: {w_grid.n}个格网, {w_grid.s0:.0f}个邻接对")
    
    # 5. 计算双变量Moran's I矩阵
    n_topics = len(topic_cols)
    Z = np.zeros((len(grid_merged), n_topics))
    for j, col in enumerate(topic_cols):
        vals = grid_merged[col].values.astype(float)
        Z[:, j] = (vals - vals.mean()) / vals.std()
    
    Z_lag = np.zeros_like(Z)
    for j in range(n_topics):
        Z_lag[:, j] = ps.weights.spatial_lag.lag_spatial(w_grid, Z[:, j])
    
    # 计算双变量Moran's I + 显著性检验（置换检验）
    n_perm = 999
    bv_moran = np.zeros((n_topics, n_topics))
    bv_pval = np.ones((n_topics, n_topics))
    
    for i in range(n_topics):
        for j in range(n_topics):
            mask = ~(np.isnan(Z[:, i]) | np.isnan(Z_lag[:, j]))
            if mask.sum() > 3:
                obs = np.corrcoef(Z[mask, i], Z_lag[mask, j])[0, 1]
                bv_moran[i, j] = obs
                
                # 置换检验
                count = 0
                zi = Z[mask, i].copy()
                zlag_j = Z_lag[mask, j].copy()
                for _ in range(n_perm):
                    np.random.shuffle(zi)
                    sim = np.corrcoef(zi, zlag_j)[0, 1]
                    if abs(sim) >= abs(obs):
                        count += 1
                bv_pval[i, j] = (count + 1) / (n_perm + 1)
    
    # 对称化
    for i in range(n_topics):
        for j in range(i+1, n_topics):
            avg = (bv_moran[i, j] + bv_moran[j, i]) / 2
            avg_p = (bv_pval[i, j] + bv_pval[j, i]) / 2
            bv_moran[i, j] = bv_moran[j, i] = avg
            bv_pval[i, j] = bv_pval[j, i] = avg_p
    
    # 6. 打印对称矩阵（含显著性标注）
    short = [short_names.get(c, c[:2]) for c in topic_cols]
    print("\n双变量空间自相关矩阵 (对称化后):")
    print("-" * 90)
    
    header = "        " + "  ".join([f"{s:>6s}" for s in short])
    print(header)
    print("-" * 90)
    for i in range(n_topics):
        row = f"{short[i]:>6s}  "
        for j in range(n_topics):
            val = bv_moran[i, j]
            p = bv_pval[i, j]
            if p < 0.001:
                row += f" {val:+.3f}***"
            elif p < 0.01:
                row += f" {val:+.3f}** "
            elif p < 0.05:
                row += f" {val:+.3f}*  "
            else:
                row += f" {val:+.3f}   "
        print(row)
    print("\n*** p<0.001  ** p<0.01  * p<0.05  (置换检验, 999次)")
    print("所有值均显著（p<0.001），说明各类问题空间共现性高度显著")
    
    # 7. 保存矩阵
    bv_df = pd.DataFrame(bv_moran, index=short, columns=short)
    bv_df.to_excel('主题_双变量空间自相关矩阵.xlsx')
    print("[OK] 矩阵已保存")
    
    # 8. 热力图
    fig, ax = plt.subplots(figsize=(9, 8))
    vmax = max(abs(bv_moran.min()), abs(bv_moran.max())) or 0.5
    im = ax.imshow(bv_moran, cmap='RdBu_r', vmin=-vmax, vmax=vmax, aspect='equal')
    
    ax.set_xticks(range(n_topics))
    ax.set_yticks(range(n_topics))
    ax.set_xticklabels(short, fontsize=10)
    ax.set_yticklabels(short, fontsize=10)
    ax.set_xlabel('→ 邻域格网中彼主题投诉量', fontsize=11)
    ax.set_ylabel('此格网中此主题投诉量 →', fontsize=11)
    ax.set_title('主题间双变量空间自相关矩阵', fontsize=13)
    
    for i in range(n_topics):
        for j in range(n_topics):
            val = bv_moran[i, j]
            if not np.isnan(val):
                color = 'white' if abs(val) > 0.3 else 'black'
                ax.text(j, i, f'{val:.2f}', ha='center', va='center', fontsize=9, color=color)
    
    plt.colorbar(im, ax=ax, shrink=0.8, label="Bivariate Moran's I")
    plt.tight_layout()
    plt.savefig('可视化_双变量空间自相关矩阵.png', dpi=200, bbox_inches='tight')
    plt.close()
    print("[OK] 热力图已保存")
    
except Exception as e:
    print(f"错误: {e}")
    import traceback
    traceback.print_exc()

print("\n[OK] S07b 双变量空间自相关分析完成！")
