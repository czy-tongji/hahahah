# -*- coding: utf-8 -*-
"""
S01: 数据探查
读取12345投诉数据，展示结构、分布、坐标范围
验证是否在曹杨新村100m范围内
同时读取用户已有的曹杨格网
"""
import pandas as pd
import numpy as np
import os
import warnings
warnings.filterwarnings('ignore')

# ========== 工作目录 ==========
WORK_DIR = r'C:\Users\17907\Desktop\copilot毕业论文'
os.chdir(WORK_DIR)
DATA_FILE = '！0604 0529 12345_100m范围内全数据.xlsx'

# ========== 1. 读取数据 ==========
print("=" * 60)
print("读取12345投诉数据...")
print("=" * 60)
df = pd.read_excel(DATA_FILE)
print(f"数据形状 (行, 列): {df.shape}")

# ========== 2. 列名 ==========
print("\n=== 列名 ===")
for i, col in enumerate(df.columns):
    print(f"  [{i}] {col}")

# ========== 3. 数据类型 ==========
print("\n=== 数据类型 ===")
print(df.dtypes)

# ========== 4. 前3行 ==========
print("\n=== 前3行 ===")
pd.set_option('display.max_columns', None)
pd.set_option('display.width', 300)
pd.set_option('display.max_colwidth', 120)
for i in range(min(3, len(df))):
    print(f"\n--- 第{i+1}行 ---")
    for col in df.columns:
        val = str(df.iloc[i][col])
        if len(val) > 150:
            val = val[:150] + "..."
        print(f"  {col}: {val}")

# ========== 5. 空值统计 ==========
print("\n=== 空值统计 ===")
nulls = df.isnull().sum()
nulls_positive = nulls[nulls > 0]
if len(nulls_positive) > 0:
    print(nulls_positive)
else:
    print("无空值")

# ========== 6. 文本列探查 ==========
print("\n=== 文本列探查 ===")
for col in df.columns:
    if df[col].dtype == 'object':
        non_null = df[col].dropna().astype(str)
        if len(non_null) > 0:
            avg_len = non_null.str.len().mean()
            max_len = non_null.str.len().max()
            print(f"\n--- {col} ---")
            print(f"  非空: {len(non_null)}/{len(df)}, 平均长度: {avg_len:.1f}, 最大长度: {max_len}")
            for j in range(min(3, len(non_null))):
                v = non_null.iloc[j]
                print(f"  样本{j+1} (len={len(v)}): {v[:200]}")

# ========== 7. 数值列统计 ==========
print("\n=== 数值列基本统计 ===")
num_cols = df.select_dtypes(include=['number']).columns
if len(num_cols) > 0:
    print(df[num_cols].describe().T)
else:
    print("无数值列")

# ========== 8. 投诉情绪分布 ==========
print("\n=== 投诉情绪分布 ===")
if '投诉情绪' in df.columns:
    print(df['投诉情绪'].value_counts().sort_index())
    print(f"均值: {df['投诉情绪'].mean():.3f}, 中位数: {df['投诉情绪'].median()}")

# ========== 9. 案件分类分布 ==========
print("\n=== 案件大类分布 ===")
if '案件大类' in df.columns:
    print(df['案件大类'].value_counts())

print("\n=== 案件小类分布 (Top 30) ===")
if '案件小类' in df.columns:
    print(df['案件小类'].value_counts().head(30))

# ========== 10. 时间分布 ==========
print("\n=== 时间分布 ===")
if '时间' in df.columns:
    print(f"  范围: {df['时间'].min()} ~ {df['时间'].max()}")
    print(f"  唯一值: {df['时间'].nunique()}")
    time_counts = df['时间'].value_counts().sort_index()
    print(time_counts)

# ========== 11. 坐标检查 ==========
print("\n=== 坐标列检查 ===")
coord_cols = [c for c in df.columns if 'lng' in c.lower() or 'lat' in c.lower() or '经度' in c or '纬度' in c]
for col in coord_cols:
    print(f"  {col}: 最小值={df[col].min():.6f}, 最大值={df[col].max():.6f}, 空值={df[col].isnull().sum()}")
    if df[col].notna().any():
        print(f"    均值={df[col].mean():.6f}, 中位数={df[col].median():.6f}")

# 找到主要坐标列
lng_col = None
lat_col = None
for c in coord_cols:
    if 'lng' in c.lower() or '经度' in c:
        if lng_col is None or '新的' in c or '84' in c:
            lng_col = c
    if 'lat' in c.lower() or '纬度' in c:
        if lat_col is None or '新的' in c or '84' in c:
            lat_col = c

if lng_col and lat_col:
    valid_coords = df[lng_col].notna() & df[lat_col].notna()
    print(f"\n使用坐标列: {lng_col}, {lat_col}")
    print(f"有效坐标: {valid_coords.sum()} / {len(df)}")
    
    # 曹杨新村大致范围（参考坐标）
    caoyang_lng, caoyang_lat = 121.396, 31.245  # 曹杨新村中心近似坐标
    print(f"\n曹杨新村中心参考坐标: ({caoyang_lng}, {caoyang_lat})")
    
    if valid_coords.any():
        sub = df[valid_coords].copy()
        # 粗略估算距离（1°经度≈111km*cos(31°)=95km, 1°纬度≈111km）
        lng_scale = 111000 * np.cos(np.radians(caoyang_lat))
        lat_scale = 111000
        sub['dist_m'] = np.sqrt(
            ((sub[lng_col] - caoyang_lng) * lng_scale) ** 2 +
            ((sub[lat_col] - caoyang_lat) * lat_scale) ** 2
        )
        print(f"到曹杨新村中心的距离范围: {sub['dist_m'].min():.0f}m ~ {sub['dist_m'].max():.0f}m")
        print(f"距离中位数: {sub['dist_m'].median():.0f}m")
        print(f"100m范围内: {(sub['dist_m'] <= 100).sum()} 条 ({(sub['dist_m'] <= 100).sum()/len(sub)*100:.1f}%)")
        print(f"200m范围内: {(sub['dist_m'] <= 200).sum()} 条")
        print(f"500m范围内: {(sub['dist_m'] <= 500).sum()} 条")

# ========== 12. 读取用户格网 ==========
print("\n" + "=" * 60)
print("读取曹杨格网...")
print("=" * 60)
gdb_path = r'C:\Users\17907\Documents\ArcGIS\Projects\MyProject1\MyProject1.gdb'
grid_name = 'T_100m社交媒体合并0604__栅格'

try:
    import geopandas as gpd
    grid = gpd.read_file(gdb_path, layer=grid_name)
    print(f"✅ 格网读取成功 (geopandas)!")
    print(f"  要素数: {len(grid)}")
    print(f"  坐标系: {grid.crs}")
    print(f"  列名: {list(grid.columns)}")
    if hasattr(grid, 'geometry'):
        print(f"  几何类型: {grid.geometry.type.unique()}")
        print(f"  范围: {grid.total_bounds}")
except Exception as e:
    print(f"geopandas直接读取失败: {e}")
    print("尝试使用pyogrio引擎...")
    try:
        import pyogrio
        grid = pyogrio.read_dataframe(gdb_path, layer=grid_name)
        print(f"✅ 格网读取成功 (pyogrio)!")
        print(f"  要素数: {len(grid)}")
        print(f"  列名: {list(grid.columns)}")
        if hasattr(grid, 'geometry'):
            print(f"  几何类型: {grid.geometry.type.unique()}")
    except Exception as e2:
        print(f"pyogrio也失败: {e2}")
        print("请确认：")
        print("  1. geopandas / pyogrio 是否安装")
        print("  2. 格网名称是否正确")
        print("  3. GDB路径是否正确")

print("\n" + "=" * 60)
print("✅ S01 数据探查完成")
print("=" * 60)
