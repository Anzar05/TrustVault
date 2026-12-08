\# TrustVault - AI Prompt and Development Log



\## Entry 1 - 04 December 2026



\### Task

Plan the initial architecture of TrustVault.



\### Prompt

Help me develop a secure document-sharing application

using Django and PostgreSQL.



\### AI Output

Recommended separating accounts, documents and audit

functionality into Django applications.



\### My Decision

I selected this architecture because it separates

authentication, document access and security logging.


### Verification

The planned Django application structure was implemented incrementally.
The completed project later passed all 36 automated tests, covering
accounts, document permissions, sharing, revocation, and audit logging.

### Git Commit

Implemented across subsequent development commits. Refer to Git history
for the individual implementation commits.


## Entry 2 - 04 December 2026

### Task
Implement secure document ownership and permission-based sharing.

### Prompt
Help me implement document sharing in Django where document owners can share files with registered users using view-only or download permissions. Ensure unauthorized users cannot access documents by changing document IDs or URLs.

### AI Output
Suggested database-backed document sharing, ownership checks, and server-side permission validation for every document request.

### What Was Wrong or Needed Improvement
Initial implementation had an issue with the order of arguments passed to the document access-checking helper.

### My Decision
I reviewed the access-checking logic and corrected the helper calls so the document ID and authenticated user are passed in the correct order.

### Verification
Ran the document and account test suites. All 26 tests passed after the correction.

### Git Commit
68aab2b - Add permission-based document sharing


## Entry 3 - 04 December 2026

### Task
Implement immediate document access revocation.

### Prompt
Help me implement document-sharing revocation so that once an owner revokes access, the recipient cannot access the document using an old document URL or ID.

### AI Output
Suggested marking sharing records inactive, recording the revocation timestamp, and checking current permissions on every request.

### What Was Wrong or Needed Improvement
Revocation must not depend on hiding links or buttons in the user interface. Existing document URLs must also be checked against the current database permission.

### My Decision
Implemented database-backed revocation and server-side access validation.

### Verification
Ran the document security tests covering owner permissions, unauthorized revocation, and access after revocation.

### Git Commit
527c9be - Add immediate document access revocation


## Entry 4 - 05 December 2026

### Task
Implement a tamper-evident audit logging system.

### Prompt
Help me implement append-only audit logging in Django using SHA-256 hash chaining. Include actor, action, document, timestamp, and event details. Detect modification or deletion of audit records.

### AI Output
Suggested an AuditEvent model, SHA-256 event hashes, previous-event hash references, a chain-head record, and a verification service.

### What Was Wrong or Needed Improvement
Foreign-key relationships using SET_NULL could remove the original actor or document references after deletion, making historical identification difficult.

### My Decision
Added actor_id_snapshot and document_id_snapshot fields to preserve original IDs independently of the foreign-key relationships.

### Verification
Tested hash generation, event chaining, tampering, deletion, append-only protection, and integrity after actor or document deletion. All 10 audit tests passed.

### Git Commit
0167abe - Add tamper-evident audit logging and security documentation


## Entry 5 - 05 December 2026

### Task
Create audit verification and security documentation.

### Prompt
Help me create a Django management command to verify the audit hash chain and document the security threats, mitigations, and limitations of the TrustVault application.

### AI Output
Suggested a custom management command, read-only Django Admin configuration, and a security threat model covering unauthorized access, revocation, permission enforcement, and audit tampering.

### What Was Wrong or Needed Improvement
A successful hash-chain verification alone does not protect against an attacker who can modify both audit events and the chain head directly in the database.

### My Decision
Added a verification command, configured audit records as read-only in Django Admin, and documented the database-tampering limitation and possible external checkpoint improvements in THREATS.md.

### Verification
The command returned a successful audit-chain verification result. The combined account, document, and audit test suite passed all 36 tests.

### Git Commit
0167abe - Add tamper-evident audit logging and security documentation
