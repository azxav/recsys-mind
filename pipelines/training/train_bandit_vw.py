from __future__ import annotations

import shutil
import subprocess
from pathlib import Path


def write_vw_data(path: Path) -> None:
    lines = [
        "1:0.2:0.2 |u device=mobile tod=morning |a action=A2",
        "2:0.1:0.2 |u device=desktop tod=evening |a action=A1",
        "3:0.0:0.2 |u device=mobile tod=night |a action=A3",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    out_dir = Path("data/models")
    out_dir.mkdir(parents=True, exist_ok=True)
    train_file = out_dir / "bandit_train.vw"
    write_vw_data(train_file)

    vw_bin = shutil.which("vw")
    model_file = out_dir / "bandit.model"
    if not vw_bin:
        print("VW binary not found; generated training file only.")
        return

    cmd = [vw_bin, "--cb_explore", "5", "--epsilon", "0.05", "-d", str(train_file), "-f", str(model_file)]
    subprocess.run(cmd, check=True)
    print(f"Saved {model_file}")


if __name__ == "__main__":
    main()
