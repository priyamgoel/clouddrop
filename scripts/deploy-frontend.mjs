import { execSync } from 'node:child_process';
import { resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { aws, outputMap } from './lib.mjs';

const root = resolve(fileURLToPath(new URL('..', import.meta.url)));
const frontendDir = resolve(root, 'frontend');
const outputs = outputMap();

const required = [
  'ApiUrl',
  'UserPoolId',
  'UserPoolClientId',
  'FrontendBucketName',
  'DistributionId',
  'Region',
  'FrontendUrl',
];

for (const key of required) {
  if (!outputs[key]) {
    throw new Error(`Missing output "${key}" from the CloudFormation stack.`);
  }
}

console.log('Building the frontend with the deployed API and Cognito settings...');

execSync('npm run build', {
  cwd: frontendDir,
  stdio: 'inherit',
  shell: true,
  env: {
    ...process.env,
    VITE_API_URL: outputs.ApiUrl,
    VITE_USER_POOL_ID: outputs.UserPoolId,
    VITE_USER_POOL_CLIENT_ID: outputs.UserPoolClientId,
    VITE_REGION: outputs.Region,
  },
});

console.log('Uploading the frontend to S3...');

aws(
  ['s3', 'sync', resolve(frontendDir, 'dist'), `s3://${outputs.FrontendBucketName}`, '--delete'],
  { stdio: 'inherit' },
);

console.log('Invalidating the CloudFront cache...');

aws(
  [
    'cloudfront',
    'create-invalidation',
    '--distribution-id',
    outputs.DistributionId,
    '--paths',
    '/*',
  ],
  { stdio: 'inherit' },
);

console.log(`\nFrontend deployed: ${outputs.FrontendUrl}`);
console.log('CloudFront can take a minute or two to show the new build.');
