from huggingface_hub import snapshot_download

if __name__=="__main__":
    snapshot_download("sentence-transformers/all-MiniLM-L6-v2",
                      revision="c9745ed1d9f207416be6d2e6f8de32d1f16199bf",
                      allow_patterns=["*.json","*.txt","model.safetensors","1_Pooling/*"])
