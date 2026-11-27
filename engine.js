import { z } from 'zod';

const lengths = { minimal: 40, synthetic: 180, extended: 480 };
const intensities = Object.keys(lengths);
const languages = ['it', 'en'];
const text = (max) => z.string().max(max).refine((value) => value.trim().length > 0);

const elementSchema = z.strictObject({
  id: z.string().min(1),
  representations: z.strictObject({
    minimal: text(lengths.minimal),
    synthetic: text(lengths.synthetic),
    extended: text(lengths.extended),
  }),
});

const corpusSchema = z.strictObject({
  version: z.string().min(1),
  language: z.enum(languages),
  pools: z.record(z.string().min(1), z.array(elementSchema).min(1)),
});

export function parseLanguage(value = 'en') {
  if (!languages.includes(value)) {
    throw new Error('SCARAB_LANGUAGE must be it or en.');
  }
  return value;
}

export function parseCorpus(value) {
  const { pools } = corpusSchema.parse(value);
  const groups = Object.values(pools);
  if (groups.length === 0) {
    throw new Error('The corpus must contain at least one family.');
  }
  const ids = new Set();
  for (const group of groups) {
    for (const { id } of group) {
      if (ids.has(id)) {
        throw new Error(`Duplicate corpus ID: ${id}`);
      }
      ids.add(id);
    }
  }
  return groups;
}

export function parseProbability(value = '0.05') {
  if (!/^(?:0(?:\.\d+)?|1(?:\.0+)?|\.\d+)$/.test(value)) {
    throw new Error('SCARAB_PROBABILITY must be a decimal between 0 and 1.');
  }
  return Number(value);
}

export function parseRepresentation(value) {
  if (value !== undefined && !intensities.includes(value)) {
    throw new Error('SCARAB_REPRESENTATION must be minimal, synthetic or extended.');
  }
  return value;
}

export function drawStimulus(pools, probability, random = Math.random, representation) {
  if (random() >= probability) {
    return null;
  }

  const pool = pools[Math.floor(random() * pools.length)];
  const element = pool[Math.floor(random() * pool.length)];
  const intensity = representation ?? intensities[Math.floor(random() * intensities.length)];
  return element.representations[intensity];
}
