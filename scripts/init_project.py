from _bootstrap import ROOT  # noqa: F401
import argparse

from resume_pointers.init_project import initialize_local_workspace


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Initialize or reconfigure the local Resume Pointers workspace.")
    parser.add_argument("--interactive", action="store_true", help="Prompt for output directory and source paths.")
    parser.add_argument("--reconfigure", action="store_true", help="Reconfigure config/config.json even if it already exists.")
    args = parser.parse_args()

    for line in initialize_local_workspace(interactive=args.interactive, reconfigure=args.reconfigure):
        print(line)
