# Archive rehearsal

Local macOS arm64, Python 3.13.7, Git 2.50.1, Git LFS 3.8.1. Disposable local
bare remote and independent payload-skipping clones. No private project
corpus, retention change or external transfer. Reproduce with
`python3 -m unittest discover -s skills/agent-docs/tests -p test_history.py`
with Git LFS and ripgrep installed.

On the recorded retirement run, four loose files held 230 bytes. Four
separately routed ZIP volumes held 2,126 bytes. Their LFS pointers occupied
512 bytes and the current catalog 1,891 bytes. The skipped clone contained
only pointers for the volumes. The authorized three-volume workload search
read 1,607 payload bytes in 0.844 s. Verified, cached restore took 0.0018 s.
These are file counts and payload sizes, excluding Git metadata and transfer
overhead. A random sentinel changes compression slightly between runs.

The first scratch download failed because a command-line LFS storage setting
also redirected the local transfer agent. A separate disposable reader
repository resolved it. All three cases passed after the correction. The
reader found the historical term after the ordinary checkout and AgentDocs
lost it. Changed source, a loose incoming link, a simulated active grace
period, archive corruption, unsafe paths and a later restore collision
each refused the affected action. The test applied only the separate
fixture deletion diff. A second generation repacked four volumes into three
without changing the old version or path lookup. No case measured remote
resilience or production failure rates.

## Codec decision

A separate one-run comparison used one 151,710-byte synthetic text member
with 2,000 repetitive CPU observations. Python zipfile DEFLATE yielded 8,308
bytes in 1.06 ms and extracted in 0.75 ms. Optional py7zr 1.1.4 yielded
3,207 bytes in 61.99 ms and extracted in 161.38 ms. Both round trips matched
the original bytes. Use ZIP for this rehearsal because it supports bounded
direct member inspection using the Python standard library. The smaller
7z output needs another dependency and was slower in this fixture. Other
operating systems and representative corpora remain unmeasured. Keep tiny
evidence loose unless search isolation itself justifies the added footprint.
