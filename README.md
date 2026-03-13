# Opaque Test Automation Framework

A comprehensive test automation framework for Opaque platform testing using Playwright and pytest, with support for multiple environments and automated reporting.

## Table of Contents

- [Overview](#overview)
- [Prerequisites](#prerequisites)
- [Quick Start](#quick-start)
- [Configuration](#configuration)
- [GitHub Workflows](#github-workflows)
  - [Sanity DEV-WESTUS Workflow](#sanity-dev-westus-workflow)
  - [Sanity CUSTOM Workflow](#sanity-custom-workflow)
- [Environment Variables](#environment-variables)
- [Local Development](#local-development)
- [CI/CD Integration](#cicd-integration)
- [Troubleshooting](#troubleshooting)

## Overview

This framework provides automated testing capabilities for the Opaque platform across multiple environments. It supports:

- **Multi-environment testing** (dev-westus, stage1, prod)
- **Dynamic URL construction** based on sandbox and tenant configurations
- **Parallel test execution** with pytest-xdist
- **Allure reporting** for comprehensive test results
- **GitHub Actions integration** for CI/CD workflows
- **Secure credential management** using SOPS and Azure Key Vault

## Prerequisites

### Required Tools

- **Nix** (for development environment management)
- **direnv** (for automatic environment activation)
- **nix-direnv** (for faster nix and direnv integration)
- **Azure CLI** (for DEV-WESTUS workflow)
- **Tailscale** (for VPN access to internal environments)

### Required Accounts & Access

1. **GitHub Account** with repository access
1. **Azure Account** (for DEV-WESTUS workflow)
1. **Tailscale Account** with access to the target sandbox
1. **Opaque Platform Credentials** (username, password, passkey)

## Quick Start

### Local Setup

1. **Install nix**

   See https://nixos.org/download

   On MacOS:

   ```bash
   sh <(curl --proto '=https' --tlsv1.2 -L https://nixos.org/nix/install)
   ```

   On Linux:

   ```bash
   sh <(curl --proto '=https' --tlsv1.2 -L https://nixos.org/nix/install) --daemon
   ```

1. **Install direnv**

   1. https://direnv.net/docs/installation.html
   1. https://direnv.net/docs/hook.html

   On MacOS:

   ```bash
   # install direnv itself
   brew install direnv
   # and then add the next line to ~/.zshrc
   eval "$(direnv hook zsh)"
   # or add the direnv plugin to your `Oh my zsh` config
   plugins=(... direnv)
   ```

   On Linux:

   ```bash
   # install direnv itself
   sudo apt-get install direnv
   # and then add the next line to ~/.bashrc
   eval "$(direnv hook bash)"
   ```

1. **Install nix-direnv**

   https://github.com/nix-community/nix-direnv

   ```bash
   nix profile install nixpkgs#nix-direnv
   ```

1. **Clone the repository**

   ```bash
   git clone git@github.com:opaque-systems/qa-test-framework.git
   cd qa-test-framework
   ```

1. **Enable direnv**

   ```bash
   direnv allow
   ```

1. **Start from the example `.env` file**

   ```bash
   cp .env.example .env
   ```

1. **Configure your environment variables** (see [Environment Variables](#environment-variables))

1. **Run tests locally**

   ```bash
   # Run sanity tests
   pytest -m sanity

   # Generate and view Allure report
   allure serve reports/allure
   ```

1. **OPTIONALLY**

   ```bash
   # install another Opaque SDK by copying it to ./sdk/ and then running
   uv add ./sdk/opaque-x.y.z-py3-none-any.whl
   ```

## Configuration

### Configuration Module

The framework uses a centralized configuration module (`config.py`) that:

- Loads environment variables from `.env` file
- Dynamically constructs URLs based on environment settings
- Validates required configurations
- Sets SDK-compatible environment variables automatically

### URL Construction Logic

The framework builds URLs dynamically based on the following pattern:

**Base URL Pattern:**

```
https://app.{SANDBOX}.{TENANT}[.client].{DOMAIN_SEGMENT}.com
```

**API URL Pattern:**

```
https://api.{SANDBOX}.{TENANT}[.client].{DOMAIN_SEGMENT}.com/{VERSION}
```

**Dataplane Domain Pattern (dev-westus only):**

```
{SANDBOX}-opaque-dev.{TENANT}.dataplane.{DOMAIN_SEGMENT}.com
```

#### URL Examples

| CLIENT_IN_PATH / URL | TRUE | FALSE |
| --- | --- | --- |
| **Base** | https://app.hegatta420.dev-westus.client.opaque-int.com | https://app.hegatta420.dev-westus.opaque-int.com |
| **API** | https://api.hegatta420.dev-westus.client.opaque-int.com/v2.5 | https://api.hegatta420.dev-westus.opaque-int.com/v2.5 |

## GitHub Workflows

### Sanity DEV-WESTUS Workflow

**Purpose:** Automated testing for DEV-WESTUS environment with encrypted credentials.

**File Location:** `.github/workflows/sanity-dev-westus.yml`

#### When to Use

- Testing against dev-westus tenant
- Uses opaque-dev organisation(so you need to make sure you setup your sandbox properly before running)
- Make sure you have setup datastores
- Using standardized dev-westus credentials (stored in SOPS)

#### Workflow Inputs

| Parameter | Required | Description | Example |
|-----------|----------|-------------|---------|
| `sandbox` | ✅ Yes | Sandbox environment name | `hegatta420` |

#### How to Run

1. **Navigate to GitHub Actions**

   - Click on "Actions" tab
   - Select "Sanity DEV-WESTUS" workflow

1. **Trigger the workflow**

   - Click "Run workflow"
   - Select branch (usually `main`)
   - Enter the sandbox name (e.g., `hegatta420`)
   - Click "Run workflow"

1. **View results**

   - Monitor the workflow run in the Actions tab
   - Check the workflow summary for Allure report link
   - Log into `https://allure.tail7029ca.ts.net/` (credentials in Bitwarden) and open the report link shown in the workflow summary.

#### Credentials Management

This workflow uses **SOPS (Secrets OPerationS)** for secure credential storage:

- Credentials are encrypted in `.github/secrets/credentials_dev.yaml`
- Decrypted at runtime using Azure Key Vault
- Automatically loaded into `.env` file during workflow execution

**Credential File Structure:**

```yaml
USERNAME: okta_user1@opaque.co
PASSWORD: password
PASSKEY: passkey
USERNAME_2: okta_user1@opaque.co
PASSWORD_2: password
PASSKEY_2: passkey
USERNAME_3: okta_user1@opaque.co
PASSWORD_3: password
PASSKEY_3: passkey
```

#### Environment Configuration

The workflow automatically sets these environment variables:

```bash
SANDBOX: <user-provided>          # From workflow input
TENANT: dev-westus                # Fixed for this workflow
VERSION: v2.5                     # Default API version
CLIENT_IN_PATH: true              # Fixed for this workflow
DOMAIN_SEGMENT: opaque-int        # Default domain
HEADLESS: true                    # Headless browser mode for CI
OPAQUE_DATAPLANE_DOMAIN: <auto>   # Auto-constructed from sandbox
```

______________________________________________________________________

### Sanity CUSTOM Workflow

**Purpose:** Flexible testing for any environment with custom parameters.

**File Location:** `.github/workflows/sanity-custom.yml`

#### When to Use

- Testing against dev-westus, stage1 or prod environments with custom configuration
- Using custom/temporary credentials
- Testing with specific version requirements
- Custom URL configurations
- Ad-hoc testing scenarios

#### Workflow Inputs

| Parameter | Required | Default | Description | Example |
|---------------------------|----------|--------------|-------------------|----------------------------------------------------------------------------|
| `sandbox` | ✅ Yes | - | Sandbox environment name | `hegatta420` |
| `tenant` | ✅ Yes | - | Target tenant environment | `dev-westus`, `stage1`, `prod` |
| `version` | ✅ Yes | `v2.5` | API version | `v2.5`, `or any other supported versions` |
| `organization` | ✅ Yes | - | Organization name | `opaque-dev`, `or any other organizations you have setup for your sandbox` |
| `client_in_path` | ✅ Yes | `true` | Include "client" in URL path | `true` or `false` |
| `domain_segment` | ✅ Yes | `opaque-int` | Domain segment | `opaque-int`, `opaque-int-test` |
| `opaque_dataplane_domain` | ✅ Yes | See below | Full dataplane domain | `hegatta420-opaque-dev.dev-westus.dataplane.opaque-int.com` |
| `user_1` | ✅ Yes | - | Primary user credentials | `username;password;passkey` |
| `user_2` | ❌ No | - | Secondary user credentials | `username;password;passkey` |
| `user_3` | ❌ No | - | Tertiary user credentials | `username;password;passkey` |

#### Parameter Details

##### `sandbox`

- **Description:** The unique identifier for your sandbox environment
- **How to obtain:**
  - Request from Opaque DevOps team
  - Check your environment provisioning email
  - Format: lowercase alphanumeric (e.g., `hegatta420`, `test-env-123`)

##### `tenant`

- **Description:** The tenant/region where your environment is deployed
- **Valid values:**
  - `dev-westus` - Development environment in West US
  - `stage1` - Staging environment
  - `prod` - Production environment
- **How to determine:** Based on your testing requirements and access level

##### `version`

- **Description:** API version to use for REST calls
- **Default:** `v2.5`
- **Common values:** `v2.5`, `v3.0`
- **How to determine:** Check API documentation or use latest stable version

##### `client_in_path`

- **Description:** Whether to include `.client` in the URL path
- **Values:**
  - `true` - URL format: `app.sandbox.tenant.client.domain.com`
  - `false` - URL format: `app.sandbox.tenant.domain.com`
- **How to determine:** Based on your environment configuration (check with DevOps)

##### `domain_segment`

- **Description:** The domain segment for URL construction
- **Default:** `opaque-int`
- **Common values:**
  - `opaque-int` - Internal/integration environments
  - `opaque-int-test` - AMA deployment
- **How to determine:** Based on environment type

##### `opaque_dataplane_domain`

- **Description:** Full dataplane domain for data operations
- **Format:** `{sandbox}-opaque-dev.{tenant}.dataplane.{domain_segment}.com`
- **Example:** `hegatta420-opaque-dev.dev-westus.dataplane.opaque-int.com`
- **How to construct:**
  ```
  {sandbox}-opaque-dev.{tenant}.dataplane.{domain_segment}.com
  ```

##### `user_1`, `user_2`, `user_3`

- **Description:** User credentials in semicolon-separated format
- **Format:** `username;password;passkey`
- **Example:** `okta_user1@pw-opaque.co;password;passkey`
- **How to obtain:**
  - Request from Opaque user management team
  - Use Okta/Auth0 provisioned accounts
  - Ensure email domain matches tenant:
    - `dev-westus`: `@pw-opaque.co`
    - `stage1`/`prod`: `@opq-stage.co`
- **Components:**
  - **username:** Full email address
  - **password:** Account password
  - **passkey:** Additional authentication key (if applicable)

#### How to Run

1. **Navigate to GitHub Actions**

   - Click on "Actions" tab
   - Select "Sanity CUSTOM" workflow

1. **Trigger the workflow**

   - Click "Run workflow"
   - Fill in all required parameters
   - Optional: Add user_2 and user_3 if multi-user testing is needed
   - Click "Run workflow"

1. **View results**

   - Monitor the workflow run in the Actions tab
   - Check the workflow summary for details and Allure report link
   - Log into `https://allure.tail7029ca.ts.net/` (credentials in Bitwarden) and open the report link shown in the workflow summary.

#### Example Configuration

**Dev-WestUS Environment:**

```yaml
sandbox: hegatta420
tenant: dev-westus
version: v2.5
client_in_path: true
domain_segment: opaque-int
opaque_dataplane_domain: hegatta420-opaque-dev.dev-westus.dataplane.opaque-int.com
user_1: okta_user1@pw-opaque.co;password;passkey
```

**Prod Environment:**

```yaml
sandbox: test-opaque2
tenant: prod
version: v2.5
client_in_path: false
domain_segment: opaque-int
opaque_dataplane_domain: test-opaque2.prod.opaque-int.com
user_1: test_user@opq-stage.co;password;passkey
```

#### Required Secrets

They should be already configured but if they are not:
Configure these in GitHub Settings → Secrets and variables → Actions:

| Secret | Purpose | How to Obtain |
|--------|---------|---------------|
| `TAILSCALE_AUTH_KEY` | VPN access to internal environments | Generate from Tailscale admin console |
| `ATTIC_TOKEN` | Nix binary cache authentication | Obtain from DevOps team |
| `OPENAI_API_KEY` | OpenAI API access (if needed) | Generate from OpenAI platform |
| `GITHUB_TOKEN` | GitHub Actions default token | Auto-provided by GitHub Actions |

______________________________________________________________________

### Sanity CUSTOM URL Workflow

**Purpose:** Run sanity tests against fully specified Frontend (FE) and Backend (BE) URLs without constructing them from sandbox/tenant/version/client-in-path.

**File Location:** `.github/workflows/sanity-custom-url.yaml`

#### When to Use

- You already have full FE/BE URLs (e.g., a custom ingress) and want to bypass URL construction.
- You want to ignore `CLIENT_IN_PATH`, `SANDBOX`, `TENANT`, and `VERSION` derivations and use direct endpoints.
- Quick checks against ad-hoc endpoints.

#### Workflow Inputs

| Parameter | Required | Description | Example |
|-----------|----------|-------------|---------|
| `fe_url` | ✅ Yes | Full Frontend URL | `https://app.example.com` |
| `be_url` | ✅ Yes | Full Backend REST URL | `https://api.example.com/v2.5` |
| `opaque_dataplane_domain` | No | Dataplane domain if needed | `my-sandbox-opaque-dev.dev-westus.dataplane.opaque-int.com` |
| `user_1`, `user_2`, `user_3` | No | Override credentials in `username;password;passkey` format | `user@example.com;password;passkey` |

#### How to Run

1. **Navigate to GitHub Actions**
   - Click on "Actions" tab
   - Select "Sanity Custom URL" workflow
1. **Trigger the workflow**
   - Click "Run workflow"
   - Enter `fe_url` and `be_url` (and optional dataplane/credentials)
   - Click "Run workflow"
1. **View results**
   - Monitor the workflow run in the Actions tab
   - Check the summary for the Allure report link
   - Log into `https://allure.tail7029ca.ts.net/` (credentials in Bitwarden) and open the report link shown in the workflow summary.

#### Local Testing with Custom URLs

- Use `.env.avalon` as an example for custom URL overrides:

```bash
OPAQUE_BASE_URL=https://app.avalon.opaque-int.com
OPAQUE_REST_URL=https://api.avalon.opaque-int.com/v2.5
CLIENT_IN_PATH=FALSE
# ... other standard creds/keys ...
```

- Copy/modify this file to your target FE/BE URLs and run tests locally as usual.

## Environment Variables

### Complete Reference

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `SANDBOX` | ✅ Yes | `release-candidate` | Sandbox environment identifier |
| `ORGANIZATION` | ❌ No | `opaque-dev` | Organization identifier |
| `TENANT` | ✅ Yes | `stage1` | Tenant/region (dev-westus, stage1, prod) |
| `VERSION` | ❌ No | `v2.5` | API version |
| `CLIENT_IN_PATH` | ❌ No | `FALSE` | Include .client in URL path |
| `DOMAIN_SEGMENT` | ❌ No | `opaque-int` | Domain segment for URL construction |
| `OPAQUE_DATAPLANE_DOMAIN` | Conditional | Auto-generated | Dataplane domain (required for dev-westus) |
| `USERNAME` | ✅ Yes | - | Primary user email |
| `PASSWORD` | ✅ Yes | - | Primary user password |
| `PASSKEY` | ✅ Yes | - | Primary user passkey |
| `USERNAME_2` | ❌ No | - | Secondary user email |
| `PASSWORD_2` | ❌ No | - | Secondary user password |
| `PASSKEY_2` | ❌ No | - | Secondary user passkey |
| `USERNAME_3` | ❌ No | - | Tertiary user email |
| `PASSWORD_3` | ❌ No | - | Tertiary user password |
| `PASSKEY_3` | ❌ No | - | Tertiary user passkey |
| `HEADLESS` | ❌ No | `false` | Run browser in headless mode |
| `BROWSER` | ❌ No | `chromium` | Browser type (chromium, firefox, webkit) |
| `TIMEOUT` | ❌ No | `30000` | Default timeout in milliseconds |
| `OPENAI_API_KEY` | Conditional | - | OpenAI API key (if AI features used) |
| `OKTA_API_URL` | Conditional | - | Okta API endpoint |
| `OKTA_API_TOKEN` | Conditional | - | Okta API authentication token |
| `OKTA_APP_ID` | Conditional | - | Okta application ID |
| `AUTH0_API_URL` | Conditional | - | Auth0 API endpoint |
| `AUTH0_CLIENT_ID` | Conditional | - | Auth0 client ID |
| `AUTH0_CLIENT_SECRET` | Conditional | - | Auth0 client secret |
| `AUTH0_ORG_ID` | Conditional | - | Auth0 organization ID |
| `AUTH0_SECONDARY_ORG_ID` | Conditional | - | Auth0 secondary organization ID |
| `DATASET_S3_ACCESS_KEY` | Conditional | - | AWS access key for S3-backed dataset tests |
| `DATASET_S3_SECRET_KEY` | Conditional | - | AWS secret key for S3-backed dataset tests |
| `DATASET_AZURE_STORAGE_CONNECTION_STRING` | Conditional | - | Azure Storage connection string for Blob/File dataset tests |

### Storage Provider Credentials

Dataset upload scenarios that pull data from cloud storage providers require the following secrets:

- **Amazon S3** tests (`test_upload_dataset_from_amazon_s3`) expect `DATASET_S3_ACCESS_KEY` and `DATASET_S3_SECRET_KEY`.
- **Azure Blob/File** tests (`test_upload_dataset_from_azure_blob`, `test_upload_dataset_from_azure_file_storage`) expect `DATASET_AZURE_STORAGE_CONNECTION_STRING`.
- **Google Cloud Storage** tests (`test_upload_dataset_from_google_cloud_storage`) expect a decrypted `tests/datasets/dataprovider/gcs_credentials.json` file.

If any of these values are missing, the related tests will automatically `pytest.skip` so the suite never hard-fails in environments where the credentials are absent.

### Example `.env` File

```bash
# Environment Configuration
SANDBOX=hegatta420
TENANT=dev-westus
VERSION=v2.5
CLIENT_IN_PATH=TRUE
DOMAIN_SEGMENT=opaque-int

# Dataplane (auto-generated if not provided for dev-westus)
OPAQUE_DATAPLANE_DOMAIN=hegatta420-opaque-dev.dev-westus.dataplane.opaque-int.com

# Primary User Credentials
USERNAME=okta_user1@pw-opaque.co
PASSWORD=password
PASSKEY=passkey

# Secondary User Credentials (optional)
USERNAME_2=okta_user2@pw-opaque.co
PASSWORD_2=password
PASSKEY_2=passkey

# Tertiary User Credentials (optional)
USERNAME_3=okta_user3@pw-opaque.co
PASSWORD_3=password
PASSKEY_3=passkey

# Browser Configuration
HEADLESS=FALSE
BROWSER=chromium
TIMEOUT=30000

# API Keys (if needed)
OPENAI_API_KEY=sk-proj-...

# Storage provider credentials (required for storage upload tests)
DATASET_S3_ACCESS_KEY=AKIA...
DATASET_S3_SECRET_KEY=supersecret
DATASET_AZURE_STORAGE_CONNECTION_STRING=DefaultEndpointsProtocol=...
```

### Decrypting Google Cloud credentials locally

1. Make sure you can access the shared Azure Key Vault (same one used in CI) and that you are logged in:
   ```bash
   az login
   export SOPS_AZURE_KEYVAULT_URLS="https://kv-corp-sd8j.vault.azure.net/keys/sops-kv-corp-sd8j/cce212d968b94aeaa5b5752acfd6885a"
   ```
1. Decrypt the GCS credentials file next to the encrypted blob used by CI:
   ```bash
   sops --decrypt tests/datasets/dataprovider/gcs_credentials_encrypted.json > tests/datasets/dataprovider/gcs_credentials.json
   ```
1. Re-run the dataset upload tests. The Google Cloud scenario will now pick up the decrypted JSON automatically.

## Local Development

### Running Tests

```bash
# Run all tests
pytest

# Run specific test markers
pytest -m sanity
pytest -m regression

# Run specific test name
pytest -k test_name

# Run with parallel execution (recommended max of 8 threads)
pytest -n 4

# Run with specific browser
pytest --browser firefox

# Run in headed mode (see browser)
HEADLESS=false pytest

# Run with verbose output
pytest -v -s

# Run specific test file
pytest tests/test_login.py

# Run specific test function
pytest tests/test_login.py::test_successful_login
```

### Generating Reports

```bash
# Run tests with Allure reporting
pytest -m sanity --alluredir=./reports/allure

# Generate Allure HTML report
allure serve reports/allure
```

### Configuration Validation

The framework automatically validates required configurations on startup:

```python
from config import Config

# Validate configuration
Config.validate_required_configs()

# Get dynamically constructed URLs
print(f"Base URL: {Config.get_base_url()}")
print(f"API URL: {Config.get_opaque_rest_url()}")
print(f"Login URL: {Config.get_login_url()}")
print(f"Email Domain: {Config.get_email_domain()}")
```

### Email Domain Mapping

The framework automatically determines the correct email domain based on tenant:

| Tenant | Email Domain |
|--------|--------------|
| `dev-westus` | `@pw-opaque.co` |
| `stage1` | `@opq-stage.co` |
| `prod` | `@opq-stage.co` |

## CI/CD Integration

### Workflow Features

Both workflows include:

- ✅ **Tailscale VPN** setup for secure access
- ✅ **Nix development environment** for reproducible builds
- ✅ **Parallel test execution** (CUSTOM workflow runs sequentially, DEV-WESTUS uses `-n logical`, currently runs on 2 workers)
- ✅ **Allure report generation** and deployment to the central service
- ✅ **Central Allure server** hosting test reports
- ✅ **Artifact upload** for test results
- ✅ **Automatic cleanup** of old reports

### Report Access

All runs now upload results to the internal Allure server. Before opening a report, sign in at `https://allure.tail7029ca.ts.net/` using the Bitwarden-stored credentials. Each workflow targets a dedicated project (`sanity-dev` or `sanity-custom`) and the workflow summary includes the exact report URL returned by the Allure API.

GitHub Pages publishing has been retired; rely on the central Allure server for the latest reports.

### Workflow Summary

After each run, the workflow creates a summary with:

- Allure Report URL
- Run number
- Sandbox name
- Tenant name
- API version (CUSTOM workflow only)

### Artifact Retention

Test results are stored as artifacts for 7 days and include:

- Raw Allure results
- Test execution logs
- Screenshots (if tests fail)
- Video recordings (if configured)

## Troubleshooting

### Common Issues

#### 1. Configuration Validation Errors

**Error:** `Missing or placeholder configuration: USERNAME, PASSWORD, PASSKEY`

**Solution:**

- Ensure all required variables are set in `.env` file
- Remove placeholder values like `your_username`
- Verify no empty values for required fields

#### 2. URL Construction Issues

**Error:** `Tenant 'unknown' is not configured for email domain mapping`

**Solution:**

- Use valid tenant values: `dev-westus`, `stage1`, or `prod`
- Check `TENANT` variable in `.env` file

#### 3. Tailscale Connection Failures

**Error:** `Failed to connect to Tailscale VPN`

**Solution:**

- Verify `TAILSCALE_AUTH_KEY` secret is correctly configured
- Check Tailscale admin console for valid auth keys
- Ensure login server URL is correct: `https://hs.opaque.co`

#### 4. Azure SOPS Decryption Failures

**Error:** `Failed to decrypt credentials using SOPS`

**Solution:**

- Verify `AZURE_CREDS` secret is correctly formatted as JSON
- Check Azure Key Vault access permissions
- Ensure Key Vault URL is correct in workflow
- Verify SOPS key reference: `cce212d968b94aeaa5b5752acfd6885a`

#### 5. Browser Launch Failures

**Error:** `Browser executable not found`

**Solution:**

```bash
# Ensure you're in Nix development environment
nix develop
```

#### 6. Test Timeout Issues

**Error:** `Test timed out after 30000ms`

**Solution:**

- Increase `TIMEOUT` value in `.env` file
- Check network connectivity to test environment
- Verify Tailscale VPN connection is active

#### 7. Allure Report Generation Failures

**Error:** `Allure command not found`

**Solution:**

```bash
# Ensure you're in Nix development environment
nix develop

# Verify Allure is available
allure --version
```

### Debug Mode

Enable debug logging:

```bash
# Set environment variable
export DEBUG=true

# Run tests with verbose output
pytest -v -s --log-cli-level=DEBUG
```

### Getting Help

1. **Check workflow logs** in GitHub Actions for detailed error messages
1. **Review Allure reports** for test execution details
1. **Consult DevOps team** for environment-specific issues
1. **Check Tailscale status** for connectivity issues
1. **Verify Azure access** for SOPS-related problems

### Support Contacts

- **DevOps Team:** For sandbox provisioning and environment access
- **QA Team:** For test framework issues and test case questions
- **Security Team:** For credential and SOPS-related questions

______________________________________________________________________

## Additional Resources

- [Playwright Documentation](https://playwright.dev/)
- [Pytest Documentation](https://docs.pytest.org/)
- [Allure Report Documentation](https://docs.qameta.io/allure/)
- [SOPS Documentation](https://github.com/mozilla/sops)
- [Nix Documentation](https://nixos.org/manual/nix/stable/)
- [GitHub Actions Documentation](https://docs.github.com/en/actions)

______________________________________________________________________

## Contributing

When contributing to this framework:

1. Follow existing code structure and conventions
1. Add tests for new functionality
1. Update this README for any configuration changes
1. Ensure all tests pass locally before pushing
1. Use meaningful commit messages

## License

Opaque Systems

**Last Updated**: 31 October 2025
**Framework Version:** 2.5
**Maintained By:** QA Engineering Team (@Catalin Bogatoiu, @Bogdan Tsybrukh)
