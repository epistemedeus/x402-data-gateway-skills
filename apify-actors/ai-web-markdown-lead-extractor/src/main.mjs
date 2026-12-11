import { createRuntime } from './apify-compat.mjs';
import { run } from './extract.mjs';
import { startStandbyServer } from './standby.mjs';

const onPlatform = process.env.APIFY_IS_AT_HOME === '1' || process.env.APIFY_IS_AT_HOME === 'true';
const runtime = await createRuntime();
const allowLoopback = !onPlatform && process.env.ACTOR_ALLOW_LOOPBACK === '1';

try {
  await runtime.init();
  if (process.env.APIFY_META_ORIGIN === 'STANDBY') {
    await startStandbyServer(runtime, { allowLoopback });
  } else {
    const input = await runtime.getInput();
    await run(input, runtime, { allowLoopback });
    await runtime.exit();
  }
} catch (error) {
  runtime.log.error(error instanceof Error ? error.message : 'Actor failed');
  await runtime.fail(error);
}
