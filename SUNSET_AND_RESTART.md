# CloudDrop — Sunset & Restart Runbook

> **How to use this file:** Tell your AI chatbot: *"Restart CloudDrop by following
> `SUNSET_AND_RESTART.md` in this repo"* (or *"…sunset CloudDrop…"*). The chatbot should
> also read `README.md` (deployment + demo flow) and follow the rules below.
> The owner is on Windows 11 / PowerShell; all commands below assume that.

## Rules for the AI chatbot (both directions)

1. **Verify identity before any deploy/delete:** run
   `aws sts get-caller-identity --profile clouddrop` and confirm
   Account `807650717577`, user `clouddrop-deployer`. Stop and ask the owner if it differs.
2. **Never commit secrets:** no access-key CSVs, no `~/.aws` contents, no `.env*` files,
   no real demo passwords. Passwords live only in PowerShell session env vars
   (`$env:DEMO_OWNER_PASSWORD` etc.). Ask the owner to provide/set them; never invent
   and commit them.
3. **Confirm before destructive steps** (`sam delete`, bucket emptying, IAM key deletion)
   and report the new `FrontendUrl` / `ApiUrl` after a restart, updating the
   "Current deployment" table in `README.md`.
4. **This AWS account is shared.** It also contains an unrelated bucket
   `daymark-site-807650717577-ap-south-1-daymark` and the shared SAM staging bucket
   `aws-sam-cli-managed-default-samclisourcebucket-*`. **Never delete resources that are
   not part of the `clouddrop` stack / `clouddrop-*` names.**
5. Region is always `ap-south-1`. Stack name is always `clouddrop`.

## What CloudDrop is (one paragraph)

Serverless document sharing on AWS SAM (`template.yaml`): Cognito invite-only auth,
3 Lambdas (files, shares, public-download), HTTP API Gateway with JWT authorizer,
one DynamoDB table (`clouddrop-table`, provisioned 5 RCU/WCU + 4 GSIs at 5/5),
2 private S3 buckets (uploads and frontend), CloudFront + OAC
in front of the frontend bucket. Bucket names are deterministic:
`clouddrop-files-<account>-ap-south-1` / `clouddrop-frontend-<account>-ap-south-1`.

## Snapshot at sunset (2026-12-06) — historical, do NOT reuse

These identifiers are dead after sunset; a restart regenerates all except bucket
names (same if the same account is reused):

| Item | Value at sunset |
|---|---|
| Frontend URL | https://d13wnhzzpv7mpv.cloudfront.net |
| CloudFront distribution ID | `E2WEADWOHR4MT7` |
| API URL | https://8051j2i736.execute-api.ap-south-1.amazonaws.com/prod |
| Cognito user pool / client | `ap-south-1_ykqXPD9m6` / `1tlmr3g0lkmpr4ek8fhsfbuu8g` |
| File / frontend buckets | `clouddrop-files-807650717577-ap-south-1`, `clouddrop-frontend-807650717577-ap-south-1` |
| IAM deployer | `clouddrop-deployer` (access key deleted at sunset; recreate a key to restart) |

Data lost at sunset (by design): uploaded files, share links/metadata, Cognito
users, CloudWatch logs. All are recreated during restart (re-upload demo files,
re-seed users, create fresh share links). Old share links never work again.

## RESTART — bring CloudDrop back (~20–30 min active + CloudFront wait)

### 1. Prerequisites

- Node.js 22+, AWS CLI v2, SAM CLI, Git (see README Part 2).
- An admin IAM identity for the CLI. If `clouddrop-deployer` still exists (keyless
  after sunset): IAM console → Users → `clouddrop-deployer` → Security credentials →
  Create access key → "Application running outside AWS" → download CSV (never commit).
  If it does not exist, create it per README Part 1 step 2 (`AdministratorAccess`).
- Configure and verify:

  ```powershell
  aws configure --profile clouddrop   # region ap-south-1, output json
  $env:AWS_PROFILE = "clouddrop"
  aws sts get-caller-identity        # expect account 807650717577 / clouddrop-deployer
  ```

- Budget guardrail (free, do not skip): Billing → Budgets → $0.01 cost budget with
  owner's email. It is an alert, not a cap — cleanup is the real control.

### 2. Build backend

```powershell
cd backend
npm install
npm run build
npm test
cd ..
```

### 3. Deploy the stack

```powershell
sam build
sam deploy --guided
```

`samconfig.toml` in this repo already saves stack name `clouddrop`, region
`ap-south-1`, and parameters, so after the first guided deploy plain `sam deploy`
suffices. Guided answers (exceptions to defaults): stack `clouddrop`, region
`ap-south-1`, allow IAM role creation `Y`, accept the "public share route may not
have authorization" warning `Y` (intentional), save arguments `Y`.
First deploy takes several minutes (CloudFront is created).

### 4. Seed demo users (owner sets the passwords)

```powershell
$env:DEMO_OWNER_PASSWORD  = "<owner chooses a password>"
$env:DEMO_VIEWER_PASSWORD = "<owner chooses a password>"
node scripts/seed-users.mjs
```

Creates `owner@clouddrop.demo` and `viewer@clouddrop.demo`. Extra users:
`node scripts/seed-users.mjs person@example.com` (needs `$env:DEMO_PASSWORD`).

### 5. Deploy frontend

```powershell
node scripts/deploy-frontend.mjs
```

The script reads the new stack outputs, builds the React app with the fresh
API/Cognito IDs, syncs it to the frontend bucket, and invalidates CloudFront.
Nothing needs editing by hand.

### 6. Record new URLs + smoke test

```powershell
aws cloudformation describe-stacks --stack-name clouddrop --region ap-south-1 --query "Stacks[0].Outputs" --output table
```

Update README's "Current deployment" table (Frontend, API, Deployed on date),
commit + push (docs/code only — never secrets or `.env`). Then verify:

- [ ] Owner signs in, uploads a small PDF/PNG/TXT (≤2 MB), file is `READY`
- [ ] Create a 5-minute share; open in incognito; preview + Download works with no login
- [ ] Revoke → refresh shows revoked/410; raw S3 object URL returns 403
- [ ] Viewer signs in and sees **none** of the owner's files
- [ ] Billing → Budgets alert exists

### Cost guardrails while running (same as originally designed)

No Route 53/WAF/customer KMS/NAT/EC2/RDS/X-Ray/dedicated IPs; SSE-S3; HTTP API
(not REST); DynamoDB stays **provisioned** 5/5 (never on-demand/auto-scaling);
CloudWatch 14-day retention. Expected: ~$0.00–$0.05 per demo month, but verify in
Cost Explorer — provisioned DynamoDB meters hourly even when idle once free
allowances are exhausted, so **sunset promptly when done showcasing**.

## SUNSET — retire CloudDrop again (in this order, ~30 min + CloudFront wait)

1. Verify the `clouddrop` profile identity (Rule 1). Tell teammates the live URL is dying.
2. **Disable CloudFront first** (long pole): get the distribution config
   (`aws cloudfront get-distribution-config --id <DistributionId>`), set
   `"Enabled": false`, update with `aws cloudfront update-distribution … --if-match <ETag>`,
   then wait until Status = `Deployed` (15–20 min). An enabled distribution
   cannot be deleted.
3. **Empty both buckets** (CloudFormation cannot delete non-empty buckets):
   `aws s3 rm s3://clouddrop-files-<account>-ap-south-1 --recursive` and the same
   for `clouddrop-frontend-…`. Check `aws s3api list-multipart-uploads` on both
   buckets and abort any stragglers first.
4. **Delete the stack:** `sam delete --stack-name clouddrop --region ap-south-1`
   (console equivalent: CloudFormation → `clouddrop` → Delete). This removes
   DynamoDB, Lambdas + roles, API, Cognito (incl. demo users), both buckets,
   and the disabled distribution. If prompted about the SAM artifact bucket,
   prefer keeping the shared bucket and only emptying its objects (Rule 4).
5. **Sweep outside-stack leftovers:**
   - CloudWatch log groups `/aws/lambda/clouddrop-*` (Lambda-created; CFN does
     not delete them): `aws logs delete-log-group` for each.
   - `aws s3api list-buckets`: delete only leftover `clouddrop-*` buckets.
     Leave `daymark-*` and the shared SAM bucket alone.
6. **Kill the credential last** (do this after all other AWS work — the key is
   your only way in): `aws iam list-access-keys --user-name clouddrop-deployer`,
   then `aws iam delete-access-key` for each key. The keyless user shell is
   harmless and is reused at restart; delete the user itself via the IAM console
   (root) only if the owner asks. Delete the local CSV download too.
7. **Verify zero:** stack gone (DELETE_COMPLETE), and `clouddrop` absent from
   DynamoDB tables, Lambda functions, user pools, buckets, log groups; frontend
   URL dead. Check Billing at +24h, +7 days, and month-end — charges accrued up
   to deletion may still post; keep the $0.01 budget alert until one clean bill.

### Common failures

- `sam delete` fails on S3 → bucket not empty (redo step 3). On CloudFront →
  distribution still enabled/not yet Deployed (redo step 2, wait longer).
- Frontend 401 after restart → Cognito IDs in the build don't match the new
  stack; re-run `scripts/deploy-frontend.mjs` (it injects current outputs).
- Upload 403 after restart → S3 CORS origins are templated from the new
  distribution domain; redeploy stack, don't hand-edit.

## Portfolio note for the owner

While sunsetted, link the GitHub repo + handbook/report/demo PDFs and
`docs/screenshots/` — zero cost, zero maintenance. Restart only when you want a
clickable live demo for placements, then sunset again with the checklist above.
