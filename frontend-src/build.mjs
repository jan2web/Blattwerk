import { build } from 'esbuild';
import { rm } from 'node:fs/promises';

const outdir = '../custom_components/blattwerk/frontend';
await rm(outdir, { recursive: true, force: true });
await build({
  entryPoints: ['src/panel.js'],
  outdir,
  bundle: true,
  format: 'esm',
  minify: true,
  target: ['es2022', 'safari16'],
  legalComments: 'eof',
  logLevel: 'info',
});
