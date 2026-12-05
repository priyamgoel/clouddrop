# CloudDrop — 7-Minute Presentation Script

**Total time:** 7:00  
**Team:** 3 speakers, one continuous block each  
**Pace:** about 130 words per minute — speak clearly, pause at each slide change

| Part | Slides | Time | Duration |
|---|---|---|---|
| Person 1 | 1–3 | 0:00 – 2:20 | 2:20 |
| Person 2 | 4–6 | 2:20 – 4:40 | 2:20 |
| Person 3 | 7–10 | 4:40 – 7:00 | 2:20 |

> Handover lines are written as “[Person 2]” and “[Person 3]”. Replace them with the actual names once you decide who speaks which part.

---

## Person 1 — Title, problem, idea
**Slides 1–3 · 0:00 – 2:20**

**[Slide 1 · 0:00]**

Good morning. Our project is CloudDrop, a serverless document-sharing platform built entirely on AWS. I will cover the problem and the idea; my teammates will cover the architecture, the live product, and the results.

**[Slide 2 · 0:30]**

Think about how we usually share a document. We attach it to an email, upload it to a drive, or paste a link. Each option has a weakness. An attachment leaves copies in inboxes and is difficult to withdraw. A drive link often defaults to permanent access; once forwarded, it can outlive the project it was meant for. And making a bucket public turns the URL into the only credential — anyone who finds it can read the file.

There is an operational cost too: a server for occasional uploads means paying for idle capacity, patching, and monitoring. For a small sharing feature, that is too much machinery. Access should be temporary by default, revocable on demand, and enforced by the server.

**[Slide 3 · 1:30]**

CloudDrop treats every link as a permission with a clock. The owner signs in, uploads a file once, and creates a link with an expiry between five minutes and seven days. The file stays in a private bucket, and the link is the only key. The owner can copy an active link, see how many times it has been used, or revoke it instantly. The recipient needs no CloudDrop account and no AWS credentials; they open the link, see the file details and a preview, and download it while the link is valid. That is the idea: upload once, share on your terms.

**[Handover · 2:15]**

To see how that works, [Person 2] will take you through the architecture.

---

## Person 2 — Architecture, flow, security
**Slides 4–6 · 2:20 – 4:40**

**[Slide 4 · 2:20]**

Thank you, [Person 1]. CloudDrop uses six managed services and no servers. CloudFront hosts the React application and the public share page. Cognito provides invite-only sign-in and issues the identity token. API Gateway validates that token with a JWT authorizer and routes each request to one of three Lambda functions: files, shares, and public-download. DynamoDB stores the file and link metadata, including expiry and revocation state. S3 stores the documents privately. There is no EC2 instance, no container, and no database server to patch. Each service scales on its own, and at demo volume the cost is effectively zero.

**[Slide 5 · 3:10]**

There are two paths. On upload, Lambda never receives the file. It validates the request and returns a pre-signed POST; the browser sends the file straight to S3, where a size condition rejects anything over two megabytes. A completion call runs a HeadObject check and marks the file ready.

On access, the recipient opens a CloudFront page at `/s/{token}`. The public Lambda hashes the token and checks DynamoDB: is the file ready, is the link active, has it expired, and is it under the download cap? Only then does it return a fresh S3 URL valid for sixty seconds. That is the key decision. A raw pre-signed URL cannot be revoked; S3 will honour it until it expires. Issuing the URL after the check makes revocation real.

**[Slide 6 · 4:10]**

The result is security enforced in code, not in the interface: a private bucket, 256-bit tokens with only their hashes indexed, revocation checked on every request, 60-second download URLs, least-privilege roles for each function, and hard limits on file size, active links, downloads, and expiry. [Person 3] will show the product and what we measured.

---

## Person 3 — Product, results, lessons, close
**Slides 7–10 · 4:40 – 7:00**

**[Slide 7 · 4:40]**

Thank you, [Person 2]. Here is the deployed product on CloudFront. The landing page is invite-only; there is no public sign-up. The workspace shows the upload panel, storage usage, active-link count, and the owner's file list. The recipient page is deliberately smaller: one file, its size, its expiry, a preview, and a download button. The recipient never sees the workspace and never creates an account. This is the deployed build, not a mock.

**[Slide 8 · 5:25]**

The results are measured, not assumed. The backend suite has twelve tests, and all twelve pass. On the live stack, revoked and expired links return 410 on the very next request. A download URL lives for sixty seconds. A second account cannot see or fetch the first account's files, and a raw S3 object URL returns 403. The expected demo cost is under five cents, with zero servers running.

**[Slide 9 · 6:00]**

Three lessons stand out. First, a pre-signed URL is a capability, not a permission. Once issued, it must be honoured, so the check has to happen before the URL is created. Second, keep file bytes out of the request path; direct-to-S3 uploads avoid Lambda's payload limit and keep the API tier small. Third, DynamoDB TTL is cleanup, not access control. TTL can lag by up to forty-eight hours, so expiry and revocation must be checked explicitly on every request.

**[Slide 10 · 6:40]**

Next, we would add password-protected links, email delivery, malware scanning, an audit trail, and CI/CD. The full report covers the architecture, tests, cost, and limitations in more detail. Thank you — we are happy to take questions.

---

## Timing checkpoints

| Checkpoint | Target |
|---|---|
| Person 1 finishes | 2:20 |
| Person 2 finishes | 4:40 |
| Person 3 finishes | 7:00 |

## Delivery notes

- Do not read the slides word for word; the script is written to be spoken.
- Pause for one second after each slide change.
- Keep the handover short: one sentence, then stop.
- If running long, shorten the examples on Slides 2 and 5; never rush the final thank-you.
- Suggested casting for practice: Person 1 = Priyam, Person 2 = Dev, Person 3 = Ariha. Swap freely.
