# Environment Setup

What you need installed before `uv sync` in the [README](README.md) works, and where to get it.

## Laptop Prerequisites

- **git**, to clone the repo.
- **uv**, which manages the Python version, the virtual environment and the dependencies.
  See below.
- **AWS CLI v2**, configured for SSO against the account that holds the Redshift cluster.
  The Data API route (`redshift_analysis.data_api`) authenticates through this.
- **An editor with Jupyter notebook support.**
  VS Code with the Python and Jupyter extensions is the reference setup this project's skill file assumes.
- **Network access to the cluster** (VPN, private network, or other direct connectivity), only if you plan to use the direct connector route (`redshift_analysis.direct`).
  The Data API route does not need it.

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

Configure a profile once with `aws configure sso`, following the prompts for your start URL and region.
After that, `aws login` (or `aws sso login`) refreshes the session whenever it expires - this needs a browser, so it cannot be run by an agent on your behalf.

## IAM permissions for the SSO session (Data API route)

The SSO role your profile assumes needs, at minimum:

- `redshift-data:ExecuteStatement`, `DescribeStatement`, `GetStatementResult`, `CancelStatement` - the four calls `redshift_analysis.data_api` makes.
- `secretsmanager:GetSecretValue`, scoped to the `REDSHIFT_DATA_API_<TARGET>_SECRET_ARN` secret(s) for ACC and PRD.
  The Data API resolves database credentials from the secret on the caller's behalf, so this permission belongs to your IAM identity, not to Redshift.
- If a target is configured with `REDSHIFT_DATA_API_<TARGET>_DB_USER` instead of a secret ARN, the Data API resolves temporary IAM credentials for that database user, so the role also needs `redshift:GetClusterCredentials` scoped to that cluster and database user.
  This is a separate variable from the direct route's `DB_USER` below, which is a plain database login, not IAM.

Scope all of the above to the specific cluster/workgroup and secret ARNs rather than granting account-wide access - especially for PRD, since the point of the target prefix split in `.env` is to keep ACC and PRD access separable.

## Permissions for the direct connection route

`redshift_analysis.direct` authenticates with a plain database username and password (`DB_USER` / `DB_PASSWORD`), not IAM - so there's no AWS-side permission for this route.
What it does need:

- **Network reachability**: a working network path to the cluster (VPN, private network, peering, or similar), and a security group on the cluster that allows inbound traffic on port 5439 from that network's CIDR range.
- **A native Redshift database grant**: the `DB_USER` account needs `USAGE` on the schema(s) you query and `SELECT` on the tables/views in them, granted inside the database itself (`GRANT SELECT ON ...`), not via IAM policy.

## One-time AWS setup (account/cluster admin)

This part isn't done per-laptop - someone with admin access to the AWS account and the Redshift cluster sets it up once, before anyone can point `.env` at ACC or PRD.

**Secrets Manager:**

- Create a secret per target (ACC, PRD) holding the database credentials, ideally via "Store a new secret" > "Credentials for Redshift cluster" in the console so it's auto-associated with the cluster.
  A manually-created secret needs `username` and `password` keys at minimum.
- Associate the secret with the cluster or workgroup (cluster settings > associated secrets) so the Data API can resolve it without also needing `redshift:GetClusterCredentials`.
- Note the resulting ARN - that's what goes in `REDSHIFT_DATA_API_<TARGET>_SECRET_ARN`.

**Redshift database:**

- The cluster or serverless workgroup and the target database must already exist and match `REDSHIFT_DATA_API_<TARGET>_DATABASE` (or `DB_NAME` for the direct route).
- A database user matching the secret's `username` (or `DB_USER` for the direct route) needs to exist, created with `CREATE USER ... PASSWORD ...` if it doesn't already.
- Grant that user least-privilege read access: `USAGE` on the schemas it needs plus `SELECT` on the tables/views in them.
  If it will also use scratch tables per the [README's safety note](README.md#safety), grant `CREATE` on that scratch schema too - nothing wider.

## Only one Redshift database?

The ACC/PRD split is a naming convention, not a hard requirement - the code only recognizes the literal target names `ACC` and `PRD`, defaulting to `ACC` when none is given.
If you only have one database, set it up as `ACC` (create the `REDSHIFT_DATA_API_ACC_*` variables, or `DB_USER`/`DB_PASSWORD`/`DB_NAME` for the direct route) and skip PRD entirely - there is no need to create a second secret, IAM scope, or `.env` entry for a target you don't use.

## Next

Follow the [README](README.md#setup) from `uv sync` onward.
