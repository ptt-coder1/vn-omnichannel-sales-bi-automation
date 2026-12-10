"""
Download real Vietnamese e-commerce / Shopee reference datasets from GitHub
to benchmark distributions, pricing, discounts, and realistic data dirtiness.
"""
import os
import json
import requests

OUT_DIR = r"d:\tam\sales_vn_pipeline\reference_github"
os.makedirs(OUT_DIR, exist_ok=True)

HEADERS = {"User-Agent": "sales-vn-pipeline-benchmark/1.0"}


def download_file(url: str, dest_path: str) -> bool:
    try:
        r = requests.get(url, headers=HEADERS, timeout=30)
        r.raise_for_status()
        with open(dest_path, "wb") as f:
            f.write(r.content)
        size_kb = os.path.getsize(dest_path) / 1024
        print(f"[OK] Downloaded {os.path.basename(dest_path)} ({size_kb:.1f} KB)")
        return True
    except Exception as e:
        print(f"[WARN] Failed {url}: {e}")
        return False


def inspect_and_download_repo(owner: str, repo: str, max_files: int = 3):
    api_url = f"https://api.github.com/repos/{owner}/{repo}/contents"
    try:
        r = requests.get(api_url, headers=HEADERS, timeout=20)
        r.raise_for_status()
        items = r.json()
        print(f"[INFO] Repo {owner}/{repo} root items: {[i['name'] for i in items]}")
        downloaded = 0
        for item in items:
            if item["type"] == "file" and item["name"].lower().endswith((".csv", ".json", ".xlsx")):
                if downloaded >= max_files:
                    break
                dest = os.path.join(OUT_DIR, f"{repo}__{item['name']}")
                if download_file(item["download_url"], dest):
                    downloaded += 1
            elif item["type"] == "dir" and item["name"].lower() in ("data", "dataset", "datasets", "csv"):
                sub = requests.get(item["url"], headers=HEADERS, timeout=20)
                if sub.ok:
                    for sitem in sub.json():
                        if sitem["type"] == "file" and sitem["name"].lower().endswith((".csv", ".json")):
                            if downloaded >= max_files:
                                break
                            dest = os.path.join(OUT_DIR, f"{repo}__{sitem['name']}")
                            if download_file(sitem["download_url"], dest):
                                downloaded += 1
    except Exception as e:
        print(f"[WARN] Could not inspect {owner}/{repo}: {e}")


def main():
    # 1. Direct Shopee products CSV from luminati-io/Free-datasets
    download_file(
        "https://raw.githubusercontent.com/luminati-io/Free-datasets/main/shopee-products.csv",
        os.path.join(OUT_DIR, "shopee-products.csv"),
    )
    # 2. Inspect Vietnamese e-commerce repos on GitHub
    inspect_and_download_repo("phuonglt26", "Vietnamese-E-commerce-Dataset", max_files=3)
    inspect_and_download_repo("rebrowser", "shopee-dataset", max_files=2)


if __name__ == "__main__":
    main()
