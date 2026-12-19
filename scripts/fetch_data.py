import os, sys, vidyut
target = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "vidyut-data")
if os.path.isdir(target):
    print("Already present:", target); sys.exit(0)
os.makedirs(os.path.dirname(target), exist_ok=True)
vidyut.download_data(target)
print("Downloaded ->", target)
