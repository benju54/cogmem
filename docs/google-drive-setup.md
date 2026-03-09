# Google Drive Setup

## 1. Create a Google Cloud Project

Create a project in Google Cloud Console and note the project name used for your local documentation.

## 2. Enable Google Drive API

In `APIs & Services`, enable `Google Drive API`.

## 3. Configure OAuth Consent

Create an OAuth consent screen for a desktop application. For local testing, internal or external testing mode is acceptable depending on your account setup.

## 4. Create Desktop OAuth Credentials

Create `OAuth client ID` credentials with application type `Desktop app`. Download the JSON credentials file.

## 5. Configure agent-memory-hub

Use one of these approaches:

- Set `AMH_GOOGLE_CREDENTIALS_FILE` to the downloaded client secret JSON path
- Or place the file in your config directory and point the env var there

Install the Google dependencies before logging in:

```bash
uv sync --extra google --dev
```

The login flow stores the OAuth token in the app config directory, not in the project repository.

## 6. Run Login

```bash
uv run amh sync login-google
```

If successful, the app will create or discover the configured root Drive folder and store a token file locally.

## 7. Test Auth

```bash
uv run amh sync status
uv run amh sync dry-run
```

## Troubleshooting

- If the browser flow fails, verify the credentials are for a desktop app, not a web app.
- If refresh tokens are missing, revoke the previous grant and re-run login.
- If folder creation fails, verify the Drive API is enabled on the same Google Cloud project as the OAuth credentials.
- If unit tests fail, remember that Drive unit tests are mocked; only integration tests require live credentials.
