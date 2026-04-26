from _bootstrap import ROOT  # noqa: F401
from resume_pointers.init_project import initialize_local_workspace


if __name__ == "__main__":
    for line in initialize_local_workspace():
        print(line)
