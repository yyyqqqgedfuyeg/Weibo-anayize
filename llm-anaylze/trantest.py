from transformers import pipeline
import torch

device = 0 if torch.cuda.is_available() else -1
save_path = r"E:\LLLMmodel\Chinese-Emotion"

# 纯本地加载
emotion_classifier = pipeline(
    "text-classification",
    model=save_path,
    tokenizer=save_path,
    device=device
)

# 测试
complex_text = "武大通报图书馆事件调查复核情况：武大撤销肖某某记过处分，未发现杨某某学位论文有学术不端行为...如果杨某媛不是脑子有病，她就该烧高香了。"
result = emotion_classifier(complex_text[:512])

print(f"\n文本内容: {complex_text[:30]}...")
print(f"情绪分析结果: {result}")