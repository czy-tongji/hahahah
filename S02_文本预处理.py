# -*- coding: utf-8 -*-
"""
S02: 文本预处理
- 用jieba对投诉文本进行分词
- 去停用词
- 保留有意义的词性（名词、动词、形容词）
- 输出分词结果供LDA使用
"""
import pandas as pd
import jieba
import jieba.posseg as pseg
import re
import os
import warnings
warnings.filterwarnings('ignore')

WORK_DIR = r'C:\Users\17907\Desktop\copilot毕业论文'
os.chdir(WORK_DIR)
DATA_FILE = '！0604 0529 12345_100m范围内全数据.xlsx'

# ========== 1. 读取数据 ==========
df = pd.read_excel(DATA_FILE)
print(f"总样本数: {len(df)}")

# 确定文本列和坐标列
text_col = '问题描述' if '问题描述' in df.columns else '文本'
print(f"使用文本列: {text_col}")

# 确定坐标列
coord_candidates_lng = [c for c in df.columns if 'lng' in c.lower() or '经度' in c]
coord_candidates_lat = [c for c in df.columns if 'lat' in c.lower() or '纬度' in c]
lng_col = '新的84lng' if '新的84lng' in coord_candidates_lng else (coord_candidates_lng[0] if coord_candidates_lng else None)
lat_col = '新的84lat' if '新的84lat' in coord_candidates_lat else (coord_candidates_lat[0] if coord_candidates_lat else None)
print(f"使用坐标列: {lng_col}, {lat_col}")

# ========== 2. 加载停用词表 ==========
stopwords_file = r'C:\Users\17907\Desktop\毕业论文最后数据\中文情感分析软件\支持文件-停用词.txt'
stopwords = set()
if os.path.exists(stopwords_file):
    with open(stopwords_file, 'r', encoding='utf-8') as f:
        for line in f:
            word = line.strip()
            if word:
                stopwords.add(word)
    print(f"加载停用词: {len(stopwords)} 个")
else:
    print("未找到停用词文件，使用默认停用词列表")
    base_stopwords = ['的', '了', '在', '是', '我', '有', '和', '就', '不', '人', '都', '一',
                      '一个', '上', '也', '很', '到', '说', '要', '去', '你', '会', '着',
                      '没有', '看', '好', '自己', '这', '他', '她', '它', '们', '那', '些']
    stopwords.update(base_stopwords)

# ========== 添加12345工单模板停用词 ==========
# 这些词是12345话务模板通用词，非投诉内容
template_stopwords = [
    '市民', '来电', '反映', '上述', '地址', '诉求', '希望', '管理', '部门',
    '核实', '回复', '保密', '信息', '告知', '联系', '电话', '无需', '情况',
    '问题', '表示', '目前', '进行', '相关', '附件', '详见', '已经', '通过',
    '需要', '处理', '解决', '要求', '针对', '关于', '予以', '给予', '工作',
    '人员', '可以', '如果', '没有', '因为', '但是', '所以', '之后', '之前',
    '时候', '现在', '已经', '同时', '结果', '单位', '据', '称', '其', '该',
    '此', '及', '与', '等', '从', '被', '将', '为', '所', '因', '由', '于',
    '向', '对', '把', '让', '在', '到', '给', '以', '按', '照', '通过',
    '是否', '如何', '什么', '怎么', '多少', '哪些', '何时', '何处',
    '市民', '先生', '女士', '来电人', '反映人', '举报人',
    '表示', '认为', '觉得', '建议', '意见',
    '由于', '因此', '从而', '以便', '以免',
    '高度', '非常', '极其', '十分', '很', '较', '较之',
    '有关', '关于', '对于', '按照', '根据', '依据',
]
stopwords.update(template_stopwords)
print(f"添加模板停用词: {len(template_stopwords)} 个")
print(f"总停用词: {len(stopwords)} 个")

# ========== 3. 加载自定义词典 ==========
custom_dict = r'C:\Users\17907\Desktop\毕业论文最后数据\中文情感分析软件\支持文件-自定义词库.txt'
if os.path.exists(custom_dict):
    jieba.load_userdict(custom_dict)
    print(f"加载自定义词典: {custom_dict}")
else:
    print("未找到自定义词典，跳过")

# 添加曹杨新村相关的地名/专有名词到jieba词典
for word in ['曹杨新村', '曹杨', '曹阳新村', '曹阳', '普陀区', '兰溪路', '枫桥路', '杏山路', '梅岭南路']:
    jieba.add_word(word)

# ========== 4. 分词函数 ==========
# 保留的词性：名词(n)、动词(v)、形容词(a)、成语(l)、习语(i)
KEEP_POS = {'n', 'v', 'a', 'l', 'i', 'vn', 'vd', 'an', 'ng', 'vg', 'ns', 'nr', 'nt', 'nz'}

def clean_text(text):
    """清洗文本：去除特殊符号、英文字母、数字"""
    text = str(text)
    text = re.sub(r'[【】\u3000\s+]', '', text)
    text = re.sub(r'[a-zA-Z]', '', text)
    text = re.sub(r'[：；，。！？、…·""\'\'【】《》（）——-]', '', text)
    return text

def tokenize(text):
    """分词并过滤"""
    text = clean_text(text)
    if not text or len(text) < 2:
        return ''
    words = []
    for word, flag in pseg.cut(text):
        if len(word) < 2:
            continue
        if word.lower() in stopwords:
            continue
        if flag not in KEEP_POS:
            continue
        if re.match(r'^\d+$', word):
            continue
        words.append(word)
    return ' '.join(words)

# ========== 5. 执行分词 ==========
print("\n正在分词（请耐心等待...）")
df['分词结果'] = df[text_col].apply(tokenize)

# 统计分词结果
word_counts = df['分词结果'].str.split().str.len()
print(f"分词后平均词数: {word_counts.mean():.1f}")
print(f"分词后最大词数: {word_counts.max()}")
print(f"分词后最小词数: {word_counts.min()}")
print(f"空分词文档数: {(word_counts == 0).sum()}")

# 显示样本
print("\n=== 分词样本 ===")
for i in range(min(5, len(df))):
    if word_counts.iloc[i] > 0:
        print(f"\n原文: {str(df[text_col].iloc[i])[:80]}...")
        print(f"分词: {df['分词结果'].iloc[i][:150]}")

# ========== 6. 保存预处理结果 ==========
output_cols = [text_col, '分词结果']
for c in ['投诉情绪', '案件大类', '案件小类', '时间']:
    if c in df.columns:
        output_cols.append(c)
if lng_col and lng_col not in output_cols:
    output_cols.append(lng_col)
if lat_col and lat_col not in output_cols:
    output_cols.append(lat_col)

output_file = '12345_分词结果.csv'
df_filtered = df[output_cols].copy()
df_filtered.to_csv(output_file, index=False, encoding='utf-8-sig')

print(f"\n[OK] 分词结果已保存到: {output_file}")
effective = (word_counts > 0).sum()
print(f"有效文档: {effective} / {len(df)} ({effective/len(df)*100:.1f}%)")
print("\nS02 完成！接下来可以运行 S03_LDA训练与评估.py")
