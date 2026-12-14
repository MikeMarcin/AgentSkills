# CLI setup

On macOS, install the BetterPullReview desktop app in `/Applications` (or
`~/Applications`) and invoke its CLI directly:

```text
/Applications/BetterPullReview.app/Contents/MacOS/bpr tour capabilities --json
```

For interactive terminal use, the user may add that directory to `PATH`
(`export PATH="/Applications/BetterPullReview.app/Contents/MacOS:$PATH"`).
Never edit shell startup files or create symlinks on the user's behalf. GUI
agents may not inherit terminal `PATH`; keep the locator's returned absolute
executable path throughout the session.

The `agent-free` app includes `bpr`; `agent-free-automation-off` does not.
Windows and Linux keep their separately recorded native qualification limits —
a macOS package proves nothing about them. See the product's
`docs/development/tour-cli.md` for first-run profiles and sign-in.

Developer fallback from a source checkout:

```text
cmake --preset tour-cli
cmake --build --preset tour-cli
cmake --install build/tour-cli --component TourCLI --prefix "$HOME/.local/opt/bpr-tour-cli"
"$HOME/.local/opt/bpr-tour-cli/bin/bpr" tour capabilities --json
```

This is a developer fallback, not a separate CLI release promise. A missing or
incompatible executable never permits another publisher.
