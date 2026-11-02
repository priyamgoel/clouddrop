# CloudDrop - Implementation and Delivery Plan

**Project:** CloudDrop - Serverless Document Sharing Platform
**Team:** Priyam Goel (1024030691), Ariha (1024030734), Dev Kapla (1024030888)
**Lab:** L202, Friday 1:50 PM | **Advisor:** Dr. Samya Muhuri
**Source:** `Cloud_Project_Details_1024030691_1024030734_1024030888.pdf`
**Status:** Deployed and verified on AWS (`ap-south-1`), including the branded share page, invite-only accounts, and abuse limits; remaining work is the report, demo rehearsal, and cleanup plan

---

## 1. Goal and scope

Build a working serverless document-sharing application on AWS where an authenticated owner can upload a file, create a time-limited share link, and revoke it, while an anonymous recipient can open the link without an AWS or app account.

### In scope

- Invite-only Cognito accounts (created by an administrator) with email + password login.
- Private S3 storage with direct browser uploads via pre-signed URLs.
- File list, download, and delete for the owner.
- Limits: 2 MB per file, 100 MB per account, no file-count limit; PDF/PNG/JPG/WEBP/TXT/DOCX only.
- Share link creation with an expiry (default 1 hour, maximum 7 days).
- Anonymous share page with file info, preview, and a Download button.
- Maximum 5 active links per account and 50 downloads per link.
- Manual revocation and automatic expiry.
- Metadata in DynamoDB; no always-on servers.
- Deployed frontend and a repeatable deployment script.
- Tests, documentation, architecture diagram, and demo.

### Out of scope (unless core is finished early)

- Folder hierarchies, file versioning, collaborative editing.
- Sharing with named users or teams.
- Resumable/multipart uploads for very large files.
- Mobile app, desktop sync client.
- Antivirus scanning, OCR, previews/thumbnails.
- Billing, quotas, enterprise SSO.

---

## 2. Target architecture

```mermaid
flowchart LR
  U["Owner browser"] -->|"1. sign in"| C["Cognito User Pool"]
  U -->|"2. request upload<br/>Bearer ID token"| A["API Gateway<br/>HTTP API"]
  A -->|"JWT authorizer"| C
  A --> F["Lambda: files"]
  F -->|"PENDING metadata"| D[("DynamoDB")]
  F -->|"pre-signed upload"| U
  U -->|"3. direct upload"| S[("S3<br/>private bucket")]
  U -->|"4. complete upload"| A
  F -->|"HeadObject check"| S
  U -->|"5. create share"| A
  A --> H["Lambda: shares"]
  H -->|"token hash, expiry, status"| D
  R["Recipient<br/>no login"] -->|"6. open /s/{token}"| CF["CloudFront<br/>share page"]
  CF -->|"GET /public/shares/{token}"| A
  A --> P["Lambda: public share"]
  P -->|"validate token"| D
  P -->|"file info + preview URL"| CF
  CF -->|"7. click Download"| A
  A -->|"fresh 60-second URL"| CF
  CF -->|"8. download"| S
```

### End-to-end flow

1. Owner signs in to Cognito; the SPA holds the ID token in memory/session storage.
2. SPA calls `POST /files`; API Gateway validates the JWT, Lambda creates a `PENDING` file record and returns a pre-signed upload URL valid for 5 minutes.
3. Browser uploads the file directly to the private S3 bucket. The file never passes through Lambda.
4. SPA calls `POST /files/{fileId}/complete`; Lambda performs `HeadObject`, validates size/type, and marks the record `READY`.
5. Owner calls `POST /files/{fileId}/shares`; Lambda creates a random share token, stores its SHA-256 hash for lookup, stores the raw token so the owner can re-copy the link, and returns the share URL.
6. Recipient opens the CloudFront share page `/s/{token}`. The page asks a public Lambda endpoint for the file name, size, expiry, and preview URL. The Lambda checks the token hash, file status, revocation, and expiry.
7. Recipient clicks **Download**. The Lambda rechecks the link and returns a fresh 60-second pre-signed S3 URL. Revoking sets `revoked = true`; expiry is checked on every request.

---

## 3. Two design corrections to the proposal

These are the most important implementation decisions.

### 3.1 A raw pre-signed URL cannot be revoked

The proposal says a Lambda generates a pre-signed URL and that "the download Lambda checks DynamoDB before serving the file." Those two statements only work together if the share link points to Lambda, not directly to S3. Once a pre-signed S3 URL is handed out, S3 will honor it until it expires; DynamoDB is not consulted.

**Plan:** the share link is a CloudFront page at `/s/{token}`. The page calls a public Lambda endpoint for file metadata and a preview URL; when the recipient clicks **Download**, the Lambda validates DynamoDB again and issues a fresh **60-second** pre-signed S3 URL. This makes revocation real. The legacy API route `/s/{token}` still performs a direct 302 redirect. Generating the final URL at access time also avoids the limit that a pre-signed URL dies when the signing role's temporary credentials expire.

### 3.2 Files should not be uploaded through Lambda

API Gateway and Lambda have request payload limits (Lambda synchronous payloads are capped at 6 MB), and proxying file bytes wastes money and adds latency.

**Plan:** use a pre-signed S3 upload generated by Lambda, then upload directly from the browser. Preferred option is a **pre-signed POST** with a `content-length-range` condition (enforces the size limit); fallback is a pre-signed PUT plus a post-upload `HeadObject` size check.

---

## 4. AWS resources

| Service | Resource | Configuration |
|---|---|---|
| Cognito | User pool + SPA app client | Invite-only accounts, email sign-in, password policy, no client secret, ID token TTL 1 hour |
| S3 | File bucket | Private, Block Public Access on, SSE-S3, versioning optional, CORS for the frontend origin, lifecycle rule to abort incomplete multipart uploads |
| S3 | Frontend bucket | Private, served only through CloudFront |
| CloudFront | Distribution | Origin Access Control to the frontend bucket, HTTPS, SPA fallback to `index.html`, cache invalidation on deploy |
| DynamoDB | `clouddrop` table | Provisioned 5 RCU / 5 WCU (table + 4 GSIs total = 25), TTL attribute, 4 GSIs (see section 5) |
| Lambda | 3 functions: files, shares, public-download | Node.js 22, arm64, 256-512 MB, 10 s timeout, bundled with esbuild |
| API Gateway | HTTP API | JWT authorizer for Cognito, CORS, stage throttling, access logs optional |
| CloudWatch | Log groups | 14-day retention, structured JSON logs |
| Budgets | Cost budget | $0.01 and $1 email alerts (monitoring is free; no budget actions) |
| IAM | Per-function roles | Least privilege: only the bucket prefix, table, and indexes each function needs |

**Region:** pick one (default `ap-south-1`) and use it everywhere. The frontend build needs the API URL and Cognito IDs injected as Vite environment variables.

### Zero-cost guardrails

There are two very different cases:

- **New account on the Free plan (created after October 2026):** **$0.00 is guaranteed** for 6 months; no charges unless the account is upgraded to Paid. This is the only true zero-dollar option, and it is only available to new AWS customers.
- **Old account (more than 12 months old):** the 12-month free tier has expired. Lambda, Cognito, DynamoDB (provisioned), and CloudFront still have always-free allowances, but **S3 and API Gateway are metered**. An exact $0.00 bill cannot be guaranteed. For this demo the total is **well under $0.05, usually under $0.01** for the month.

If literal $0.00 is mandatory on the old account, the options are: existing AWS credits (check **Billing > Credits**), an **AWS Academy / AWS Educate** lab account from the university, or deploying under a teammate's new Free-plan account with their permission.

- Use DynamoDB **provisioned** capacity (5 RCU / 5 WCU per table and GSI, total <= 25). On-demand capacity is **not** covered by the DynamoDB free tier and would generate a small charge. Do not enable auto scaling, or it can scale past the free allowance.
- Never create: Route 53 hosted zones, WAF, customer-managed KMS keys, NAT Gateway, EC2/RDS, X-Ray, provisioned concurrency, or CloudFront dedicated IPs.
- Use **SSE-S3** (free) rather than SSE-KMS; use the default CloudFront domain (no custom domain/ACM/Route 53).
- Keep demo files small and use 7-14 day CloudWatch log retention.
- Use HTTP APIs, not REST APIs (HTTP is cheaper per million calls).
- Set a **$0.01** AWS Budget alert (free) plus the free-tier usage alerts in Billing preferences.
- A budget is only an alert, not a hard spending cap. AWS does not provide a native "$0 hard stop", so cleanup is the real control.
- At the end of the demo: empty both S3 buckets, delete the CloudWatch log groups, run `sam delete`, and disable/delete the CloudFront distribution (deletion takes ~15-20 minutes after disabling).

---

## 5. Data model

Single table `clouddrop`, provisioned capacity (5 RCU / 5 WCU, shared with the GSIs so total <= 25). This supports roughly 5 writes/sec and 5 strongly consistent reads/sec, which is more than enough for the class demo. If the demo needs burst scaling instead, switch the table to on-demand and expect a few cents of DynamoDB usage.

### File item

| Attribute | Value |
|---|---|
| PK | `FILE#<fileId>` |
| SK | `META` |
| `fileId` | UUID |
| `ownerSub` | Cognito `sub` claim |
| `name` | Original display name (sanitized) |
| `size`, `contentType` | From upload/HeadObject |
| `s3Key` | `uploads/<ownerSub>/<fileId>/<safeName>` |
| `status` | `PENDING` or `READY` |
| `createdAt` | ISO timestamp |

**GSI `OwnerIndex`:** PK `OWNER#<ownerSub>`, SK `FILE#<createdAt>#<fileId>` - lists a user's files newest first.

### Share item

| Attribute | Value |
|---|---|
| PK | `SHARE#<shareId>` |
| SK | `META` |
| `shareId` | UUID, safe to show in the UI |
| `tokenHash` | SHA-256 of the secret token in the URL |
| `fileId`, `ownerSub` | References |
| `createdAt` | ISO timestamp |
| `expiresAt` | Unix seconds |
| `revoked` | Boolean |
| `downloadCount` | Atomic counter |
| `maxDownloads` | Per-link cap (50) |
| `ttl` | `expiresAt + 7 days`, cleanup only |

**GSI `TokenIndex`:** PK `TOKEN#<tokenHash>`, SK `META` - resolves a public link.
**GSI `FileSharesIndex`:** PK `FILE#<fileId>`, SK `SHARE#<createdAt>#<shareId>` - lists/revokes links for a file.
**GSI `OwnerSharesIndex`:** PK `OWNER#<ownerSub>`, SK `SHARE#<createdAt>#<shareId>` - counts active links per account.

### Why this shape

- Public links use a 256-bit random token. The hash is used for lookup, and the raw token is stored privately so the owner can re-copy an active link.
- The raw link is returned only to the authenticated owner and only while the link is active; it is never exposed in public logs or responses.
- `shareId` is separate from the token, so the owner can list and revoke links independently.
- DynamoDB TTL deletion can lag by up to 48 hours, so the public Lambda always checks `expiresAt` and `revoked` explicitly. TTL is cleanup, not the security control.

### Access patterns

| Need | Operation |
|---|---|
| List my files | Query `OwnerIndex` |
| Load/authorize a file | `GetItem FILE#<fileId>`, compare `ownerSub` |
| Resolve a share link | Query `TokenIndex` by token hash |
| List links for my file | Query `FileSharesIndex` |
| Count active links for my account | Query `OwnerSharesIndex` |
| Revoke a link | `GetItem SHARE#<shareId>`, verify owner, `UpdateItem` |

---

## 6. API contract

Base path: `https://<api-id>.execute-api.<region>.amazonaws.com`

| Method | Path | Auth | Purpose |
|---|---|---|---|
| POST | `/files` | JWT | Create file record + pre-signed upload |
| POST | `/files/{fileId}/complete` | JWT | Verify upload, mark READY |
| GET | `/files` | JWT | List owner's files |
| GET | `/files/{fileId}/download` | JWT | Owner download (short-lived pre-signed URL) |
| DELETE | `/files/{fileId}` | JWT | Delete file + metadata + shares |
| POST | `/files/{fileId}/shares` | JWT | Create share link |
| GET | `/files/{fileId}/shares` | JWT | List links and status |
| DELETE | `/shares/{shareId}` | JWT | Revoke a link |
| GET | `/public/shares/{token}` | Public | File info + preview URL for the share page |
| GET | `/public/shares/{token}/download` | Public | Fresh 60-second download URL |
| GET | `/s/{token}` | Public | Legacy direct 302 to S3 |

### Example: create upload

```http
POST /files
Authorization: Bearer <cognito-id-token>
Content-Type: application/json

{ "name": "notes.pdf", "size": 1048576, "contentType": "application/pdf" }
```

```json
{
  "fileId": "0f0c...",
  "upload": {
    "url": "https://clouddrop-files.s3.ap-south-1.amazonaws.com/",
    "fields": { "key": "uploads/...", "policy": "...", "x-amz-signature": "..." }
  },
  "expiresIn": 300
}
```

### Example: create share

```http
POST /files/0f0c.../shares
{ "expiresInSeconds": 3600 }
```

```json
{
  "shareId": "8a71...",
  "url": "https://abc123.execute-api.ap-south-1.amazonaws.com/s/9f2c...",
  "expiresAt": "2026-11-06T15:30:00Z"
}
```

### Error policy

| Code | Meaning |
|---|---|
| 400 | Invalid body, unsupported type, size out of range, bad expiry |
| 401 | Missing/invalid JWT |
| 403 | Authenticated but not allowed (use 404 for non-owned files to avoid enumeration) |
| 404 | File or share not found |
| 409 | File not `READY` or already completed |
| 410 | Share link expired or revoked |
| 413 | File too large |
| 429 | Throttled |

Response bodies: `{ "error": "code", "message": "human readable" }`. Never include S3 keys, bucket names, or stack traces.

---

## 7. Frontend

**Stack:** React + Vite + TypeScript, AWS Amplify v6 Auth, plain CSS or Tailwind.

Using a custom Cognito sign-in form (Amplify `signIn` with SRP) avoids Hosted UI callback URL configuration and keeps the code self-contained.

### Screens

1. **Login** - invite-only account, email + password. No public sign-up.
2. **Dashboard**
   - Drag-and-drop / file picker with 2 MB limit and allow-list.
   - Upload progress (use `XMLHttpRequest`, since `fetch` lacks upload progress).
   - File table: name, size, date, actions (download, share, delete).
3. **Share dialog**
   - Expiry presets: 5 minutes (demo), 1 hour, 24 hours, 7 days.
   - Active-link count and per-link download usage.
   - Copy the newly created link or any previously created active link.
   - List existing links with status (active / expired / revoked) and a revoke button.
4. **Recipient view**
   - Branded `/s/:token` page showing file name, size, expiry, and a preview for images, PDFs, and text.
   - A **Download file** button issues a fresh short-lived S3 URL when clicked.
   - Expired, revoked, and invalid links get a proper error page instead of raw JSON.

### UX details

- Show clear errors for expired/revoked links and oversized files.
- Disable actions while a request is in flight.
- Do not store tokens in `localStorage`; use Amplify's session handling.
- `Cache-Control: no-store` and `Referrer-Policy: no-referrer` on share responses/pages.

---

## 8. Repository layout

```
lab_project/
├─ PLAN.md
├─ README.md
├─ template.yaml                 # SAM: Cognito, S3, DynamoDB, Lambda, API, CloudFront
├─ samconfig.toml
├─ backend/
│  ├─ package.json
│  ├─ tsconfig.json
│  └─ src/
│     ├─ handlers/
│     │  ├─ create-file.ts
│     │  ├─ complete-file.ts
│     │  ├─ list-files.ts
│     │  ├─ delete-file.ts
│     │  ├─ create-share.ts
│     │  ├─ list-shares.ts
│     │  ├─ revoke-share.ts
│     │  └─ public-download.ts
│     └─ lib/
│        ├─ auth.ts
│        ├─ dynamo.ts
│        ├─ s3.ts
│        ├─ tokens.ts
│        ├─ validation.ts
│        └─ http.ts
├─ frontend/
│  ├─ package.json
│  ├─ vite.config.ts
│  └─ src/
│     ├─ pages/
│     ├─ components/
│     └─ lib/
├─ scripts/
│  ├─ seed-users.mjs
│  ├─ deploy-frontend.mjs
│  └─ e2e.mjs
├─ tests/
│  ├─ unit/
│  └─ integration/
└─ docs/
   ├─ architecture.md
   ├─ api.md
   └─ demo.md
```

---

## 9. Delivery plan

Assumes a four-week window starting Mon 2 Nov 2026. Shift the dates if the actual deadline differs; the checkpoints matter more than the calendar.

### Phase 0 - Setup and decisions (Week 1, days 1-2)

- Confirm AWS account type (Free plan vs paid), region, IAM admin access, and MFA.
- Enable free-tier usage alerts and a $0.01 budget alert (both free).
- Install Node.js 22, AWS CLI v2, SAM CLI, Git.
- Decide: IaC tool, frontend stack, share-link UX, limits.
- Create the repo skeleton and a minimal "hello" Lambda + API deployment.
- Define the API contract and data model in `docs/`.

**Done when:** `sam build && sam deploy --guided` succeeds and `curl` reaches a hello endpoint.

### Phase 1 - Infrastructure and authentication (Week 1, days 3-7)

- Write the SAM template: S3 buckets, DynamoDB table + GSIs, Cognito pool/app client, HTTP API skeleton.
- Add the JWT authorizer and one protected test route.
- Build the invite-only login screen and auth session handling.
- Seed two demo users with a script; verify user isolation.
- Configure logging, budget alert, and least-privilege roles.

**Done when:** both users can sign in; a protected route returns 401 without a token and 200 with one.

### Phase 2 - Upload and file management (Week 2)

- `POST /files` + pre-signed POST/PUT generation.
- Browser upload with progress and cancellation.
- `complete` handler with `HeadObject`, size/type validation, and cleanup of rejected objects.
- `GET /files`, owner download, `DELETE /files/{fileId}`.
- Dashboard file table and delete confirmation.

**Done when:** an uploaded file appears in S3 (private) and in the dashboard; a second user cannot see or download it; oversized/unsupported files are rejected.

### Phase 3 - Share, revoke, anonymous access (Week 3)

- `POST /files/{fileId}/shares`, token generation/hashing, expiry validation.
- Public share metadata, preview URL, and fresh-download endpoints.
- Branded `/s/{token}` recipient page with preview and Download button.
- Revoke endpoint and share-list endpoint.
- Share dialog with expiry presets, copy link, and status.
- Handle expired, revoked, deleted-file, and malformed-token cases.

**Done when:** a link works in an incognito window; it fails immediately after revoke; a 5-minute link fails after expiry; a guessed/invalid token gets 410/404.

### Phase 4 - Hosting, polish, hardening (Week 4, days 1-5)

- CloudFront + OAC deployment of the production frontend build.
- CORS locked to the CloudFront and localhost origins.
- Throttling, input validation, security headers, no secrets in the repo.
- Error/loading/empty states; responsive layout.
- Optional stretch: password-protected links, malware scanning, CI/CD.

**Done when:** the app is usable end-to-end from the deployed URL on a phone and a laptop.

### Phase 5 - Test, demo, documentation (Week 4, days 6-7)

- Run the full test matrix and the e2e script.
- Record a backup demo video.
- Finish README, architecture, API docs, and the final report/presentation.
- Freeze scope and rehearse the live demo.

**Done when:** a teammate can deploy from a clean clone using only the README, and the demo script passes twice in a row.

### Weekly checkpoints

| Week | Friday lab checkpoint |
|---|---|
| 1 (Nov 2-6) | Stack deploys; Cognito login works; API contract frozen |
| 2 (Nov 9-13) | Upload + list + owner isolation working |
| 3 (Nov 16-20) | Share + revoke + expiry working anonymously |
| 4 (Nov 23-27) | Deployed frontend, tests green, demo rehearsed |

---

## 10. Work split

| Area | Primary | Support |
|---|---|---|
| SAM template, Cognito, API Gateway, IAM, budget | Priyam | Ariha |
| DynamoDB model, upload/complete/list/delete APIs | Ariha | Dev |
| Share/revoke/public-download APIs | Dev | Priyam |
| Frontend shell, auth screens, dashboard | Dev | Ariha |
| Share dialog, upload UX, deployed hosting | Priyam | Dev |
| Tests, docs, demo script, report | All | - |

Rules: one owner per task, PR review by at least one teammate, no direct pushes to `main`, and a 10-minute stand-up at the start of each lab.

---

## 11. Test plan

### Unit tests (Vitest + `aws-sdk-client-mock`)

- Token generation: length, URL-safe encoding, hash stability.
- Expiry logic: boundary at `expiresAt`, clock uses server time.
- Revoked/expired/deleted precedence and status codes.
- Ownership checks and 404-vs-403 behavior.
- Validation: name length, content type, size bounds, expiry bounds.
- S3 key construction and filename sanitization (no `../`, no control characters).

### Integration / e2e (`scripts/e2e.mjs` against the deployed stack)

1. Sign in as user A.
2. Upload a small PDF; confirm `READY`.
3. List files; confirm it appears.
4. Create a 5-minute share; open it with no auth; expect the share page with file info and preview; click Download and receive the file.
5. Revoke; reopen; expect 410.
6. Create another share, wait for expiry (or create an already-expired one via test helper); expect 410.
7. Sign in as user B; confirm A's file list is empty and A's file id returns 404.
8. Delete the file; confirm shares stop working.

### Manual security matrix

| Test | Expected |
|---|---|
| S3 object URL without signature | 403 |
| S3 bucket public access | Blocked |
| Call `/files` with no/expired token | 401 |
| Tamper with another user's fileId | 404 |
| Malformed/oversized share token | 400/404, no stack trace |
| Revoked link | 410 |
| Expired link | 410 |
| Direct Lambda invocation without IAM | Denied |
| Secrets in git history | None |
| CORS from an unknown origin | Blocked |

### Non-functional sanity

- 2 MB upload completes and downloads correctly.
- The first 50 downloads on a link succeed; the 51st returns `410`.
- Cold start under ~3 s for the public download path.
- CloudWatch logs contain request IDs but no tokens, JWTs, or file contents.

---

## 12. Demo script (6-8 minutes)

1. Show the architecture slide and state that no EC2/ECS/server is running.
2. Sign in as the owner. Show the empty dashboard.
3. Upload a PDF; show progress and the row appearing.
4. Open the S3 console and show the object is private, then try the raw object URL and show 403.
5. Create a 5-minute link; copy it.
6. Open it in an incognito window with no login; download succeeds.
7. Back as owner, revoke the link; refresh incognito; show 410.
8. Create another 5-minute link; wait for expiry (or use a pre-created expired link); show 410.
9. Sign in as the second user; show they cannot see the first user's file.
10. Close with the cost/scale story: provisioned DynamoDB inside the free tier, Lambda's always-free requests, private S3, Cognito, and the budget alarm.

Record this as a backup video in case the lab network fails.

---

## 13. Risks and mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| Team assumes pre-signed URLs are revocable | Core feature fails | Use the Lambda redirect design from section 3.1 |
| Upload through Lambda hits 6 MB limit | Uploads fail | Direct-to-S3 pre-signed upload |
| Cognito/API auth misconfiguration | Nothing works | Build auth in week 1; test 401/200 cases early |
| S3 CORS blocks browser upload | Uploads fail | Configure and test CORS on day 1 of phase 2 |
| Presigned URL dies with role credentials | Links fail early | Issue the final download URL at access time with 60 s TTL |
| DynamoDB TTL lag | Expired link still works | Always check `expiresAt` and `revoked` in Lambda |
| Cost surprise | Unwanted bill | Free-plan/AWS Academy account if possible; otherwise expected <$0.05, $0.01 budget alerts, no paid add-ons, full cleanup after demo |
| Demo network/account failure | Bad presentation | Seeded users/files + recorded backup demo |
| Scope creep | Core unfinished | Freeze stretch goals until phase 4 |
| Token leakage in logs/referrers | Security issue | Private table, owner-only active-link copies, never log tokens, `no-store`, `no-referrer` |
| Delete leaves orphaned objects/records | Inconsistent state | Idempotent delete order: S3 first, then metadata; verify with tests |

---

## 14. Definition of done

- [ ] `sam deploy` from a clean account succeeds using the README.
- [ ] Two Cognito users exist; user isolation is verified.
- [ ] Administrator-created owner can sign in, upload, list, download, and delete.
- [ ] Owner can create and revoke a share link.
- [ ] Anonymous recipient sees a share page with file info and can download through a valid link.
- [ ] Expired, revoked, and invalid links show a proper error page (and return 410/404).
- [ ] S3 bucket is private; unsigned object URLs return 403.
- [ ] Unit tests pass; e2e script passes against the deployed stack.
- [ ] Deployed frontend works from the CloudFront URL.
- [ ] CloudWatch logs, budget alarm, and least-privilege roles are in place.
- [ ] README, architecture, API docs, and demo script are complete.
- [ ] Demo runs twice without intervention; backup video recorded.
- [ ] AWS bill is **$0.00** on a Free-plan account, or **under $0.05** on the old paid account (S3 and API Gateway are metered).

---

## 15. Decisions to confirm (defaults proposed)

| Decision | Default | Alternative |
|---|---|---|
| Infrastructure as code | AWS SAM | AWS CDK (TypeScript) or Terraform |
| Frontend | React + Vite + TypeScript | Plain HTML/CSS/JS |
| Auth UI | Custom Amplify sign-in form | Cognito Hosted UI |
| Upload mechanism | Pre-signed POST with size condition | Pre-signed PUT + HeadObject check |
| Share link UX | Branded `/s/:token` page with preview + Download | Direct API 302 redirect |
| File limit | 2 MB; PDF, PNG, JPG, WEBP, TXT, DOCX; no file-count limit, 100 MB per account | 10 MB or 100 MB; different allow-list |
| Region | `ap-south-1` | Closest region to the team |
| Deployment target | Old paid account (expected <$0.05) | New Free-plan account or AWS Academy credits ($0.00) |

---

## 16. Immediate next actions

1. Confirm the defaults in section 15 (especially SAM vs CDK and region).
2. Create the AWS budget and verify CLI/SAM access.
3. Scaffold the repo and deploy the hello-world stack.
4. Freeze the API contract and data model in `docs/`.
5. Start phase 1: Cognito + protected route + login screen.

---

### Stretch goals (only after the core demo is stable)

- Password-protected links (hash the password, add a claim to the share).
- Email delivery of links via SES.
- Malware scanning with GuardDuty Malware Protection for S3.
- Audit trail of downloads in DynamoDB.
- Custom domain + ACM certificate.
- GitHub Actions OIDC deployment pipeline.
