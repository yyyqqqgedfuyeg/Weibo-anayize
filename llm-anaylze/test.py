import os
# 模型保存到 D 盘
os.environ["HF_HOME"] = r"E:\LLLMmodel\huggingface_models"

import torch
from transformers import AutoTokenizer, AutoModelForSequenceClassification

# ===================== 配置 =====================
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
model_name = "IDEA-CCNL/Erlangshen-Roberta-110M-Sentiment"

# 加载模型（只加载一次）
tokenizer = AutoTokenizer.from_pretrained(model_name)
model = AutoModelForSequenceClassification.from_pretrained(model_name).to(device)

# ===================== 情感分析测试 =====================
def sentiment_analysis(text):
    inputs = tokenizer(text, return_tensors="pt", truncation=True).to(device)
    
    with torch.no_grad():
        outputs = model(**inputs)
    
    pred = torch.argmax(outputs.logits, dim=1).item()
    return "✅ 正面" if pred == 1 else "❌ 负面"

# ===================== 运行测试 =====================
if __name__ == "__main__":
    print(f"✅ 使用设备: {device}")
    print("="*50)

    # 测试句子
    test_texts = [
        "武大女生被质疑学术不端何时查图书馆事件对男生的处分是否轻率武大图书馆事件——善造舆论的她，正被舆论反噬】不符合性骚扰构成要件！7月25日，“武汉大学图书馆男生涉嫌性骚扰”一事有了最新进展。一纸判决，将当事女生推上了风口浪尖。为什么舆论对女生揪住不放？因为她一错再错"
    ]

    for text in test_texts:
        result = sentiment_analysis(text)
        print(f"文本：{text}")
        print(f"情感：{result}\n")