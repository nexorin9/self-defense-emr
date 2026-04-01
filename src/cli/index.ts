#!/usr/bin/env node
import { Command } from 'commander';
import { analyzeCommand } from '../commands/analyze';
import { batchCommand } from '../commands/batch';
import { interactiveCommand } from '../commands/interactive';
import { reportCommand } from '../commands/report';
import { config } from '../config';
import { logger } from '../logger';

const program = new Command();

program
  .name('sdemr')
  .description('病历自辩护生成与审查系统 - Medical Record Self-Defense System')
  .version('1.0.0')
  .option('-v, --verbose', '输出详细日志', false)
  .option('-c, --config <path>', '配置文件路径')
  .hook('preAction', (thisCommand) => {
    const opts = thisCommand.opts();
    if (opts.verbose) {
      logger.setVerbose(true);
    }
    if (opts.config) {
      config.loadConfig(opts.config);
    }
  });

program.addCommand(analyzeCommand);
program.addCommand(batchCommand);
program.addCommand(interactiveCommand);
program.addCommand(reportCommand);

program.action(() => {
  program.help();
});

export { program };
