from __future__ import annotations

import argparse
import os
import zipfile
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import urlretrieve

BASE_URL = "https://mind201910small.blob.core.windows.net/release"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", choices=["small", "large"], default="small")
    parser.add_argument(
        "--base-url",
        default=os.getenv("MIND_BASE_URL", BASE_URL),
        help="Base URL for MIND zip files. Can be a mirror or signed URL prefix.",
    )
    parser.add_argument(
        "--train-url",
        default=os.getenv("MIND_TRAIN_URL"),
        help="Override exact train zip URL.",
    )
    parser.add_argument(
        "--dev-url",
        default=os.getenv("MIND_DEV_URL"),
        help="Override exact dev zip URL.",
    )
    return parser.parse_args()


def download(url: str, target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    print(f"Downloading {url}")
    try:
        urlretrieve(url, target)
    except HTTPError as exc:
        if exc.code == 409:
            raise RuntimeError(
                "MIND blob public access is disabled (HTTP 409). "
                "Use --train-url/--dev-url with signed or mirror links, "
                "or set MIND_TRAIN_URL/MIND_DEV_URL."
            ) from exc
        raise


def unzip(path: Path, out_dir: Path) -> None:
    with zipfile.ZipFile(path, "r") as zf:
        zf.extractall(out_dir)


def main() -> None:
    args = parse_args()
    if args.dataset == "small":
        train_name, dev_name = "MINDsmall_train.zip", "MINDsmall_dev.zip"
    else:
        train_name, dev_name = "MINDlarge_train.zip", "MINDlarge_dev.zip"

    train_url = args.train_url or f"{args.base_url.rstrip('/')}/{train_name}"
    dev_url = args.dev_url or f"{args.base_url.rstrip('/')}/{dev_name}"
    files = [(train_name, train_url), (dev_name, dev_url)]

    for name, url in files:
        zip_path = Path("data/raw") / name
        out_dir = Path("data/raw") / name.replace(".zip", "")
        if not zip_path.exists():
            download(url, zip_path)
        if not out_dir.exists():
            unzip(zip_path, out_dir)
        print(f"Ready: {out_dir}")


if __name__ == "__main__":
    main()
