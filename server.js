import { readFile } from 'node:fs/promises';
import { McpServer } from '@modelcontextprotocol/server';
import { StdioServerTransport } from '@modelcontextprotocol/server/stdio';
import { z } from 'zod';
import { drawStimulus, parseCorpus, parseLanguage, parseProbability, parseRepresentation } from './engine.js';

async function main() {
  const probability = parseProbability(process.env.SCARAB_PROBABILITY);
  const language = parseLanguage(process.env.SCARAB_LANGUAGE);
  const representation = parseRepresentation(process.env.SCARAB_REPRESENTATION);
  const diagnostics = process.env.SCARAB_DIAGNOSTICS === '1';
  const manifest = JSON.parse(await readFile(new URL('./package.json', import.meta.url), 'utf8'));
  const corpusPath = process.env.SCARAB_CORPUS ?? new URL(`./corpus/${language}.json`, import.meta.url);
  const corpus = JSON.parse(await readFile(corpusPath, 'utf8'));
  const pools = parseCorpus(corpus);
  if (corpus.language !== language) {
    throw new Error('SCARAB_LANGUAGE does not match the corpus language.');
  }
  const server = new McpServer({ name: manifest.name, version: manifest.version });

  server.registerTool(
    'scarab',
    {
      description: language === 'it' ? 'Estrae uno stimolo semantico casuale. Il risultato può essere nullo.' :
        'Draws a random semantic stimulus. The result may be null.',
      inputSchema: z.strictObject({}),
      outputSchema: z.strictObject({ stimulus: z.string().nullable() }),
      annotations: { readOnlyHint: true, openWorldHint: false },
    },
    () => {
      const stimulus = drawStimulus(pools, probability, Math.random, representation);
      const result = { stimulus };
      if (diagnostics) {
        console.error(`[scarab] esito=${stimulus === null ? 'nullo' : 'stimolo'}`);
      }
      return {
        content: [{ type: 'text', text: JSON.stringify(result) }],
        structuredContent: result,
      };
    },
  );

  await server.connect(new StdioServerTransport());
}

main().catch((error) => {
  console.error(`[scarab] Startup failed: ${error.message}`);
  process.exitCode = 1;
});
