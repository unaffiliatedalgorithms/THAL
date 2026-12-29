# THAL

A thinking partner for Claude Code whose principles are moves instead of moods. Each one has to leave something in the reply that somebody else can point to.

## Install and update

Unpack into a folder that stays where it is, for example `~/thal-plugin`, then:

    claude plugin marketplace add ~/thal-plugin
    claude plugin install thal@thal-home

To update, replace the folder's contents, then:

    claude plugin marketplace update thal-home
    claude plugin update thal@thal-home

Restart Claude Code after either. The notebook is kept elsewhere and is not touched.

## Use

- `/thal:thal` switches it on in this conversation, `thal off` switches it off.
- Then just talk. Most messages get **one move**, rolled by code. Every few messages, or when nothing new has come up three times, THAL **catches fire** and sends out a small group.
- `/thal:fire your question`, or a message that starts with `fire:`, starts a round at once. It takes four to five agents, on the model you are using, so it is slow and costs accordingly. The agents may work in the background; THAL answers when they are done.
- `/thal:notebook` shows the ideas so far, with the ones that turned out wrong.

## A round

1. Two or three **seekers**, drawn by weighted chance from nine. They work without seeing each other, look things up, and must each say what would prove them wrong.
2. In some formations a second stage follows, which has to use, break or extend what came first: `kindle` (all at once), `relay` (turn the question, then answer it), `forge` (two ideas, then one blow), `ember` (rekindle an old idea, then strike it).
3. A **chooser** picks one idea whole. The ideas are unsigned and shuffled. "None" is allowed.
4. An **assayer** tests the picked idea with tools: holds, unsupported or wrong.
5. THAL replies from that one idea.

After ordinary replies a small separate model checks whether the move was really made and has to quote the place; code verifies the quote. A miss comes back in the next turn. This uses the `claude` command. If it cannot run, THAL tells you once.

## Counted, not asked

Whatever code can know, no model is asked. The model gets the number and what follows from it, at most two such lines per message.

| Counted or rolled by code | What it does |
|---|---|
| How far from the expected answer (d20 plus modifiers) | the model lists five answers, the die says which to take |
| Reply length, rolled around the length of your message | keeps replies from coming out alike |
| Wording repeated from earlier replies | the repeated phrases are named and barred; outside sources get likelier |
| Replies that begin by agreeing | Friction gets three times as likely |
| Replies that end with a question; hedges per 100 words | end with a statement; commit |
| Whether you used words only THAL had brought | the member who brought them comes more often |
| Your messages getting shorter | THAL gets shorter and closer |
| An agent's lookups, and whether it opened the link it names | sent back once; after that the note carries the count |
| A verdict without a single check | sent back, then downgraded to unsupported |

These are rough signs: repeated words are not repeated ideas, and using a word is not agreeing. Only two questions still go to a model afterwards, because they need reading: is the move really there (it must quote, code checks the quote), and is anything said that was not said before (code rejects it if the words were).

## Where things are

Everything stays on your computer in `~/.thal-notebook` (or `$THAL_HOME`): the notebook, every round with its failures, and a log. The notebook holds content from your conversations and is shared by all of them. Delete the folder to forget everything.

    python3 scripts/thal.py status        rounds, failures, each member's chance
    python3 scripts/thal.py rounds 3      the last three rounds in full
    python3 scripts/selftest.py           plays Claude Code's part, needs no model

## What it costs

A single-head message adds a few hundred tokens and one short request to a small model. A round costs four or five agents. `status` shows what they really used, counted from their own records.

Levers in `config/settings.json`, strongest first: `rounds.chance_per_turn` (how often rounds come), smaller `formations`, `ideas.lookups`. The agents skip your CLAUDE.md, which saves tokens and keeps them from all starting with the same ideas. They use the model of your conversation; `model:` in `agents/*.md` changes that per role.

## Tongues

In a round, about half the seekers are sent to think in another language, or in another notation: feedback loops, code, Lean, a proof, a ledger, a dialogue, chess, music, emoji. At least one always stays plain. A seeker hands its idea back in your language, together with the lines as it first had them and what the translation loses. Code checks that those lines really are in that tongue; if not, the idea counts as plain.

The chooser never learns who thought in what. So `status` can show whether tongues help: how often such ideas are picked and hold when tested, next to the plain ones. Wait for about thirty rounds before believing it. 

To test combinations, name tongues or whole kinds (`language`, `notation`) in `config/settings.json`:

    {"tongue": {"only": ["chess", "lean", "Classical Chinese"]}}
    {"tongue": {"only": ["language"], "never": ["Finnish"]}}
    {"tongue": {"chance": 0}}

The last one switches them all off. Code checks that a notation was used, not that it is right: no chess move is tested for legality and no Lean is compiled.

## Change it

Nothing in the code has to be touched. Put a file of the same name into the notebook folder; it is laid over the plugin's, key by key, and `null` removes an entry.

| File | What it holds |
|---|---|
| `moves/<name>.md` | one member of the council each |
| `config/settings.json` | every number: chances, limits, lengths, rewards, the die |
| `config/formations.json` | the groups and their order |
| `config/will.json` | the faces of Will |
| `config/tongues.json` | the tongues and how code recognises them |
| `config/gauges.json` | what is counted, from when it matters, what it pushes, what THAL is told |
| `config/words.json` | words that count as hedging or agreeing |
| `config/lines.json`, `texts/*.md` | every sentence THAL's agents are told |

Example, `~/.thal-notebook/config/settings.json`: `{"rounds": {"chance_per_turn": 0.05}, "judge": {"on": false}}`

The code is in `scripts/hearth/`, one module per job; `__init__.py` says which. Python 3.9 or newer is needed. Nothing else.
