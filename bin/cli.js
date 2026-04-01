#!/usr/bin/env node
'use strict';

const { program } = require('../dist/cli/index');

// Load config from default locations
const { config } = require('../dist/config');
config.loadConfig();

// Run CLI
program.parse(process.argv);
