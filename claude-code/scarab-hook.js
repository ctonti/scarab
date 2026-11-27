import { createHash } from 'node:crypto';
import { mkdir, open, readFile, rename, unlink, writeFile } from 'node:fs/promises';
import { homedir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

const event = 'UserPromptSubmit';
const language = process.env.SCARAB_LANGUAGE ?? 'en';
const mode = process.env.SCARAB_MODE ?? 'ambient';
const context = {
  it: {
    label: 'Dato ambientale Scarab (facoltativo)',
    instruction: 'Per questa sola risposta, cerca un collegamento concreto fra una proprietà, relazione o dinamica dello stimolo e il compito. Usalo se lo ritieni pertinente, oppure prosegui con un’altra idea. Rispetta i vincoli del compito.',
  },
  en: {
    label: 'Scarab ambient stimulus (optional)',
    instruction: 'For this response only, look for a concrete connection between a property, relationship, or dynamic of the stimulus and the task. Use it if it helps, or continue with another idea. Respect the constraints of the task.',
  },
};
const stateDirectory = process.env.SCARAB_STATE_DIR ??
  join(process.env.XDG_CACHE_HOME || join(homedir(), '.cache'), 'scarab', 'claude-code');
const diagnostics = process.env.SCARAB_DIAGNOSTICS === '1';

function report(result) {
  if (diagnostics) process.stderr.write(`[scarab-hook] ${result}\n`);
}

async function draw() {
  const [{ Client }, { StdioClientTransport }] = await Promise.all([
    import('@modelcontextprotocol/client'),
    import('@modelcontextprotocol/client/stdio'),
  ]);
  const client = new Client({ name: 'scarab-claude-code', version: '0.2.0' });
  const transport = new StdioClientTransport({
    command: process.execPath,
    args: [fileURLToPath(new URL('../server.js', import.meta.url))],
    env: {
      SCARAB_REPRESENTATION: 'minimal',
      SCARAB_LANGUAGE: language,
      ...(process.env.SCARAB_PROBABILITY === undefined ? {} : {
        SCARAB_PROBABILITY: process.env.SCARAB_PROBABILITY,
      }),
      ...(process.env.SCARAB_CORPUS === undefined ? {} : {
        SCARAB_CORPUS: process.env.SCARAB_CORPUS,
      }),
    },
  });

  try {
    await client.connect(transport, { timeout: 1200 });
    const result = await client.callTool({ name: 'scarab', arguments: {} }, { timeout: 800 });
    const stimulus = result.structuredContent?.stimulus;
    if (result.isError || !(stimulus === null || typeof stimulus === 'string' && stimulus.trim())) {
      throw new Error('Esito MCP non valido');
    }
    return stimulus;
  } finally {
    await client.close();
  }
}

async function handle(sessionId) {
  await mkdir(stateDirectory, { recursive: true, mode: 0o700 });
  const key = createHash('sha256').update(sessionId).digest('hex');
  const state = join(stateDirectory, `${key}.json`);
  const lockPath = join(stateDirectory, `${key}.lock`);
  const lock = await open(lockPath, 'wx', 0o600);
  const temporary = `${state}.${process.pid}`;

  try {
    const remaining = await readFile(state, 'utf8').then(JSON.parse, (error) => {
      if (error.code === 'ENOENT') return 0;
      throw error;
    });
    if (![0, 1, 2].includes(remaining)) throw new Error('Pausa non valida');

    const stimulus = remaining ? null : await draw();
    const next = remaining ? remaining - 1 : stimulus === null ? 0 : 2;
    if (next !== remaining) {
      if (next === 0) {
        await unlink(state);
      } else {
        await writeFile(temporary, JSON.stringify(next), { mode: 0o600 });
        await rename(temporary, state);
      }
    }
    report(remaining ? 'pausa' : stimulus === null ? 'nullo' : 'stimolo');
    if (stimulus === null) return;

    const { label, instruction } = context[language];
    const block = `${label}: ${JSON.stringify({ stimulus })}`;
    const additionalContext = mode === 'guided' ? `${block}\n${instruction}` : block;
    process.stdout.write(`${JSON.stringify({ hookSpecificOutput: { hookEventName: event, additionalContext } })}\n`);
  } finally {
    await lock.close();
    await unlink(lockPath);
  }
}

try {
  process.stdin.setEncoding('utf8');
  let input = '';
  for await (const chunk of process.stdin) input += chunk;
  const { hook_event_name: receivedEvent, session_id: sessionId } = JSON.parse(input);
  if (receivedEvent === event && typeof sessionId === 'string' && sessionId) {
    await handle(sessionId);
  }
} catch (error) {
  report(error.code === 'EEXIST' ? 'occupato' : 'indisponibile');
}
