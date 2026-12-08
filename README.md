# TrustVault

### Privacy, Permission and Proof

TrustVault is a secure document-sharing application designed to give document owners control over who can access their files, what permissions recipients have, and when access should end.

Developed for the Snovasys Fresher Hiring Challenge 2026.

## Live Application

https://trustvault-anzar.onrender.com

The application uses free-tier hosting, so the first request after inactivity may take approximately a minute.

## Features

- User registration, login and logout.
- Private-by-default document uploads.
- File type and size validation with a 10 MB upload limit.
- User-specific document sharing.
- View-only and download permissions.
- Server-side authorization on document access requests.
- Immediate access revocation.
- Separate owned and shared document lists.
- Persistent private cloud storage.
- Tamper-evident audit logging.
- Audit chain integrity verification.

## Technology Stack

| Component | Technology |
|---|---|
| Backend | Python and Django |
| Frontend | HTML, CSS and Django Templates |
| Database | PostgreSQL |
| Document Storage | Supabase Storage |
| Application Server | Gunicorn |
| Static Files | WhiteNoise |
| Deployment | Render |
| Version Control | Git and GitHub |

## Architecture

The browser communicates with the Django application. Django authenticates users and checks document permissions before retrieving files from private Supabase Storage.

PostgreSQL stores user accounts, document metadata, sharing permissions and audit events.

Storage credentials remain on the backend. Documents are served through authorized Django endpoints rather than public storage URLs.

## Local Installation

### 1. Prerequisites

- Python 3.13
- Git
- PostgreSQL
- A Supabase account and private storage bucket

### 2. Clone the repository

```powershell
git clone https://github.com/Anzar05/TrustVault.git
cd TrustVault
```

### 3. Create a virtual environment

```powershell
python -m venv venv
```

Install the dependencies:

```powershell
.\venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 4. Configure PostgreSQL

Connect to PostgreSQL as an administrator using pgAdmin or psql.

Execute the following SQL commands:

```sql
CREATE USER trustvault_app WITH PASSWORD 'your_secure_password';

CREATE DATABASE trustvault_db OWNER trustvault_app;
```

Use the actual PostgreSQL port configured on your machine. The default PostgreSQL port is usually 5432.

### 5. Configure Supabase Storage

1. Create a Supabase project.
2. Open the Storage section.
3. Create a bucket named trustvault-private-documents.
4. Keep the bucket private.
5. Set the maximum file size to 10 MB.
6. Enable S3-compatible access and generate backend access credentials.
7. Obtain the S3 endpoint URL, region, access key ID and secret access key.

Keep all storage credentials private.

### 6. Configure environment variables

Create the local environment file:

```powershell
Copy-Item .env.example .env
```

Generate a Django secret key:

```powershell
.\venv\Scripts\python.exe -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Update the .env file with:

- PostgreSQL database name, username, password, host and port.
- Generated Django secret key.
- Supabase S3 endpoint URL.
- Supabase S3 region.
- Supabase S3 access key ID.
- Supabase S3 secret access key.
- Private storage bucket name.

For local development, use RENDER=false and DJANGO_DEBUG=True.

Never commit the .env file or actual credentials to GitHub.

### 7. Apply database migrations

```powershell
.\venv\Scripts\python.exe manage.py migrate
```

### 8. Run Django system checks

```powershell
.\venv\Scripts\python.exe manage.py check
```

### 9. Start the application

```powershell
.\venv\Scripts\python.exe manage.py runserver
```

Open http://127.0.0.1:8000/ in your browser and register an account.

## Testing

Run the automated test suite:

```powershell
.\venv\Scripts\python.exe manage.py test
```

The PostgreSQL test user must have permission to create a test database. Use a dedicated development database and storage bucket when running tests.

Development verification result: 36 automated tests passed.

## Demonstrating Access Revocation

1. Register two separate user accounts.
2. Upload a document using the first account.
3. Share the document with the second account.
4. Sign in as the second user and access the document.
5. Revoke the sharing permission using the owner account.
6. Attempt to access the previously valid document link again.

The revoked recipient should no longer have access, while the owner retains access.

## Audit Integrity Verification

Run:

```powershell
.\venv\Scripts\python.exe manage.py verify_audit_chain
```

Expected output for a valid audit chain:

```
Checking audit chain integrity...
SUCCESS: Audit chain is valid. No tampering detected.
```

Audit events are linked using cryptographic hashes. The verification command checks event hashes, previous hash references, event count and the stored chain head.

The production audit chain was successfully verified after deployment.

## Security Considerations

- Documents are private by default.
- Access permissions are checked on the server.
- Revocation invalidates subsequent access requests.
- Sensitive credentials are stored in environment variables.
- Audit records use cryptographic hash linking.
- Production deployment uses HTTPS.

## Known Limitations

- The audit chain is tamper-evident rather than absolutely immutable against an attacker with unrestricted database access.
- Revocation cannot remove copies that recipients previously saved.
- Malware scanning and independent audit checkpoints are potential future improvements.
- Free-tier hosting introduces cold-start delays, resource limits and service availability constraints.

## Project Documentation

- [THREATS.md](THREATS.md) — Security threat model, mitigations and limitations.
- [PROMPTS.md](PROMPTS.md) — AI-assisted development history, corrections and implementation decisions.

## AI-Assisted Development

ChatGPT was used for development guidance, debugging, security analysis, testing and deployment assistance. Development decisions and AI-related corrections are documented in PROMPTS.md.

## Author

Shaik Mahamood Anzar

Developed for the Snovasys Fresher Hiring Challenge 2026.