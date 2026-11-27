# Scarab

**An unexpected event for a conversation with a language model.**

[Try Scarab](#try-it-in-claude-code) · [The corpus](corpus/README.md) · [512-conversation report (PDF)](https://github.com/ctonti/scarab/releases/download/report-v2/scarab-experimental-report.pdf) · [Pilot report (PDF)](https://github.com/ctonti/scarab/releases/download/v0.2.0/scarab-experimental-report.pdf) · [Software release 0.2.0](https://github.com/ctonti/scarab/releases/tag/v0.2.0)

The [updated experimental report](output/pdf/scarab-experimental-report.pdf) covers 512 English-language conversations and retains the earlier 48-conversation study as a pilot.

While a patient was telling Carl Gustav Jung about a dream in which she received a golden scarab, he heard a beetle tapping at the window. He opened it and caught a rose chafer. In his account, the encounter mattered because of what the two events came to mean together. Jung discussed it in his 1952 essay on synchronicity. [C. G. Jung, *Synchronicity*, CW 8, §§ 843, 849–850, 982](https://press.princeton.edu/books/paperback/9780691150505/synchronicity)

Scarab adapts that situation to language models. A small local process occasionally draws a phrase from a corpus it cannot match to the conversation. The client brings that phrase into context as an ambient stimulus. The model is free to find a connection, reinterpret it, or carry on.

The engineering hypothesis is testable. A context-independent input may change the distribution of proposals once the model reads it. The draw is independent of the task. Any effect on the response would occur through the changed input. We measure observable decisions across repeated runs, including ordinary variation between controls.

## Try it in Claude Code

Requires Node.js 22+ and a signed-in Claude Code installation. From the repository directory, on macOS or a POSIX shell:

```sh
npm ci --omit=dev
SCARAB_PROBABILITY=1 claude --settings "$(node claude-code/settings.js)"
```

Ask an open-ended question. The first user turn receives a short stimulus and the next two receive no new draw. For ordinary use, omit `SCARAB_PROBABILITY` to use 5% per eligible turn. Claude Code receives the stimulus as context alongside the prompt. [Claude Code hooks](https://code.claude.com/docs/en/hooks)

The ambient preset presents the stimulus in a labelled block. For a side-by-side demo, start two fresh sessions with the same prompt. Set `SCARAB_MODE=guided SCARAB_PROBABILITY=1` for one session and `SCARAB_PROBABILITY=0` for the other. The guided mode invites the model to look for a connection and leaves its use optional.

## Use another MCP client

Point a local stdio MCP configuration at `node /absolute/path/to/scarab/server.js` and call `scarab()` with empty arguments. It returns `{"stimulus":null}` or a string in `stimulus`. The client handles scheduling and delivery into the conversation.

| Setting | Default | Purpose |
|---|---|---|
| `SCARAB_LANGUAGE` | `en` | Selects the corpus and preset text. Set `it` to use Italian. |
| `SCARAB_PROBABILITY` | `0.05` | Sets the probability of a stimulus per call. Use `0` for a null control and `1` for a forced draw. |
| `SCARAB_CORPUS` | Bundled corpus | Absolute path to a custom corpus whose language matches the setting. |
| `SCARAB_MODE` | `ambient` | Claude Code can also use `guided` to reproduce the explicit invitation used in earlier pilots. |
| `SCARAB_REPRESENTATION` | Uniform draw | Direct MCP calls can use `minimal`, `synthetic`, or `extended`. The Claude Code preset requests `minimal`. |

The local server needs no account, network connection, or conversation contents. Your client handles model inference under its own settings. The Claude Code hook retains a per-session cooldown counter locally.

## Evidence and reproduction

The English confirmation study covered 512 conversations on 32 new tasks. The judges found a different practical mechanism alongside a visible cue link in 22 and 36 of 128 guided branches, 0 of 128 ambient branches for both judges, and 1 and 3 of 128 null-to-null comparisons. The primary ambient result fell short of the predefined criterion. The secondary guided result had the clearest evidence of cue-linked changes. [Confirmation protocol](pilot/confirmatory-protocol.json) · [Coded results](pilot/confirmatory-results.json) · [Replay commands](PILOTA.md#english-confirmation-study)

The first 48-conversation English study and its Italian companion remain available as pilots. To replay the English pilot, use:

```sh
run=$(mktemp -d)
python3 pilot/ambient.py "$run" --language en
python3 pilot/ambient.py "$run" --language en --judge claude-sonnet-5-5
python3 pilot/ambient.py "$run" --language en --judge claude-opus-5-5
```

[English protocol](pilot/protocollo-ambientale-en.json) · [English coded results](pilot/risultati-ambientale-en.json) · [Italian companion results](pilot/risultati-ambientale.json)

## Status

This is an experimental release candidate. It includes **216 concepts across 18 families**, with three forms of each concept in Italian and English. The historical pilots used smaller Italian corpora and are available separately. Install dependencies with `npm ci` and run `npm test` for the local checks.

[MIT licence](LICENSE) · [Italian guide and research archive](README.it.md)
