// Production deploy with an out-of-order guard.
//
// Cloudflare Workers Builds can run builds late or out of order (for example a
// queued build for an older merge finishing after a newer one). A plain
// `wrangler deploy` would then put the older code live. This script tags every
// deploy with the commit time and skips the deploy when the live version was
// built from a newer commit. If the guard cannot read the live version for any
// reason it deploys normally, so a deploy is never blocked by the guard itself.
//
//   npm run deploy                 -> guarded production deploy
//   npm run deploy -- --dry-run    -> plain wrangler dry run (no guard)
//   FORCE_DEPLOY=1 npm run deploy  -> deploy even if an older commit
import { execFileSync, spawnSync } from 'node:child_process';

const args = process.argv.slice(2);
const wrangler = (list, opts = {}) =>
  execFileSync('npx', ['wrangler', ...list], { encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'], ...opts });
const run = list => {
  const r = spawnSync('npx', ['wrangler', ...list], { stdio: 'inherit' });
  process.exit(r.status ?? 1);
};

if (args.includes('--dry-run')) run(['deploy', ...args]);

let commitTime = 0, sha = process.env.WORKERS_CI_COMMIT_SHA || '';
try {
  commitTime = Number(execFileSync('git', ['log', '-1', '--format=%ct'], { encoding: 'utf8' }).trim());
  sha ||= execFileSync('git', ['rev-parse', 'HEAD'], { encoding: 'utf8' }).trim();
} catch {
  console.warn('[deploy] Could not read the commit time; deploying without the order check.');
}

const tagOf = time => `commit-${time}`;
const timeOf = tag => Number(/^commit-(\d{9,})$/.exec(tag || '')?.[1] || 0);

function liveCommitTime() {
  const status = JSON.parse(wrangler(['deployments', 'status', '--json']));
  const versions = status.versions || status.deployment?.versions || [];
  let newest = 0;
  for (const v of versions) {
    const id = v.version_id || v.id;
    if (!id) continue;
    const view = JSON.parse(wrangler(['versions', 'view', id, '--json']));
    const ann = view.annotations || view.metadata?.annotations || {};
    newest = Math.max(newest, timeOf(ann['workers/tag'] || view.tag));
  }
  return newest;
}

if (commitTime && !process.env.FORCE_DEPLOY) {
  try {
    const live = liveCommitTime();
    if (live > commitTime) {
      console.log(`[deploy] Skipped: the live version was built from a newer commit (${new Date(live * 1000).toISOString()}) ` +
        `than this build (${new Date(commitTime * 1000).toISOString()}, ${sha.slice(0, 7)}). Nothing to do.`);
      process.exit(0);
    }
    console.log(`[deploy] Live version is ${live ? 'older' : 'untagged'}; deploying ${sha.slice(0, 7)}.`);
  } catch (error) {
    console.warn(`[deploy] Could not check the live version (${error.message.split('\n')[0]}); deploying anyway.`);
  }
}

const extra = commitTime ? ['--tag', tagOf(commitTime), '--message', `${sha.slice(0, 7)} ${new Date(commitTime * 1000).toISOString()}`.slice(0, 100)] : [];
run(['deploy', ...extra, ...args]);
