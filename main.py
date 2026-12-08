import os
import shutil


def main():
    out = os.path.join(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"), "entry.png")
    src = os.path.join(os.path.dirname(os.path.abspath(__file__)), "keyframes.jpg")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    shutil.copyfile(src, out)
    print(out)


if __name__ == "__main__":
    main()
