from huggingface_hub import HfApi
from datasets import Dataset, Image
import pandas as pd
import os

# --------------------------------------------------
# 1. 기본 설정
# --------------------------------------------------
api = HfApi()
repo_id = "yanghyen/khs1-dataset"   # Hugging Face username/repo 형식
folder_path = "./khs3_data"
csv_path = os.path.join(folder_path, "khs_exact_caption_translated.csv")

# --------------------------------------------------
# 2. 레포 확인 후 없으면 생성
# --------------------------------------------------
try:
    api.repo_info(repo_id, repo_type="dataset")
    print("✅ Repo already exists on Hugging Face Hub")
except Exception:
    api.create_repo(repo_id=repo_id, repo_type="dataset", private=False)
    print("✅ Repo created on Hugging Face Hub")

# --------------------------------------------------
# 3. 폴더 업로드 (이미지 + CSV 같이)
# --------------------------------------------------
api.upload_folder(
    folder_path=folder_path,
    repo_id=repo_id,
    repo_type="dataset"
)
print("📂 Folder uploaded to Hugging Face Hub")

# --------------------------------------------------
# 4. CSV → Dataset 변환
# --------------------------------------------------
# ⚠️ 인코딩 문제 있을 경우 encoding="cp949"로 변경
df = pd.read_csv(csv_path, encoding="utf-8")

# 경로 정리 (윈도우 경로 구분자 문제 방지)
df["image"] = df["image"].apply(lambda x: x.replace("\\", "/"))

# Dataset 생성
ds = Dataset.from_pandas(df, preserve_index=False)

# image 컬럼을 Hugging Face의 Image() 타입으로 캐스팅
ds = ds.cast_column("image", Image())

print("🖼️ Dataset preview:", ds[0])

# --------------------------------------------------
# 5. Dataset 허브에 푸시
# --------------------------------------------------
ds.push_to_hub(repo_id)
print(f"🚀 Dataset pushed to https://huggingface.co/datasets/{repo_id}")

