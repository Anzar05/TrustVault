
# TrustVault – Security Threat Model

## 1. Project Overview

TrustVault is a secure document-sharing application built using Django and PostgreSQL.

It allows authenticated users to upload private documents and share them with registered users using specific permissions.

The system supports:
- Owner-only document access by default.
- View-only and download permissions.
- Immediate access revocation.
- Server-side authorization checks.
- Tamper-evident audit logging.

## 2. Assets to Protect

1. Uploaded private documents.
2. User accounts and authentication sessions.
3. Document ownership information.
4. Document-sharing permissions.
5. Audit history and integrity hashes.
6. User and document metadata.

## 3. Threats and Mitigations

### Threat 1: Unauthorized Document Access

**Risk:** A user may try to access another user's document by changing a document ID or URL.

**Mitigation:**
- Require authentication.
- Check document ownership or active sharing permission on the server.
- Return an inaccessible response when authorization fails.
- Do not expose private document storage through public URLs.

**Security Goal:** G1 – Unauthorized access prevention.

### Threat 2: Access After Revocation

**Risk:** A recipient may try to access a document using an old URL after the owner revokes permission.

**Mitigation:**
- Store sharing permissions in the database.
- Mark revoked shares as inactive.
- Check the current sharing status on every document request.
- Do not rely on previously issued public links.

**Security Goal:** G2 – Immediate access revocation.

### Threat 3: View-Only User Downloads a Document

**Risk:** A user with view-only permission may attempt to download a document directly.

**Mitigation:**
- Enforce permission checks on the server.
- Require download permission for download requests.
- Do not rely only on hiding download buttons in the interface.

**Security Goal:** G3 – Permission enforcement.

### Threat 4: Unauthorized Sharing or Deletion

**Risk:** A recipient may attempt to share, revoke, or delete another user's document.

**Mitigation:**
- Restrict sharing and revocation to the document owner.
- Check ownership before performing sensitive operations.
- Require POST requests for state-changing operations.
- Apply authentication and authorization checks.

**Security Goal:** G4 – Owner-only controls.

### Threat 5: Audit Log Modification

**Risk:** An attacker or administrator may attempt to modify or delete audit records.

**Mitigation:**
- Calculate SHA-256 hashes for audit events.
- Link each event to the previous event hash.
- Maintain an audit chain head with the last hash and event count.
- Reject normal model-level updates and deletions.
- Make audit records read-only in Django Admin.
- Verify the chain using `python manage.py verify_audit_chain`.

**Security Goal:** G5 – Tamper-evident audit trail.

### Threat 6: Sensitive Information Exposure

**Risk:** Private documents or sensitive metadata may be exposed through public media URLs or improperly configured storage.

**Mitigation:**
- Store documents in private storage.
- Serve documents through authenticated Django views.
- Apply private and no-store response headers.
- Avoid exposing direct public file URLs.

## 4. Security Testing

The project includes automated tests for:

- Authentication and session handling.
- Document ownership checks.
- Shared-document access.
- View-only and download permissions.
- Revoked access.
- Unauthorized sharing and revocation.
- Audit hash generation and verification.
- Audit event modification and deletion detection.
- Audit integrity after user or document deletion.

## 5. Known Limitations and Future Improvements

- SHA-256 hash chaining detects changes when the stored chain is compared with its expected integrity state. An attacker with unrestricted database access may alter both events and the chain head.
- Stronger protection can be added using externally stored signed checkpoints or HMAC keys kept outside the database.
- A recipient who legitimately views or downloads a document may still copy, photograph, or redistribute its contents.
- Production deployment should use HTTPS, secure session cookies, restricted database credentials, and private persistent file storage.
- Malware scanning and file-content validation should be considered for production uploads.

## 6. Conclusion

TrustVault applies server-side authorization, permission-based document sharing, immediate revocation, private file storage, and hash-linked audit records to reduce document security risks.
