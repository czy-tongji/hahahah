# -*- coding: utf-8 -*-
"""
S05: 主题情绪分析
主分析：ANOVA检验各主题情绪差异 + 可视化
补充：基于关键词的投诉情绪类型识别（替代原有的category列）
"""
import pandas as pd
import numpy as np
import os, warnings, re
warnings.filterwarnings('ignore')

WORK_DIR = r'C:\Users\17907\Desktop\copilot毕业论文'
os.chdir(WORK_DIR)

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
plt.rcParams['font.sans-serif'] = ['SimSun', 'SimHei', 'Microsoft YaHei']
plt.rcParams['axes.unicode_minus'] = False

# ========== 1. 读取数据 ==========
print("=" * 60)
print("读取主题分析结果...")
print("=" * 60)
df = pd.read_excel('12345_主题分析结果.xlsx')
print(f"读取文档数: {len(df)}")
best_k = df['主主题'].nunique()
print(f"主题数: {best_k}")

# 主题标签
topic_labels = {0: '社区管理', 1: '违建安全', 2: '噪音扰民',
                3: '小区门禁', 4: '停车管理', 5: '物业维修', 6: '垃圾环境'}

# ========== 2. 基础情绪统计 ==========
print("\n=== 各主题情绪分布 ===")
emotion_col = '投诉情绪'

topic_emotion_stats = df.groupby('主主题')[emotion_col].agg(['count', 'mean', 'std', 'median', 'min', 'max'])
topic_emotion_stats = topic_emotion_stats.round(3)
topic_emotion_stats.columns = ['数量', '平均情绪', '标准差', '中位数', '最小值', '最大值']
print(topic_emotion_stats)

# 各主题情绪级别分布
print("\n=== 各主题情绪级别分布 ===")
cross_tab = pd.crosstab(df['主主题'], df[emotion_col], margins=True, margins_name='合计')
print(cross_tab)

topic_emotion_stats.to_excel('主题_情绪统计表.xlsx')
cross_tab.to_excel('主题_情绪交叉表.xlsx')
print("[OK] 统计表已保存")

# ========== 3. 重算情绪类型 ==========
print("\n" + "=" * 60)
print("重算投诉情绪类型（基于关键词规则）")
print("=" * 60)

# 构建12345投诉领域情绪关键词词典（基于投诉常见词语）
# 使用分词结果做匹配，词库覆盖投诉中常见的描述词
emotion_keywords = {
    '愤怒': [
        '愤怒', '气愤', '恼火', '可气', '忍无可忍', '无法忍受', '态度恶劣',
        '态度差', '蛮横', '不讲理', '过分', '恶劣', '辱骂', '骂人',
        '噪音', '扰民', '施工噪音', '装修噪音', '夜间施工', '噪音扰民',
        '无法休息', '无法入睡', '严重影响', '严重干扰', '不堪其扰',
        '乱停车', '占用车位', '占道', '占位', '乱停', '违停',
        '停车难', '停车困难', '没车位', '无车位',
        '收费', '乱收费', '收费不合理', '物业费',
        '推诿', '踢皮球', '不处理', '不解决', '不作为',
    ],
    '厌恶': [
        '恶心', '臭', '臭味', '恶臭', '脏', '脏乱', '脏乱差',
        '苍蝇', '蚊子', '老鼠', '蟑螂', '虫', '鼠',
        '垃圾', '垃圾堆积', '垃圾清理', '建筑垃圾', '生活垃圾',
        '肮脏', '污秽', '不堪', '堆积', '堆放', '乱堆', '乱扔',
        '异味', '气味', '油烟', '排烟', '废气',
        '污水', '积水', '漏水', '渗水', '堵塞', '管道', '下水道',
        '发霉', '霉菌', '潮湿', '苔藓', '青苔',
        '绿化', '杂草', '树木', '修剪', '枯枝',
    ],
    '恐惧': [
        '危险', '隐患', '安全隐患', '害怕', '担心', '担忧',
        '不安', '恐慌', '心惊',
        '倒塌', '坍塌', '坠落', '掉落', '火灾', '起火', '着火',
        '触电', '漏电', '电线', '电路',
        '承重墙', '结构', '开裂', '裂缝', '倾斜', '松动', '晃动',
        '电梯', '电梯故障', '困人', '坠落', '运行',
        '消防', '消防通道', '灭火器', '消防栓',
        '高空', '坠物', '脱落', '老化', '腐蚀',
        '充电', '电瓶车', '飞线', '私拉', '乱拉',
        '防盗', '门禁', '监控', '保安', '陌生',
    ],
    '失望': [
        '失望', '寒心', '无奈', '无助', '绝望',
        '无人管', '没人管', '没人理', '没人处理',
        '多次反映', '多次投诉', '屡次', '反复', '一直未', '至今未',
        '毫无改善', '毫无效果', '没有效果', '没有改善',
        '推卸', '不作为', '不解决', '没解决', '未解决',
        '拖延', '久拖', '长期', '多年', '数年', '迟迟',
        '物业', '物业公司', '物业维修', '维修', '报修',
        '修不好', '修了又坏', '越修越坏',
        '联系不上', '找不到人', '没人上门',
    ],
    '惊讶': [
        '竟然', '居然', '岂有此理', '不可思议', '难以理解', '想不通',
        '不理解', '凭什么', '怎么这样', '为什么',
        '奇怪', '古怪', '反常', '异常',
    ],
}

def classify_emotion_type(row):
    """纯文本关键词匹配判断情绪类型（不用案件分类、不用主题）"""
    segmented = str(row.get('分词结果', ''))
    raw_text = str(row.get('问题描述', ''))
    
    # 情绪值>=0的直接为中性
    if row.get('投诉情绪', 0) >= 0:
        return '中性'
    
    # 用分词结果匹配（更准确）
    scores = {}
    for etype, keywords in emotion_keywords.items():
        score = sum(1 for kw in keywords if kw in segmented)
        if score > 0:
            scores[etype] = score
    
    # 如果分词结果没匹配到，尝试用原始文本
    if not scores:
        for etype, keywords in emotion_keywords.items():
            score = sum(1 for kw in keywords if kw in raw_text)
            if score > 0:
                scores[etype] = score
    
    if not scores:
        return '中性'
    return max(scores, key=scores.get)

# 使用改进的分类函数
df['情绪类型_新'] = df.apply(classify_emotion_type, axis=1)

print("\n新情绪类型分布:")
print(df['情绪类型_新'].value_counts())

# 与新主题交叉
ct_new = pd.crosstab(df['主主题'], df['情绪类型_新'])
print("\n主题 × 新情绪类型 交叉表:")
print(ct_new)

# 与旧的category列对比
if 'category' in df.columns:
    print("\n新旧情绪类型对比（旧→新）:")
    compare = pd.crosstab(df['category'], df['情绪类型_新'])
    print(compare)

# 保存情绪类型结果
df[['问题描述', '投诉情绪', '情绪类型_新', '主主题']].to_excel('情绪类型_新结果.xlsx', index=False)

# ========== 4. 情绪差异显著性检验 ==========
print("\n" + "=" * 60)
print("情绪差异显著性检验")
print("=" * 60)

from scipy.stats import f_oneway, kruskal, mannwhitneyu

groups = [group[emotion_col].values for name, group in df.groupby('主主题')]

# ANOVA
f_stat, p_anova = f_oneway(*groups)
print(f"\nANOVA F值: {f_stat:.4f}, p值: {p_anova:.6f}")
print(f"结论: {'各主题间情绪存在显著差异' if p_anova < 0.05 else '各主题间情绪无显著差异'}")

# Kruskal-Wallis
h_stat, p_kruskal = kruskal(*groups)
print(f"Kruskal-Wallis H值: {h_stat:.4f}, p值: {p_kruskal:.6f}")
print(f"结论: {'各主题间情绪存在显著差异' if p_kruskal < 0.05 else '各主题间情绪无显著差异'}")

# 两两后验检验
print("\n=== 事后检验 (Mann-Whitney U) ===")
topic_ids = sorted(df['主主题'].unique())
pair_results = []
for i in range(len(topic_ids)):
    for j in range(i+1, len(topic_ids)):
        t1, t2 = topic_ids[i], topic_ids[j]
        g1 = df[df['主主题'] == t1][emotion_col].values
        g2 = df[df['主主题'] == t2][emotion_col].values
        stat, p = mannwhitneyu(g1, g2, alternative='two-sided')
        pair_results.append({
            '主题对': f'{t1} vs {t2}',
            'U统计量': stat,
            'p值': round(p, 6),
            '显著性': '***' if p < 0.001 else ('**' if p < 0.01 else ('*' if p < 0.05 else 'ns'))
        })

pair_df = pd.DataFrame(pair_results)
pair_df.to_excel('主题情绪_两两检验.xlsx', index=False)
print(pair_df.to_string(index=False))

# ========== 5. 可视化：箱线图（使用主题名） ==========
fig, ax = plt.subplots(figsize=(14, 7))
bp_data = [df[df['主主题'] == tid][emotion_col].values for tid in topic_ids]
topic_names = [topic_labels.get(tid, f'主题{tid}') for tid in topic_ids]
bp = ax.boxplot(bp_data, patch_artist=True, showmeans=True)
ax.set_xticklabels(topic_names, fontsize=10)
colors = plt.cm.RdYlBu_r(np.linspace(0.2, 0.8, len(topic_ids)))
for patch, color in zip(bp['boxes'], colors):
    patch.set_facecolor(color)
means = [np.mean(g) for g in bp_data]
for i, mean in enumerate(means):
    ax.annotate(f'{mean:.2f}', xy=(i+1, mean), xytext=(i+1, mean+0.1),
                ha='center', fontsize=9, color='red')
ax.set_xlabel('主题编号', fontsize=12)
ax.set_ylabel('投诉情绪值', fontsize=12)
ax.set_title('各主题投诉情绪分布箱线图', fontsize=14)
ax.axhline(y=0, color='gray', linestyle='--', alpha=0.5)
plt.tight_layout()
plt.savefig('可视化_主题情绪箱线图.png', dpi=200, bbox_inches='tight')
plt.close()
print("[OK] 箱线图已保存")

# ========== 6. 可视化：数量+情绪双轴图（使用主题名） ==========
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 5))
topic_counts = df['主主题'].value_counts().sort_index()
topic_names_bar = [topic_labels.get(tid, f'主题{tid}') for tid in topic_counts.index]
colors_bar = plt.cm.viridis(np.linspace(0.1, 0.9, len(topic_counts)))
bars = ax1.bar(topic_names_bar, topic_counts.values, color=colors_bar)
ax1.set_xlabel('主题', fontsize=11)
ax1.set_ylabel('投诉数量', fontsize=11)
ax1.set_title('各主题投诉数量分布', fontsize=13)
for bar, val in zip(bars, topic_counts.values):
    ax1.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 20,
             str(val), ha='center', fontsize=9)

mean_emotions = topic_emotion_stats['平均情绪']
colors_bar2 = plt.cm.RdYlBu_r(np.linspace(0.2, 0.8, len(mean_emotions)))
bars2 = ax2.bar(topic_names_bar, mean_emotions.values, color=colors_bar2)
ax2.set_xlabel('主题', fontsize=11)
ax2.set_ylabel('平均情绪值', fontsize=11)
ax2.set_title('各主题平均情绪值', fontsize=13)
ax2.axhline(y=0, color='gray', linestyle='--', alpha=0.5)
for bar, val in zip(bars2, mean_emotions.values):
    ax2.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.05,
             f'{val:.2f}', ha='center', fontsize=9)
plt.tight_layout()
plt.savefig('可视化_主题数量与情绪.png', dpi=200, bbox_inches='tight')
plt.close()
print("[OK] 组合图已保存")

# ========== 7. 可视化：情绪类型堆叠图（使用主题名） ==========
fig, ax = plt.subplots(figsize=(14, 6))
emotion_types = ['愤怒', '厌恶', '恐惧', '失望', '惊讶', '中性']
available_types = [t for t in emotion_types if t in df['情绪类型_新'].unique()]
cross_pct = pd.crosstab(df['主主题'], df['情绪类型_新'], normalize='index') * 100
cross_pct = cross_pct[[t for t in available_types if t in cross_pct.columns]]
colors_emotion = {'愤怒': '#e74c3c', '厌恶': '#8e44ad', '恐惧': '#e67e22',
                  '失望': '#3498db', '惊讶': '#2ecc71', '中性': '#95a5a6'}
bar_colors = [colors_emotion.get(t, '#95a5a6') for t in cross_pct.columns]
cross_pct.index = [topic_labels.get(i, f'主题{i}') for i in cross_pct.index]
cross_pct.plot(kind='bar', stacked=True, ax=ax, color=bar_colors)
ax.set_xlabel('主题', fontsize=12)
ax.set_ylabel('占比 (%)', fontsize=12)
ax.set_title('各主题情绪类型分布 (堆叠百分比)', fontsize=14)
ax.legend(title='情绪类型', bbox_to_anchor=(1.0, 1.0))
ax.set_xticklabels(ax.get_xticklabels(), rotation=15, ha='right')
plt.tight_layout()
plt.savefig('可视化_主题情绪类型堆叠图.png', dpi=200, bbox_inches='tight')
plt.close()
print("[OK] 情绪类型堆叠图已保存")

print("\n" + "=" * 60)
print("[OK] S05 主题情绪分析完成！")
print("=" * 60)
