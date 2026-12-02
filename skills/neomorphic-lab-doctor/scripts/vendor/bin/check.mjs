#!/usr/bin/env node
import { main } from '../lib/cli.mjs';

process.exit(await main(process.argv.slice(2), process.env));
