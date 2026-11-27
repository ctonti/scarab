import { Client } from '@modelcontextprotocol/client';
import { StdioClientTransport } from '@modelcontextprotocol/client/stdio';

const [serverPath, probability] = process.argv.slice(2);
const client = new Client({ name: 'scarab-pilot', version: '0.1.0' });

try {
  await client.connect(new StdioClientTransport({
    command: process.execPath,
    args: [serverPath],
    env: { SCARAB_PROBABILITY: probability, SCARAB_LANGUAGE: 'it' },
  }));
  const result = await client.callTool({ name: 'scarab', arguments: {} });
  if (result.isError || !Object.hasOwn(result.structuredContent ?? {}, 'stimulus')) {
    throw new Error('Risultato Scarab mancante o non valido.');
  }
  const { stimulus } = result.structuredContent;
  if (!(probability === '0' ? stimulus === null : typeof stimulus === 'string' && stimulus)) {
    throw new Error('Risultato Scarab incompatibile con la condizione.');
  }
  process.stdout.write(JSON.stringify({ stimulus }) + '\n');
} finally {
  await client.close();
}
