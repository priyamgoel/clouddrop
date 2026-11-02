import { useState, type FormEvent } from 'react';
import { signInUser } from '../auth';

interface Props {
  onSignedIn: (email: string) => void;
}

export function AuthScreen({ onSignedIn }: Props) {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError('');

    try {
      const result = await signInUser(email.trim(), password);

      if (result.isSignedIn) {
        onSignedIn(email.trim());
        return;
      }

      if (result.nextStep.signInStep === 'CONFIRM_SIGN_UP') {
        throw new Error(
          'This account still needs email verification. Contact the administrator.',
        );
      }

      throw new Error(`Additional sign-in step required: ${result.nextStep.signInStep}`);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Something went wrong.');
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="landing">
      <header className="site-nav">
        <a className="brand" href="/" aria-label="CloudDrop home">
          <span className="brand-mark">CD</span>
          <span className="brand-word">CloudDrop</span>
        </a>

        <nav className="site-nav-links" aria-label="Main navigation">
          <a href="#how-it-works">How it works</a>
          <a href="#limits">Limits</a>
          <a href="#security">Security</a>
        </nav>

        <span className="nav-badge">
          <span className="live-dot" />
          Serverless on AWS
        </span>
      </header>

      <main>
        <section className="hero">
          <div className="hero-copy">
            <span className="pill">
              <span className="pill-dot" />
              Invite-only private file sharing
            </span>

            <h1>
              Share files,
              <br />
              <span className="serif">not</span> your account.
            </h1>

            <p className="hero-sub">
              CloudDrop is a private workspace for documents and the links that carry
              them. Upload once, set an expiry, and revoke access whenever you want.
              Recipients never need to sign in.
            </p>

            <ul className="hero-points">
              <li>
                <CheckIcon />
                Files stay in a private S3 bucket
              </li>
              <li>
                <CheckIcon />
                Links expire automatically
              </li>
              <li>
                <CheckIcon />
                Revoke access in one click
              </li>
            </ul>

            <div className="hero-note">
              <div className="avatar-stack" aria-hidden="true">
                <span>P</span>
                <span>A</span>
                <span>D</span>
              </div>
              <p>Built for teams that share documents they actually care about.</p>
            </div>
          </div>

          <div className="auth-stage">
            <div className="float-card float-file" aria-hidden="true">
              <span className="float-icon pdf">PDF</span>
              <div>
                <strong>Q4-report.pdf</strong>
                <span>2.4 MB - private</span>
              </div>
            </div>

            <div className="float-card float-link" aria-hidden="true">
              <span className="live-dot" />
              <div>
                <strong>clouddrop.app/s/9f2c...</strong>
                <span>Expires in 1 hour</span>
              </div>
            </div>

            <div className="float-card float-status" aria-hidden="true">
              <span className="status-check">
                <CheckIcon />
              </span>
              <div>
                <strong>Link revoked</strong>
                <span>Access ends instantly</span>
              </div>
            </div>

            <section className="auth-panel" aria-labelledby="auth-title">
              <div className="auth-panel-head">
                <span className="eyebrow">Invite only</span>
                <h2 id="auth-title">Sign in to CloudDrop</h2>
                <p>Use the account created for you by the administrator.</p>
              </div>

              <form className="stack" onSubmit={handleSubmit}>
                <label className="field">
                  <span>Email</span>
                  <input
                    type="email"
                    value={email}
                    onChange={(event) => setEmail(event.target.value)}
                    placeholder="you@example.com"
                    autoComplete="email"
                    required
                  />
                </label>

                <label className="field">
                  <span>Password</span>
                  <input
                    type="password"
                    value={password}
                    onChange={(event) => setPassword(event.target.value)}
                    placeholder="At least 8 characters"
                    autoComplete="current-password"
                    required
                    minLength={8}
                  />
                </label>

                {error && <div className="alert error">{error}</div>}

                <button className="button primary wide" type="submit" disabled={busy}>
                  {busy ? 'Please wait...' : 'Sign in'}
                </button>
              </form>

              <p className="fine-print">
                Invite-only accounts. 2 MB per file, 100 MB storage per account, and up to
                5 active links per account. Contact the administrator for access.
              </p>
            </section>
          </div>
        </section>

        <section className="logo-strip" aria-label="Built on AWS">
          <span>Built on</span>
          <div className="logo-list">
            <span>Cognito</span>
            <span>S3</span>
            <span>Lambda</span>
            <span>DynamoDB</span>
            <span>API Gateway</span>
          </div>
        </section>

        <section className="feature-section" id="how-it-works">
          <div className="section-head">
            <span className="eyebrow">How it works</span>
            <h2>
              Upload once.
              <br />
              Share on your terms.
            </h2>
            <p>
              A controlled handoff, not a shared drive. CloudDrop keeps the file private
              and puts the rules around the link.
            </p>
          </div>

          <div className="feature-grid">
            <article className="feature-card">
              <div className="feature-icon">
                <LockIcon />
              </div>
              <h3>Private by default</h3>
              <p>
                Files land in a private S3 bucket with public access fully blocked. No
                shared links to guess, no directory to browse.
              </p>
              <div className="mini-panel mini-file">
                <span className="float-icon pdf">PDF</span>
                <div>
                  <strong>Board-notes.pdf</strong>
                  <span>Private - 1.8 MB</span>
                </div>
                <span className="chip ready">Stored</span>
              </div>
            </article>

            <article className="feature-card">
              <div className="feature-icon">
                <ClockIcon />
              </div>
              <h3>Links with a clock</h3>
              <p>
                Choose an expiry from five minutes to seven days. When the clock runs
                out, the link stops working automatically.
              </p>
              <div className="mini-panel mini-link">
                <span className="live-dot" />
                <code>clouddrop.app/s/9f2c...</code>
                <span className="chip pending">59:42</span>
              </div>
            </article>

            <article className="feature-card">
              <div className="feature-icon">
                <RevokeIcon />
              </div>
              <h3>Revoke instantly</h3>
              <p>
                Changed your mind? Revoke the link and every future request is checked
                against DynamoDB before a download is served.
              </p>
              <div className="mini-panel mini-revoked">
                <span className="chip revoked">Revoked</span>
                <div>
                  <strong>Access denied</strong>
                  <span>Checked server-side</span>
                </div>
              </div>
            </article>
          </div>
        </section>

        <section className="limits-section" id="limits">
          <div className="section-head">
            <span className="eyebrow">Built-in limits</span>
            <h2>
              Small by design.
              <br />
              Safer by default.
            </h2>
            <p>
              Every account gets the same guardrails. They keep storage and bandwidth
              predictable, and make casual abuse less attractive.
            </p>
          </div>

          <div className="limits-grid">
            <div className="limit-card">
              <strong>2 MB</strong>
              <span>per file</span>
            </div>
            <div className="limit-card">
              <strong>Unlimited</strong>
              <span>file count, within 100 MB</span>
            </div>
            <div className="limit-card">
              <strong>100 MB</strong>
              <span>storage per account</span>
            </div>
            <div className="limit-card">
              <strong>5</strong>
              <span>active links per account</span>
            </div>
            <div className="limit-card">
              <strong>50</strong>
              <span>downloads per link</span>
            </div>
            <div className="limit-card">
              <strong>7 days</strong>
              <span>maximum link expiry</span>
            </div>
          </div>

          <div className="limits-note">
            <span className="live-dot" />
            Allowed files: PDF, PNG, JPG, WEBP, TXT, DOCX. Accounts are invite-only.
          </div>
        </section>

        <section className="statement" id="security">
          <span className="eyebrow">Security, by design</span>
          <h2>
            It&apos;s not a shared drive.
            <br />
            <span className="statement-muted">It&apos;s a controlled handoff.</span>
          </h2>
          <p>
            Every share link is a 256-bit random token, stored only as a hash. The final
            S3 download URL is generated at access time and expires in sixty seconds.
          </p>

          <div className="statement-metrics">
            <div>
              <strong>256-bit</strong>
              <span>share tokens</span>
            </div>
            <div>
              <strong>60s</strong>
              <span>download URLs</span>
            </div>
            <div>
              <strong>0</strong>
              <span>recipient logins</span>
            </div>
          </div>
        </section>
      </main>

      <footer className="site-footer">
        <div className="brand">
          <span className="brand-mark small">CD</span>
          <span className="brand-word">CloudDrop</span>
        </div>
        <p>Serverless document sharing, built on AWS.</p>
        <span>Cognito - S3 - Lambda - DynamoDB - API Gateway</span>
      </footer>
    </div>
  );
}

function CheckIcon() {
  return (
    <svg viewBox="0 0 20 20" fill="none" aria-hidden="true">
      <path
        d="m4.5 10.5 3.4 3.4 7.6-8"
        stroke="currentColor"
        strokeWidth="1.8"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

function LockIcon() {
  return (
    <svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <rect x="5" y="10" width="14" height="10" rx="3" stroke="currentColor" strokeWidth="1.6" />
      <path d="M8.5 10V7.8a3.5 3.5 0 1 1 7 0V10" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" />
      <circle cx="12" cy="15" r="1.3" fill="currentColor" />
    </svg>
  );
}

function ClockIcon() {
  return (
    <svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <circle cx="12" cy="12" r="8.2" stroke="currentColor" strokeWidth="1.6" />
      <path d="M12 7.5V12l3 2" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

function RevokeIcon() {
  return (
    <svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path d="M6 7h12M9 7V5.5h6V7m-7.5 0 .7 11h7.6l.7-11" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" />
      <path d="M10.5 10.5v4.5M13.5 10.5v4.5" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" />
    </svg>
  );
}
