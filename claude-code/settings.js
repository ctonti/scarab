import { fileURLToPath } from 'node:url';

const settings = {
  hooks: {
    UserPromptSubmit: [{
      hooks: [{
        type: 'command',
        command: process.execPath,
        args: [fileURLToPath(new URL('./scarab-hook.js', import.meta.url))],
        timeout: 4,
      }],
    }],
  },
};

process.stdout.write(`${JSON.stringify(settings)}\n`);
