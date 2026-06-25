# -*- coding: utf-8 -*-
"""
S03: LDA训练与评估
- 读取分词结果 → 构建词典 + 语料
- 训练K=5~19（步长2）模型
- 计算Perplexity + Coherence Score
- 自动推荐最优K
"""
import pandas as pd
import numpy as np
import os, warnings, sys
warnings.filterwarnings('ignore')

WORK_DIR = r'C:\Users\17907\Desktop\copilot毕业论文'
os.chdir(WORK_DIR)


def main():
    # ========== 1. 读取分词结果 ==========
    print("=" * 60)
    print("读取分词结果...")
    print("=" * 60)
    df = pd.read_csv('12345_分词结果.csv', encoding='utf-8-sig')
    print(f"读取文档数: {len(df)}")
    df = df[df['分词结果'].notna() & (df['分词结果'].str.strip() != '')]
    print(f"有效文档数: {len(df)}")
    texts = [text.split() for text in df['分词结果']]

    # ========== 2. 构建词典和语料 ==========
    from gensim import corpora
    from gensim.models import LdaModel, CoherenceModel

    print("\n构建词典和语料...")
    dictionary = corpora.Dictionary(texts)
    print(f"初始词典大小: {len(dictionary)}")
    dictionary.filter_extremes(no_below=5, no_above=0.6)
    dictionary.compactify()
    print(f"过滤后词典大小: {len(dictionary)}")
    corpus = [dictionary.doc2bow(text) for text in texts]
    print(f"语料文档数: {len(corpus)}")
    dictionary.save('lda_dictionary.dict')
    corpora.MmCorpus.serialize('lda_corpus.mm', corpus)
    print("[OK] 词典和语料已保存")

    # ========== 3. 训练不同K值 ==========
    print("\n" + "=" * 60)
    print("训练不同K值模型 (K=5~19, 步长2)")
    print("=" * 60)
    topic_range = range(5, 21, 2)
    results = []

    for k in topic_range:
        print(f"\nK={k} ...", end=' ')
        sys.stdout.flush()

        # 训练模型
        lda = LdaModel(corpus=corpus, id2word=dictionary, num_topics=k,
                       random_state=42, passes=20, iterations=200,
                       alpha='auto', eta='auto')

        # Perplexity
        perp = lda.log_perplexity(corpus)

        # Coherence (c_v)
        cm = CoherenceModel(model=lda, texts=texts, dictionary=dictionary, coherence='c_v')
        coherence = cm.get_coherence()

        print(f"Perplexity={perp:.2f}, Coherence={coherence:.4f}")

        results.append({'K': k, 'Perplexity': perp, 'Coherence': coherence})
        lda.save(f'lda_model_K{k}.model')

    # ========== 4. 评估结果汇总 ==========
    eval_df = pd.DataFrame(results)
    eval_df.to_excel('LDA_主题数评估.xlsx', index=False)

    print("\n" + "=" * 60)
    print("评估结果汇总")
    print("=" * 60)
    print(eval_df.to_string(index=False))

    # Coherence最优K
    best_idx = eval_df['Coherence'].idxmax()
    best_k = int(eval_df.loc[best_idx, 'K'])
    best_coherence = eval_df.loc[best_idx, 'Coherence']

    print(f"\n推荐最优K = {best_k} (Coherence={best_coherence:.4f})")
    print("\nK值选择指南:")
    print("  Coherence > 0.4 可接受")
    print("  Coherence > 0.5 良好")
    print("  Coherence > 0.6 优秀")

    # 打印所有Coherence
    print("\n所有K值 Coherence Score:")
    for _, row in eval_df.iterrows():
        flag = " <<<" if int(row['K']) == best_k else ""
        print(f"  K={int(row['K']):2d}: Perplexity={row['Perplexity']:.2f}, Coherence={row['Coherence']:.4f}{flag}")

    print(f"\n[OK] 评估结果已保存: LDA_主题数评估.xlsx")
    print(f"[OK] 推荐K={best_k}，接下来运行 S04_LDA最终模型.py 训练最终模型")


if __name__ == '__main__':
    main()
