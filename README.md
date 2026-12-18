# casepack

Check that a game investigation ships with all its evidence files.

```console
$ python casepack.py case.json
1 evidence entries ready
```

A manifest has a `title` and a list of `evidence` entries. Each entry has
an `id`, a `kind` (`document`, `image`, or `audio`) and a local `file`.
Audio also needs a `transcript` pointing to a text or Markdown file.
Paths start beside the manifest. Symlinks and parent paths are rejected.

It checks references, not file contents or the logic of your puzzle.
Exit codes: 0 ready, 1 missing or invalid evidence, 2 invalid manifest.

Python 3.10+. Run tests with `python -m unittest -v`.
