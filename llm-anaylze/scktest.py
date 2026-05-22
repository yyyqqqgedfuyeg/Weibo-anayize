import jieba
import pandas as pd
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.decomposition import LatentDirichletAllocation

# 1. 加载你爬取的微博数据 (假设已经有 text 列)
df = pd.DataFrame({"text": ["武大撤销肖某某记过处分，未发现杨某某学术不端。", "新人新气象，这处理结果还算比较平和。"]})

# 2. 中文分词处理
def chinese_word_cut(text):
    # 实际项目中建议加入停用词表(stopwords)，过滤掉"的、了、是"等无意义词汇
    return " ".join(jieba.cut(str(text)))

df['cut_text'] = df['text'].apply(chinese_word_cut)

# 3. 将文本转化为词频矩阵
tf_vectorizer = CountVectorizer(max_df=0.9, min_df=1)
tf = tf_vectorizer.fit_transform(df['cut_text'])

# 4. 训练 LDA 机器学习模型 (假设我们要挖掘出 2 个核心主题)
lda = LatentDirichletAllocation(n_components=2, random_state=42)
lda.fit(tf)

# 5. 输出每个主题下最具代表性的核心关键词
feature_names = tf_vectorizer.get_feature_names_out()
print("--- LDA 挖掘出的核心主题 ---")
for topic_idx, topic in enumerate(lda.components_):
    top_words = " ".join([feature_names[i] for i in topic.argsort()[:-6:-1]])
    print(f"主题 {topic_idx + 1} 核心词: {top_words}")