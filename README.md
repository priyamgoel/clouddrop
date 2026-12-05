# CloudDrop

CloudDrop is a serverless document-sharing platform built on AWS. An authenticated owner uploads a file, creates a time-limited share link, and can revoke it at any time. A recipient can open the link without an AWS or CloudDrop account. Accounts are invite-only and created by an administrator.

**Team:** Priyam Goel (1024030691), Ariha (1024030734), Dev Kapla (1024030888)
**Lab:** Friday 1:50 PM
**Region:** `ap-south-1`

## Current deployment

| Item | Value |
|---|---|
| Frontend | https://d13wnhzzpv7mpv.cloudfront.net |
| API | https://8051j2i736.execute-api.ap-south-1.amazonaws.com/prod |
| Stack | `clouddrop` |
| Owner login | `owner@clouddrop.demo` (password set by `DEMO_OWNER_PASSWORD`) |
| Viewer login | `viewer@clouddrop.demo` (password set by `DEMO_VIEWER_PASSWORD`) |
| Deployed on | 2026-11-02 |

Demo credentials are supplied through environment variables and are never committed. See [Seed demo users](#3-seed-demo-users).

The frontend is live and the upload, share page, preview, anonymous download, revoke, expiry, and user-isolation flows have been tested against the deployed stack.

> **Status update (2026-12-06): this deployment has been sunsetted** — the stack,
> buckets, distribution, users, and deployer access key were deleted to stop all
> billing/usage after evaluation. The table above is the historical record.
> To relaunch (e.g. for a portfolio showcase), follow
> [`SUNSET_AND_RESTART.md`](SUNSET_AND_RESTART.md) — then update this table.

## Preview

![CloudDrop landing page](docs/screenshots/landing.png)

![CloudDrop workspace](docs/screenshots/dashboard.png)

![CloudDrop share page](docs/screenshots/share-page.png)

---

## Architecture

```mermaid
flowchart LR
  U["Owner browser"] -->|"1. sign in"| C["Cognito User Pool"]
  U -->|"2. request upload<br/>Bearer ID token"| A["API Gateway<br/>HTTP API"]
  A -->|"JWT authorizer"| C
  A --> F["Lambda: files"]
  F -->|"PENDING metadata"| D[("DynamoDB")]
  F -->|"pre-signed POST"| U
  U -->|"3. direct upload"| S[("S3<br/>private bucket")]
  U -->|"4. complete upload"| A
  F -->|"HeadObject check"| S
  U -->|"5. create share"| A
  A --> H["Lambda: shares"]
  H -->|"token hash + owner copy<br/>expiry, status"| D
  H -->|"share URL"| U
  U -->|"6. send link"| R["Recipient<br/>no login"]
  R -->|"open /s/{token}"| CF["CloudFront<br/>share page"]
  CF -->|"GET /public/shares/{token}"| A
  A --> P["Lambda: public share"]
  P -->|"validate token"| D
  P -->|"file info + preview URL"| CF
  CF -->|"7. click Download"| A
  A -->|"fresh 60-second URL"| CF
  CF -->|"8. download"| S
```

### Why the share link goes through CloudFront and Lambda

A raw pre-signed S3 URL cannot be revoked. The share URL is therefore a CloudFront page at `/s/{token}`. The page asks a public Lambda endpoint for the file name, size, expiry, and a preview URL. When the recipient clicks **Download**, the Lambda rechecks DynamoDB and returns a fresh **60-second** pre-signed S3 URL. This is what makes expiry and revocation real. The legacy API route `/s/{token}` still redirects directly for compatibility.

### Why uploads go directly to S3

API Gateway and Lambda have payload limits, and proxying file bytes costs money. The browser asks Lambda for a pre-signed POST and uploads directly to the private S3 bucket. The file never passes through Lambda.

---

## Repository layout

```
lab_project/
├─ template.yaml                 # SAM: Cognito, S3, CloudFront, DynamoDB, Lambda, API
├─ backend/
│  ├─ src/handlers/              # files, shares, public-download
│  ├─ src/lib/                   # auth, DynamoDB, S3, validation, tokens
│  └─ tests/                     # Vitest unit tests
├─ frontend/                     # React + Vite + TypeScript
├─ scripts/
│  ├─ seed-users.mjs             # create demo Cognito users
│  └─ deploy-frontend.mjs        # build + upload + invalidate CloudFront
├─ PLAN.md                       # implementation plan
└─ README.md
```

---

## Part 1 - What to do in your AWS account

These steps are one-time. The account is an older account, so it is pay-as-you-go. The expected bill for this project is **well under $0.05**; see the cost section.

### 1. Secure the root account

1. Sign in to the AWS Console as the root user.
2. Enable **MFA** on the root account.
3. Do not create access keys for the root user.

### 2. Create a deployment IAM user

1. Open **IAM > Users > Create user**.
2. Name it `clouddrop-deployer`.
3. Do **not** enable console access unless you want to; CLI access is enough.
4. Attach **`AdministratorAccess`** for this lab.
   - This is required because SAM creates IAM roles, CloudFront, Cognito, S3, DynamoDB, and API Gateway.
   - For a production account, replace this with a scoped deployment role. For a college demo, the admin user is acceptable if the access key is deleted afterward.
5. Create an access key: **Application running outside AWS**.
6. Download the CSV and keep it out of the repository.

### 3. Configure the AWS CLI

```powershell
aws configure --profile clouddrop
```

Enter:

| Prompt | Value |
|---|---|
| AWS Access Key ID | from the CSV |
| AWS Secret Access Key | from the CSV |
| Default region name | `ap-south-1` |
| Default output format | `json` |

Verify:

```powershell
$env:AWS_PROFILE = "clouddrop"
aws sts get-caller-identity
```

You should see your account ID and the `clouddrop-deployer` user ARN.

> If `aws` or `sam` is not recognized, close and reopen the terminal. The installers add them to the PATH.

### 4. Set a zero-spend budget alert

1. Open **Billing and Cost Management > Budgets**.
2. Choose **Create budget**.
3. Pick the **Zero-Spend Budget** template, or create a **Cost budget** with amount **$0.01**.
4. Add your email as a subscriber.
5. Save.

This is free. It is an alert, not a hard spending cap. AWS has no native "$0 hard stop", so cleanup is the real control.

### 5. Enable free-tier usage alerts

1. Open **Billing and Cost Management > Billing preferences**.
2. Enable **Free Tier usage alerts** and enter your email.
3. Optionally enable **CloudWatch billing alerts**.

### 6. Confirm the region

Use **`ap-south-1` (Mumbai)** for everything. CloudFront and IAM are global, but the stack, S3 buckets, DynamoDB table, Lambda functions, Cognito pool, and API are regional.

### 7. Do not create these paid add-ons

- Route 53 hosted zone (use the free CloudFront domain)
- AWS WAF
- Customer-managed KMS keys (SSE-S3 is used)
- NAT Gateway, EC2, RDS, or unattached Elastic IPs
- X-Ray tracing
- DynamoDB auto scaling or on-demand capacity (this project pins 5 RCU/5 WCU)
- CloudFront dedicated IPs
- Cognito advanced security features

---

## Part 2 - Deploy the backend

### Prerequisites

- Node.js 22+
- AWS CLI v2
- AWS SAM CLI
- Git

On Windows, the tools can be installed with:

```powershell
winget install --id Amazon.AWSCLI --exact
winget install --id Amazon.SAM-CLI --exact
```

### 1. Build the Lambda bundles

```powershell
cd backend
npm install
npm run build
npm test
cd ..
```

`npm run build` creates `backend/dist/files.js`, `shares.js`, and `public-download.js` with esbuild.

### 2. Deploy the stack

```powershell
$env:AWS_PROFILE = "clouddrop"
sam validate --region ap-south-1
sam build
sam deploy --guided
```

Use these answers:

| Prompt | Answer |
|---|---|
| Stack name | `clouddrop` |
| AWS Region | `ap-south-1` |
| Confirm changes before deploy | `Y` |
| Allow SAM CLI IAM role creation | `Y` |
| CloudDropApi may not have authorization defined | `Y` (the public share route is intentional) |
| Disable rollback | `N` |
| Save arguments to configuration file | `Y` |

The first deployment takes several minutes because CloudFront is created.

### 3. Seed demo users

Passwords are read from environment variables so no credential is stored in git:

```powershell
$env:AWS_PROFILE = "clouddrop"
$env:DEMO_OWNER_PASSWORD  = "<choose-a-password>"
$env:DEMO_VIEWER_PASSWORD = "<choose-a-password>"
$env:DEMO_PASSWORD        = "<password for any extra users>"
node scripts/seed-users.mjs
```

This creates:

| User | Password | Purpose |
|---|---|---|
| `owner@clouddrop.demo` | `$env:DEMO_OWNER_PASSWORD` | Upload and share files |
| `viewer@clouddrop.demo` | `$env:DEMO_VIEWER_PASSWORD` | Prove user isolation |

Sign-up is disabled. Accounts are invite-only. To create additional users, pass their emails:

```powershell
node scripts/seed-users.mjs person1@example.com person2@example.com
```

These are demo accounts. Change or delete them after the presentation.

### 4. Get the stack outputs

```powershell
aws cloudformation describe-stacks `
  --stack-name clouddrop `
  --query "Stacks[0].Outputs" `
  --output table
```

Important outputs: `ApiUrl`, `UserPoolId`, `UserPoolClientId`, `FrontendUrl`.

---

## Part 3 - Deploy the frontend

```powershell
$env:AWS_PROFILE = "clouddrop"
node scripts/deploy-frontend.mjs
```

The script:

1. Reads the stack outputs.
2. Builds the React app with the API and Cognito settings.
3. Uploads `frontend/dist` to the private frontend bucket.
4. Invalidates the CloudFront cache.

Open the `FrontendUrl` printed at the end. CloudFront can take 1-2 minutes to show the new build.

---

## Part 4 - Run the frontend locally

1. Copy `frontend/.env.example` to `frontend/.env.local`.
2. Fill in the values from the stack outputs.
3. Run:

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. The API CORS configuration already allows this origin.

---

## Demo flow

1. Sign in as `owner@clouddrop.demo`.
2. Upload a small PDF, image, or text file.
3. Click **Share**, choose **5 minutes**, and create a link. Close and reopen the dialog to confirm the active-link count and the **Copy link** button for an existing active link.
4. Copy the link and open it in an incognito window.
5. The CloudDrop share page opens with the file name, size, expiry, and a preview for supported types.
6. Click **Download file**. It downloads without a login.
7. Return to the owner tab and click **Revoke**.
8. Refresh the incognito tab. It now shows **This link was revoked**.
9. Create another 5-minute link and wait for expiry. The page shows **This link has expired**.
10. Sign in as `viewer@clouddrop.demo`. The owner's files are not visible.
11. In the S3 console, try the raw object URL. It returns **403** because the bucket is private.

---

## API summary

| Method | Path | Auth | Purpose |
|---|---|---|---|
| POST | `/files` | JWT | Create metadata + pre-signed upload |
| POST | `/files/{fileId}/complete` | JWT | Verify object and mark READY |
| GET | `/files` | JWT | List owner's files |
| GET | `/files/{fileId}/download` | JWT | Owner download URL |
| DELETE | `/files/{fileId}` | JWT | Delete file + shares |
| POST | `/files/{fileId}/shares` | JWT | Create a share link |
| GET | `/files/{fileId}/shares` | JWT | List links and status |
| DELETE | `/shares/{shareId}` | JWT | Revoke a link |
| GET | `/public/shares/{token}` | Public | File info + preview URL for the share page |
| GET | `/public/shares/{token}/download` | Public | Fresh 60-second download URL |
| GET | `/s/{token}` | Public | Legacy direct 302 to S3 |

Error codes: `400` validation, `401` missing token, `404` not found/non-owned, `409` file/share limit or not ready, `410` expired/revoked/download limit, `429` throttled.

---

## Limits

| Limit | Current value |
|---|---|
| Accounts | Invite-only; created by an administrator |
| File size | **2 MB** per file |
| File count | No app-level limit; the 100 MB storage cap applies |
| Storage per account | **100 MB** |
| Allowed types | PDF, PNG, JPG/JPEG, WEBP, TXT, DOCX |
| Link expiry | **5 minutes to 7 days** |
| Active links per account | **5** |
| Downloads per link | **50** |
| API throttle | **10 requests/second**, burst 20 |
| Download URL lifetime | **60 seconds** |
| Preview URL lifetime | **5 minutes** |

The storage check runs before a pre-signed upload is issued. The share and download caps are enforced in DynamoDB.

---

## Cost

The project is designed to stay at **$0.00 on a Free-plan account** and **under $0.05 on this older pay-as-you-go account** for a normal demo month.

| Service | Configuration |
|---|---|
| Lambda | 3 functions, 256 MB, arm64, always-free requests |
| DynamoDB | Provisioned 5 RCU / 5 WCU per table/GSI, total 25 |
| S3 | Private, SSE-S3, abort incomplete multipart uploads |
| CloudFront | Always-free 1 TB / 10M requests |
| Cognito | 50k MAU free tier |
| API Gateway | HTTP API, metered (pennies) |
| CloudWatch | 7-14 day log retention |

### Cost guardrails

- 2 MB per file with a 100 MB per-account cap
- No file-count limit
- 5 active links and 50 downloads per link
- No custom domain, WAF, KMS, NAT, EC2, or RDS
- No DynamoDB auto scaling
- $0.01 budget alert
- `sam delete` and bucket cleanup after the demo

---

## Cleanup

Do this after the presentation. CloudFront must be disabled before it can be deleted.

1. Empty the upload bucket:

```powershell
aws s3 rm s3://clouddrop-files-<account-id>-ap-south-1 --recursive
```

2. Empty the frontend bucket:

```powershell
aws s3 rm s3://clouddrop-frontend-<account-id>-ap-south-1 --recursive
```

3. Disable and delete the CloudFront distribution in the console (or leave it; a disabled distribution has no request cost, but it still exists).
4. Delete the stack:

```powershell
sam delete --stack-name clouddrop --region ap-south-1
```

5. Delete leftover CloudWatch log groups:

```powershell
aws logs describe-log-groups --log-group-name-prefix "/aws/lambda/clouddrop" --query "logGroups[].logGroupName" --output table
```

Delete each group, or leave the 7-14 day retention to expire them.

6. Check **Billing > Bills** after 24 hours.

> `sam delete` can fail if an S3 bucket is not empty or a CloudFront distribution is still enabled. Empty the bucket or disable the distribution first.

---

## Troubleshooting

### `sam deploy` says the S3 bucket already exists

The bucket names include the account ID and region, so this only happens if a previous stack left buckets behind. Empty and delete the old buckets, or change the bucket names in `template.yaml`.

### Upload returns 403

Check the S3 CORS configuration. The origin must be exactly `https://<distribution>.cloudfront.net` or `http://localhost:5173`. Also make sure the presigned POST includes the same `Content-Type` that was signed.

### API returns 401

The frontend sends the Cognito **ID token**. Confirm `VITE_USER_POOL_ID` and `VITE_USER_POOL_CLIENT_ID` match the stack outputs. Sign out and sign in again if the token expired.

### API returns 410

The link is expired or revoked. That is expected behavior. Create a new link with a longer expiry.

### CloudFront shows the old page

Wait for the invalidation to finish, or run:

```powershell
aws cloudfront create-invalidation --distribution-id <id> --paths "/*"
```

### `sam delete` fails on CloudFront

Disable the distribution in the CloudFront console, wait for the status to become **Deployed**, then delete it. CloudFormation can only delete a disabled distribution.

---

## Security notes

- S3 buckets block all public access. Presigned URLs are signed requests, not public objects.
- DynamoDB stores a SHA-256 hash for token lookup and the raw token so the owner can re-copy an active link. The table is private and encrypted at rest.
- The raw link is returned only to the authenticated owner, and only while the link is active.
- Share tokens are 256-bit random values.
- Owner routes use a Cognito JWT authorizer; non-owned file IDs return 404.
- The final download URL is valid for 60 seconds and is generated only after DynamoDB validation.
- Do not commit access keys or `.env` files. `samconfig.toml` contains only the stack name and region.
