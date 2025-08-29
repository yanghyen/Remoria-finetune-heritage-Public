from huggingface_hub import HfApi

api = HfApi()
api.delete_repo(
    repo_id="yanghyen/khs1-exact-dataset",
    repo_type="dataset",
    token=""
)
