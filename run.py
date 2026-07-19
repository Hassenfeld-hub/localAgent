import subprocess
import sys


def main():
    subprocess.run(
        [sys.executable, "-m", "streamlit", "run", "app/ui_streamlit.py",
         "--server.headless", "true", "--server.port", "8501"],
        check=False,
    )


if __name__ == "__main__":
    main()