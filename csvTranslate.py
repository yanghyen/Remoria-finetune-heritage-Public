import time
import pandas as pd
from openai import OpenAI

# OpenAI 클라이언트 초기화
client = OpenAI(api_key="")

# CSV 읽기
df = pd.read_csv("khs3_data/khs_exact_caption.csv", index_col=False)
# 중복 제거해서 한 번만 번역할 캡션 리스트
unique_captions = df['caption'].dropna().unique()

# 한글 → 영어 번역 사전
translation_map = {}

for i, caption in enumerate(unique_captions, 1):
    if caption.strip() == "":
        translation_map[caption] = ""
        continue
    
    try:
        print(f"[{i}/{len(unique_captions)}] Translating: {caption}")
        
        prompt = (
            "Translate the following Korean text to English. "
            "Always use the same translation for the same word:\n\n"
            f"{caption}"
        )
        
        response = client.chat.completions.create(
            model="gpt-4.1-mini",
            messages=[{"role": "user", "content": prompt}]
        )
        
        translated = response.choices[0].message.content.strip()
        translation_map[caption] = translated
        
        print(f"  -> Translated: {translated}\n")
        time.sleep(0.5)
    
    except Exception as e:
        print(f"Error translating '{caption}': {e}")
        translation_map[caption] = None

# 번역된 값으로 caption 덮어쓰기
df['caption'] = df['caption'].map(lambda x: translation_map.get(x, x))

# CSV 저장
df.to_csv("khs3_data/khs_exact_caption_translated.csv", index=False)
print("Translation completed!")