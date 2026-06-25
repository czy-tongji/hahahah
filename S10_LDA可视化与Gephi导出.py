# -*- coding: utf-8 -*-
"""
S10: LDA可视化增强 + Gephi导出
- pyLDAvis交互式主题气泡图
- 词云图（每个主题一张）
- 主题共现网络导出 .gexf（可在Gephi中打开）
"""
import pandas as pd
import numpy as np
import os, warnings
warnings.filterwarnings('ignore')

WORK_DIR = r'C:\Users\17907\Desktop\copilot毕业论文'
os.chdir(WORK_DIR)

# ========== 1. pyLDAvis ==========
print("=== pyLDAvis 交互式主题气泡图 ===")
try:
    import pyLDAvis.gensim_models
    from gensim import corpora
    from gensim.models import LdaModel
    
    dictionary = corpora.Dictionary.load('lda_dictionary.dict')
    corpus = corpora.MmCorpus('lda_corpus.mm')
    lda = LdaModel.load('lda_final.model')
    
    vis = pyLDAvis.gensim_models.prepare(lda, corpus, dictionary)
    pyLDAvis.save_html(vis, '可视化_LDA主题气泡图.html')
    print("[OK] pyLDAvis已保存: 可视化_LDA主题气泡图.html")
except Exception as e:
    print(f"pyLDAvis生成失败: {e}")

# ========== 2. 词云图 ==========
print("\n=== 词云图 ===")
try:
    from wordcloud import WordCloud
    import matplotlib.pyplot as plt
    plt.rcParams['font.sans-serif'] = ['SimSun', 'SimHei', 'Microsoft YaHei']
    plt.rcParams['axes.unicode_minus'] = False
    
    topic_labels = {0: '社区管理', 1: '违建安全', 2: '噪音扰民', 3: '小区门禁', 4: '停车管理', 5: '物业维修', 6: '垃圾环境'}
    K = len(topic_labels)
    
    os.makedirs('可视化_主题词云', exist_ok=True)
    
    for tid in range(K):
        words = lda.show_topic(tid, topn=50)
        word_freq = {w: p for w, p in words}
        label = topic_labels.get(tid, f'主题{tid}')
        
        wc = WordCloud(font_path=r'C:\Users\17907\Desktop\毕业论文最后数据\中文情感分析软件\simsun.ttc',
                       width=800, height=600, max_words=50,
                       background_color='white', random_state=42)
        wc.generate_from_frequencies(word_freq)
        
        fig, ax = plt.subplots(figsize=(10, 7))
        ax.imshow(wc, interpolation='bilinear')
        ax.axis('off')
        ax.set_title(f'{label}', fontsize=16)
        plt.tight_layout()
        plt.savefig(f'可视化_主题词云/主题{tid}_{label}.png', dpi=200, bbox_inches='tight')
        plt.close()
        print(f"  主题{tid} {label}: 词云已保存")
except Exception as e:
    print(f"词云生成失败: {e}")

# ========== 3. 主题共现网络 -> Gephi ==========
print("\n=== 主题共现网络 -> Gephi ===")
try:
    import networkx as nx
    
    df = pd.read_excel('12345_主题分析结果.xlsx')
    prob_cols = [c for c in df.columns if '_概率' in c]
    
    if len(prob_cols) >= 7:
        # 计算主题间相关性
        corr_matrix = df[prob_cols].corr()
        
        # 构建网络
        G = nx.Graph()
        
        # 添加节点
        topic_labels_short = {0: '社区管理', 1: '违建安全', 2: '噪音扰民', 
                              3: '小区门禁', 4: '停车管理', 5: '物业维修', 6: '垃圾环境'}
        for i in range(len(prob_cols)):
            label = topic_labels_short.get(i, f'主题{i}')
            G.add_node(i, label=label, size=df[df['主主题'] == i].shape[0])
        
        # 添加边（相关性>0.2）
        for i in range(len(prob_cols)):
            for j in range(i+1, len(prob_cols)):
                w = corr_matrix.iloc[i, j]
                if abs(w) > 0.2:
                    G.add_edge(i, j, weight=round(abs(w), 3))
        
        # 导出GEXF
        nx.write_gexf(G, '主题网络.gexf')
        print(f"[OK] Gephi网络已导出: 主题网络.gexf")
        print(f"  节点: {G.number_of_nodes()}, 边: {G.number_of_edges()}")
        print("  在Gephi中打开: File -> Open -> 主题网络.gexf")
        
except Exception as e:
    print(f"Gephi导出失败: {e}")

print("\n" + "=" * 60)
print("[OK] S10 LDA可视化+Gephi导出完成！")
print("=" * 60)
