import { realpathSync } from 'node:fs';
import { mkdir, writeFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import app from './lib/app.js';
import dss from './lib/datasafety.js';

const outputDir = new URL('../../DSS/', import.meta.url);

async function main (packageName) {
  if (!packageName || !/^\w+(?:\.\w+)*$/.test(packageName)) {
    throw new Error('Expected a Google Play package name');
  }

  const [details, safety] = await Promise.all([
    app({ appId: packageName }),
    dss({ appId: packageName })
  ]);

  // Keep the URL in this package's DSS, even when only the store listing has it.
  const privacyPolicyUrl = safety.privacyPolicyUrl?.trim() || details.privacyPolicy?.trim();
  if (!privacyPolicyUrl || !['https:', 'http:'].includes(new URL(privacyPolicyUrl).protocol)) {
    throw new Error('Missing or invalid privacy policy URL');
  }

  await mkdir(outputDir, { recursive: true });
  const file = new URL(packageName + '.json', outputDir);
  await writeFile(file, JSON.stringify({ ...safety, privacyPolicyUrl }, null, 2));
  console.log('Saved Data Safety details for ' + packageName);
}

if (process.argv[1] && fileURLToPath(import.meta.url) === realpathSync(process.argv[1])) {
  const packageName = process.argv[2];
  main(packageName).catch(error => {
    console.error('DSS scraping failed for ' + (packageName || '<missing package>'), error?.message || error);
    process.exitCode = 1;
  });
}
