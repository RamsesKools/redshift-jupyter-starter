# Laptop setup

What you need installed before `uv sync` in the [README](README.md) works, and where to get it.

## Prerequisites

- **git**, to clone the repo.
- **uv**, which manages the Python version, the virtual environment and the dependencies. See
  below.
- **AWS CLI v2**, configured for SSO against the account that holds the Redshift cluster. The
  Data API route (`redshift_analysis.data_api`) authenticates through this.
- **An editor with Jupyter notebook support.** VS Code with the Python and Jupyter extensions is
  the reference setup this project's skill file assumes.
- **VPN client**, only if you plan to use the direct connector route
  (`redshift_analysis.direct`). The Data API route does not need it.

## Installing uv

Full instructions: [docs.astral.sh/uv/getting-started/installation](https://docs.astral.sh/uv/getting-started/installation/).

### macOS

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Or, if you use Homebrew:

```bash
brew install uv
```

### Linux

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

### Windows

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

Restart your shell afterwards so `uv` is on `PATH`, then confirm with `uv --version`.

## AWS CLI and SSO

Configure a profile once with `aws configure sso`, following the prompts for your start URL and
region. After that, `aws login` (or `aws sso login`) refreshes the session whenever it expires -
this needs a browser, so it cannot be run by an agent on your behalf.

## Next

Follow the [README](README.md#setup) from `uv sync` onward.
