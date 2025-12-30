# linkedin-searcher

Used to store code for LinkedIn Searcher solution

# LinkedIn Profile Processor - Unit Tests

## Prerequisites

- Python 3.10+
- [pip](https://pip.pypa.io/en/stable/)

## Install Dependencies

1. Navigate to the `functions_apps/linkedin-profile-processor` directory:

   ```sh
   cd functions_apps/linkedin-profile-processor
   ```

2. Install the required dependencies (including test dependencies):

   ```sh
   pip install -r requirements.txt
   pip install pytest coverage
   ```

## Running the Tests

The unit tests are located in:

- `tests/`

To run all tests, execute:

```sh
pytest tests/
```

## Notes

- The tests use `unittest.mock` to mock LLM calls and file I/O, so no real API keys or network calls are required.
- If you add new dependencies for testing, update the instructions accordingly.

To generate coverage

```sh
coverage run -m pytest tests/
```

```sh
coverage html
```

---
## Authentication Flow with Client Credentials

This section outlines the process of obtaining an access token using the client credentials grant type, and subsequently using that token to access a the Azure Function endpoints.

---
### 1. Obtaining an Access Token

```bash
curl -X POST \
  -H 'Content-Type: application/x-www-form-urlencoded' \
  "https://login.microsoftonline.com/<YOUR_TENANT_ID>/oauth2/v2.0/token" \
  -d 'client_id=<YOUR_CLIENT_ID>' \
  -d 'client_secret=<YOUR_CLIENT_SECRET>' \
  -d 'scope=<YOUR_API_SCOPE>/.default' \
  -d 'grant_type=client_credentials'
```

### 2. Accessing the Azure Function Endpoint

Include the token in the Authorization header as a Bearer token.

```bash
curl -X GET \
  -H "Authorization: Bearer <YOUR_ACCESS_TOKEN>" \
  "https://fa-linkedin-searcher-dev.azurewebsites.net/api/http_trigger"
```