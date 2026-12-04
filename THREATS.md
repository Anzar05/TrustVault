\# TrustVault - Threat Model



\## 1. Unauthorized Document Access

Threat:

A user changes a document ID to access another

user's private document.



Protection:

Server-side object-level authorization.



Verification:

Test access using a different authenticated user.



Status: Not implemented.



\## 2. Unauthorized Download

Threat:

A view-only user directly requests the download endpoint.



Protection:

Check download permission on the server.



Verification:

Attempt a direct HTTP download request.



Status: Not implemented.



\## 3. Access After Revocation

Threat:

A previously authorized user reuses an old document URL.



Protection:

Check current permission on every document request.



Verification:

Revoke access and retry the previous URL.



Status: Not implemented.



\## 4. Unauthorized Sharing

Threat:

A non-owner attempts to grant access to another user.



Protection:

Enforce document ownership on the server.



Verification:

Attempt sharing with another user's document ID.



Status: Not implemented.



\## 5. Audit Log Tampering

Threat:

An application user attempts to modify or delete

security audit records.



Protection:

Append-only audit design, database restrictions

and cryptographic hash verification.



Verification:

Attempt modification and deletion and verify

the integrity chain.



Status: Not implemented.

