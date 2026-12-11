import { createRuntime } from './apify-compat.mjs';
import { run } from './scan.mjs';

const onPlatform = process.env.APIFY_IS_AT_HOME === '1' || process.env.APIFY_IS_AT_HOME === 'true';
const runtime = await createRuntime();

try {
  await runtime.init();
  const input = await runtime.getInput();
  await run(input, runtime, {
    apiBase: !onPlatform && process.env.ACTOR_GITHUB_API_BASE ? process.env.ACTOR_GITHUB_API_BASE : undefined,
  });
  await runtime.exit();
} catch (error) {
  runtime.log.error(error instanceof Error ? error.message : 'Actor failed');
  await runtime.fail(error);
}
