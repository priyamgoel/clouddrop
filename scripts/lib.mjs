import { execFileSync } from 'node:child_process';

export const stackName = process.env.STACK_NAME || 'clouddrop';
export const region =
  process.env.AWS_REGION || process.env.AWS_DEFAULT_REGION || 'ap-south-1';
export const profile = process.env.AWS_PROFILE || '';

export function aws(args, options = {}) {
  const fullArgs = [...args];

  if (profile) fullArgs.push('--profile', profile);
  if (region) fullArgs.push('--region', region);

  return execFileSync('aws', fullArgs, {
    encoding: 'utf8',
    ...options,
  });
}

export function stackOutputs(name = stackName) {
  let raw;

  try {
    raw = aws([
      'cloudformation',
      'describe-stacks',
      '--stack-name',
      name,
      '--query',
      'Stacks[0].Outputs',
      '--output',
      'json',
    ]);
  } catch (error) {
    const detail = String(error.stderr || error.message);
    throw new Error(
      `Could not read stack "${name}". Deploy it first with "sam deploy --guided".\n${detail}`,
    );
  }

  return JSON.parse(raw).map((item) => ({
    OutputKey: item.OutputKey,
    OutputValue: item.OutputValue,
  }));
}

export function outputMap(name = stackName) {
  return Object.fromEntries(stackOutputs(name).map((item) => [item.OutputKey, item.OutputValue]));
}
