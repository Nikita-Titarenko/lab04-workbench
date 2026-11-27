from __future__ import annotations

import argparse

from app.env import load_env_file

load_env_file()


def main() -> None:
    parser = argparse.ArgumentParser(description="UI launcher")
    parser.add_argument("--ui", choices=["streamlit", "gradio"], default="streamlit")
    args = parser.parse_args()

    if args.ui == "gradio":
        from ui.gradio.app import launch_gradio

        launch_gradio()
        return

    # Streamlit UI should normally be started via `streamlit run streamlit_app.py`.
    from streamlit_app import main as streamlit_main

    streamlit_main()


if __name__ == "__main__":
    main()
