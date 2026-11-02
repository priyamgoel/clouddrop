import { randomUUID } from 'node:crypto';
import { aws, outputMap } from './lib.mjs';

function requireEnv(name) {
  const value = process.env[name];
  if (!value) {
    throw new Error(
      `${name} is not set. Export it before running this script; see "Seed demo users" in README.md.`,
    );
  }
  return value;
}

const defaultUsers = [
  {
    email: process.env.DEMO_OWNER_EMAIL || 'owner@clouddrop.demo',
    password: requireEnv('DEMO_OWNER_PASSWORD'),
    role: 'owner',
  },
  {
    email: process.env.DEMO_VIEWER_EMAIL || 'viewer@clouddrop.demo',
    password: requireEnv('DEMO_VIEWER_PASSWORD'),
    role: 'viewer (for isolation testing)',
  },
];

const extraUsers = process.argv.slice(2).map((email) => ({
  email,
  password: requireEnv('DEMO_PASSWORD'),
  role: 'invited user',
}));

const users = [...defaultUsers, ...extraUsers].filter(
  (user, index, all) => all.findIndex((candidate) => candidate.email === user.email) === index,
);

const outputs = outputMap();
const poolId = outputs.UserPoolId;

if (!poolId) {
  throw new Error('UserPoolId was not found in the stack outputs.');
}

for (const user of users) {
  try {
    aws(
      [
        'cognito-idp',
        'admin-create-user',
        '--user-pool-id',
        poolId,
        '--username',
        user.email,
        '--user-attributes',
        `Name=email,Value=${user.email}`,
        'Name=email_verified,Value=true',
        '--message-action',
        'SUPPRESS',
        '--temporary-password',
        `Temp#${randomUUID()}`,
      ],
      { stdio: ['ignore', 'pipe', 'pipe'] },
    );
    console.log(`Created ${user.role}: ${user.email}`);
  } catch (error) {
    const message = String(error.stderr || error.message);
    if (message.includes('UsernameExistsException')) {
      console.log(`Already exists: ${user.email}`);
    } else {
      console.error(`Could not create ${user.email}:\n${message}`);
      process.exitCode = 1;
      continue;
    }
  }

  aws(
    [
      'cognito-idp',
      'admin-set-user-password',
      '--user-pool-id',
      poolId,
      '--username',
      user.email,
      '--password',
      user.password,
      '--permanent',
    ],
    { stdio: ['ignore', 'pipe', 'pipe'] },
  );

  console.log(`  password: ${user.password}`);
}

console.log('\nAccounts are ready. Sign-up is disabled; create additional users by passing emails:');
console.log('  node scripts/seed-users.mjs person@example.com');
