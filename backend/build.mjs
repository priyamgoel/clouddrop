import { build } from 'esbuild';

const entries = {
  files: 'src/handlers/files.ts',
  shares: 'src/handlers/shares.ts',
  'public-download': 'src/handlers/public-download.ts',
};

await build({
  entryPoints: entries,
  outdir: 'dist',
  bundle: true,
  platform: 'node',
  target: 'node22',
  format: 'cjs',
  sourcemap: false,
  minify: false,
  logLevel: 'info',
  external: [],
});
