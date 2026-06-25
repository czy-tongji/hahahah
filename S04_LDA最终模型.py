# -*- coding: utf-8 -*-
"""
S04: LDA最终模型
- 读取S03推荐的最优K
- 训练最终模型（更多迭代）
- 输出主题-词分布 + 文档-主题分布
"""
import pandas as pd
import numpy as np
import os, warnings
warnings.filterwarnings('ignore')

WORK_DIR = r'C:\Users\17907\Desktop\copilot毕业论文'
os.chdir(WORK_DIR)

# ========== 1. 读取评估结果确定最优K ==========
eval_df = pd.read_excel('LDA_主题数评估.xlsx')
best_idx = eval_df['Coherence'].idxmax()
K = int(eval_df.loc[best_idx, 'K'])
print(f"最优K = {K} (Coherence={eval_df.loc[best_idx, 'Coherence']:.4f})")

# ========== 2. 读取数据 ==========
from gensim import corpora
from gensim.models import LdaModel

df = pd.read_csv('12345_分词结果.csv', encoding='utf-8-sig')
df = df[df['分词结果'].notna() & (df['分词结果'].str.strip() != '')]
texts = [t.split() for t in df['分词结果']]

dictionary = corpora.Dictionary.load('lda_dictionary.dict')
corpus = corpora.MmCorpus('lda_corpus.mm')

# ========== 3. 训练最终模型 ==========
print(f"\n训练 K={K} 最终模型 (passes=50, iterations=500)...")
lda = LdaModel(corpus=corpus, id2word=dictionary, num_topics=K,
               random_state=42, passes=50, iterations=500,
               alpha='auto', eta='auto')
lda.save('lda_final.model')
print("[OK] 最终模型已保存: lda_final.model")

# ========== 4. 主题关键词 ==========
print("\n" + "=" * 60)
print(f"各主题 Top-15 关键词 (K={K})")
print("=" * 60)

topic_labels = {}
topics_output = []
for tid in range(K):
    words = lda.show_topic(tid, topn=15)
    word_list = [f"{w}({p:.3f})" for w, p in words]
    top_words = [w for w, p in words]
    topic_labels[tid] = ', '.join(top_words[:5])
    topics_output.append({'主题编号': tid, 'Top5词': ', '.join(top_words[:5]), '关键词(含权重)': ', '.join(word_list)})
    print(f"\n主题{tid}:")
    print(f"  Top5: {', '.join(top_words[:5])}")
    print(f"  详情: {', '.join(word_list)}")

pd.DataFrame(topics_output).to_excel('LDA_主题关键词.xlsx', index=False)
print(f"\n[OK] 主题关键词已保存: LDA_主题关键词.xlsx")

# ========== 5. 文档-主题分布 ==========
print("\n计算文档-主题分布...")
t_dists = [lda.get_document_topics(bow, minimum_probability=0) for bow in corpus]

dominant_topics, dominant_probs, probs_list = [], [], []
for dist in t_dists:
    probs = [p for _, p in sorted(dist, key=lambda x: x[0])]
    probs_list.append(probs)
    top = max(dist, key=lambda x: x[1])
    dominant_topics.append(top[0])
    dominant_probs.append(top[1])

df['主主题'] = dominant_topics
df['主主题概率'] = dominant_probs

prob_cols = [f'主题{t}_概率' for t in range(K)]
pdf = pd.DataFrame(probs_list, columns=prob_cols)
df = pd.concat([df, pdf], axis=1)

# 主题标签
def label_topic(row):
    if row['主主题概率'] >= 0.5:
        return f"主题{int(row['主主题'])}"
    else:
        return f"主题{int(row['主主题'])}_混合"

df['主题标签'] = df.apply(label_topic, axis=1)

# 统计各主题分布
print("\n各主题文档数:")
for tid in range(K):
    n = (df['主主题'] == tid).sum()
    print(f"  主题{tid}: {n}条 ({n/len(df)*100:.1f}%)")
print(f"  混合类 (概率<0.5): {(df['主主题概率'] < 0.5).sum()}条")

# ========== 6. 保存结果 ==========
# 保存所有列
cols = (['问题描述', '分词结果', '主主题', '主主题概率', '主题标签'] + prob_cols)
# 添加其他可用列
for c in ['投诉情绪', 'category', 'polarity', '投诉的情绪强度', '新的84lng', '新的84lat', 'F84lng', 'F84lat', '案件大类', '案件小类', '时间', '分类', '发生地址']:
    if c in df.columns and c not in cols:
        cols.append(c)

df[cols].to_excel('12345_主题分析结果.xlsx', index=False)
print(f"\n[OK] 结果已保存: 12345_主题分析结果.xlsx")

# ========== 7. 各主题代表文档 ==========
print("\n" + "=" * 60)
print("各主题代表文档 (概率最高的3条)")
print("=" * 60)
for tid in range(K):
    docs = df[df['主主题'] == tid].sort_values('主主题概率', ascending=False)
    print(f"\n--- 主题{tid} ({topic_labels.get(tid, '')}) ---")
    for _, r in docs.head(3).iterrows():
        t = r['问题描述']
        if len(t) > 80:
            t = t[:80] + "..."
        print(f"  [p={r['主主题概率']:.3f}] {t}")

print("\n[OK] S04完成！接下来运行 S05_主题情绪分析.py")
