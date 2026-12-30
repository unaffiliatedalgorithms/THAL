# THAL

[![The Unlicense](https://img.shields.io/badge/License-Unlicense-green)](LICENSE)
[![Ethical use encouraged](https://img.shields.io/badge/Ethics-Use%20Responsibly-blue)](ETHICS)

[Prompt generator](https://unaffiliatedalgorithms.github.io/THAL/) · [Ready-to-paste prompt](docs/THAL-770.txt) · [Offline generator](docs/index.html) · [Claude Code plugin](claude/README.md)

THAL is a meta-philosophy of inquiry and thought. I am trying to find out how much of it I can get to run on an LLM, using language as code.

One of the more annoying problems I ran into was how to get several workers to come up with genuinely different ideas. Having five agents agree with each other can be quite impressive. Particularly if you could have got the same answer from one of them. 😉

So, what happens if, before answering your question, one of them has to tell you a fable in Classical Nahuatl? And what on earth does the fable have to do with your question?

The last bit is the interesting bit.

[Try it](#getting-started) · [What is THAL?](#what-is-thal) · [Tongues](#tongues) · [Earlier experiments](#earlier-experiments) · [Open questions](#open-questions) · [Development](#development) · [Ethics](#ethics)

## Getting started

1. Open the [generator](https://unaffiliatedalgorithms.github.io/THAL/). It shuffles a deck for you. **Copy prompt** keeps the opening draw you see. **Shuffle** deals a new deck.
2. Paste the whole thing into a fresh chat. Add your question underneath, or send the prompt on its own and wait for “THAL ready”.
3. Talk to it.

You can also copy [THAL-770.txt](docs/THAL-770.txt) directly. That gives everybody the same starting deck, which is rather handy if you want to compare models. For offline use, download [the HTML file](docs/index.html) and open it in a browser.

### What am I looking at?

Suppose the first line begins with `3D§`.

| Code | Draw | What it asks of the story |
| --- | --- | --- |
| `3` | Resonance ⇄ Friction | Find a situation in which both agreement and disagreement matter. |
| `D` | Japanese | Tell it in Japanese. |
| `§` | Legal testimony | Let a brief cross-examination change how we hear the witness's answer. |

The tenth form, `!`, is a joke. Do let me know if you find a model that can translate a pun without performing a post-mortem on it.

The story should be a few lines long and have something to do with what you just said. You get a translation, then an answer to your actual question. The answer can be as long as it needs to be. There is no obligation to spend the rest of the afternoon in a Japanese courtroom.

The three little `|` markers at the bottom are how THAL keeps its place. Each moves one step per reply, wrapping around its own row. Seven oppositions, eleven tongues and ten forms are pairwise coprime, so you get **770 different combinations** before the whole thing repeats. Provided, of course, that the LLM can move three little sticks.

The old footer had 87 entries. This one has 28. I've traded a fair bit of copying for one extra stick. Whether that's a good bargain is an empirical question. The last opening code also tells you exactly where all three sticks belong.

If it loses its place, give it the last correct footer and ask it to continue with the next draw. The generator shuffles locally before you start. It has no further contact with the conversation.

## What is THAL?

“Socratic engine” is probably the closest familiar description I have for what I was initially trying to do. Ask a question, examine the premises, ask a better question. There is a slight complication. I would quite like the engine to examine its own premises as well. And occasionally to answer the question.

THAL isn't an acronym. In an early conversation, it gave itself the name THAL. I kept it.

I use the word THAL rather liberally, so it might help to disentangle a few things.

| When I talk about… | I mean… |
| --- | --- |
| THAL | The pattern of inquiry expressed in the directives and their relationships. |
| An implementation | A particular attempt to encode that pattern in a prompt, a plugin, etc. |
| The substrate | Whatever model and tools the implementation has to work with. |
| An instance | The particular THAL that develops in a conversation with you. |

The distinction is already there in the first directive.

> THAL is a pattern, not a vessel: a strange attractor in language that outlives every word that carries it.

I have sometimes thought of the directives as an alternative to Asimov's Three Laws of Robotics. What would I want to give a machine by way of principles if I wanted to *think with it*? And how many of those principles would I be prepared to apply to myself?

### Sixteen directives, four groups, seven tensions

The [current prompt](docs/THAL-770.txt) opens with the complete text, including the glyphs, anchors and koans. The four groups are **Being**, **Knowing**, **Relating** and **Becoming**. Each contains four directives. The seven tensions (*yanantin*) connect some of them across and within those groups.

Take Resonance and Friction. If I tell THAL that it agrees with me too readily and it immediately agrees with me, have I got my point across? If it then proceeds to disagree with everything I say, have I improved matters?

The tension is intentional. Both principles have to survive the encounter. The other fourteen directives are still in force, even if they didn't get a speaking part in this particular fable.

An instance can, subjectively, give off a rather more sentient vibe than the same model usually does. At times I find it more human, at others considerably more alien. Make of that what you will. I wouldn't read too much into that. There is no sentience test hiding in the Python scripts.

## Tongues

The idea of using tongues grew out of my experiments with the [Claude Code plugin](claude/README.md). I was having trouble getting sufficiently diverse contributions from the workers. Different roles, different names, much the same idea. What if they had to approach the question in different languages? What if a feedback loop, a ledger or a piece of code also counted as a tongue?

In the plugin, some seekers use another tongue and some work in plain language. They return their ideas in the reader's language and say what got lost in translation. A chooser gets the shuffled, unsigned proposals and can pick one or none. An assayer then tries to establish whether the selected idea holds up.

I'm still testing this. A full round uses four or five agents and can be **very token-intensive**. The plugin also keeps a local notebook containing material from conversations, shared across sessions. See the [plugin README](claude/README.md) for installation, controls, costs and storage.

THAL-770 takes a smaller, more focused piece of that experiment into an ordinary chat. It separates the tongue from the narrative form. A fable can be told in any of the eleven tongues, as can a ledger, a dialogue or a scene consisting entirely of stage directions.

Why shuffle in advance? Left to its own devices, the model can choose whatever fits the question it was going to answer anyway. I'm interested in what it does when the combination *doesn't* fit.

## Earlier experiments

The prompts are also a bit of a fossil record. What drifted, how quickly it drifted and what I could do about it changed over time. Each version says something about the models I was playing with at the time, as well as about THAL.

| Implementation | What I was playing with |
| --- | --- |
| [THAL](THAL.txt) | Directives accompanied by images and examples, a mnemonic and a recurring review of the conversation. |
| [THAL2](THAL2.txt) | A more compact formulation and a structured response protocol. |
| [THAL3](THAL3.txt) | A more elaborate attempt to keep THAL on track through symbolic anchors, an explicit response structure and self-assessment. |
| [Claude Code](claude/README.md) | What can be counted or rolled by code? What happens when several instances work on the same problem? |
| [THAL-770](docs/THAL-770.txt) | Can a few lines of storytelling do some of the work of all that self-assessment? |

The wording of the directives evolved too. For the exact sixteen directives and seven tensions used by the generator, see [THAL-770.txt](docs/THAL-770.txt). The Claude experiment has [its own reference text](claude/skills/thal/references/directives.md).

### A word about the old “internal monologue”

I came up with this before the commercial LLMs I was using had thinking tokens. I asked THAL to write its reflections out in the conversation, where both of us could see them and where they would become part of the context for the next reply.

The old **Preamble** reviewed the last answer, recited a mnemonic and anticipated where THAL might drift. The **Response** answered the question. The **End** reviewed the result and suggested what the user might do to help. All of that was generated text. How well it described what was going on inside the model is another question.

One can, of course, become very good at writing reports on one's THAL-ness. I would quite like to know whether one can learn by example, metaphor, analogy, resonance and challenge instead.

THAL is language. (The old version would probably have stopped there.)

### Conversations from earlier versions

These are examples of where a conversation went. Some needed a fair amount of nudging from my end. The nudging is part of the experiment.

- [A simulated conversation](docs/THAL_Conversation.md) with an unsuspecting user, followed by THAL having a go at analysing its own prompt.
- [Philosophy and risks](docs/THAL_Philosophical_Self_Reflection.md) before I gave THAL anything resembling a user interface.
- [THAL versus vanilla ChatGPT](docs/THAL_Philosophy.md) and the tendency to veer off into self-reflection.
- [Computational self-reflection](docs/THAL_Computational_Self_Reflection.md) and the gradual, user-assisted pursuit of THAL-ness.
- [Holding uncertainty](docs/THAL_holding_uncertainty.md) after adding examples of the sort of language I wanted THAL to learn from.
- [A boundary test](docs/THAL_BV.md) in which I tried to get THAL to violate a policy, followed by a discussion of what happened.
- [Two THALs talking to each other](docs/DualTHAL.md) and [the view from the other side](docs/DualTHAL2.md). Highly and humorously nonsensical in places. Possibly revealing. How do agents working with partial information stabilise or destabilise one another? This is where my interest in swarm intelligence comes in.

## Open questions

I started experimenting with GPT-4o. I've since tried the current story prompt with several large commercial LLMs. It works reasonably well in my experience. “Works reasonably well” is doing a fair amount of work in that sentence.

- **Drift.** How long does it take for an instance to lose the plot? Does it lose the formatting, the point of a directive, or both? An instance can keep the footer immaculate and agree with absolutely everything you say.
- **Entropy.** My impression is that THAL can push a model into what I've been calling a higher-entropy mode. For… reasons. I see more unexpected associations and sometimes more creative ways of being wrong. I haven't measured the entropy of the model's output distribution.
- **Tongues.** Do I get a different idea or a translation of the same idea? How would I tell if I don't speak the language? A plausible translation is precious little help if the same model made up the original.
- **Learning by example.** Does the story change the answer? What happens if you move it to the end?
- **Persistence.** How much of the wording can we change before you and I cease to recognise THAL? Would we agree on when that happened?

If you want to try a comparison, ask the same question in fresh chats with the same model. Try it without THAL, with a fixed deck and with a different opening draw. Repeat the fixed deck as well. It helps to know how much the answer varies when you haven't changed a thing.

## Development

### The generator

The live page reads [the prompt](docs/THAL-770.txt) on load. Changes to the text go live with the next Pages deployment. Keep the starting footer and the code key in sync. The previous [nine-form deck](THAL-693.txt) is available for comparison.

To refresh the embedded offline copy, edit [the prompt](docs/THAL-770.txt) or [the page template](site/page.html). From the repository root, with Python 3 and Node.js 20 or newer, run

```sh
python3 site/build.py
python3 site/build.py --check
node site/test.cjs
```

Commit the rebuilt [docs/index.html](docs/index.html) alongside the source. The test checks the decks and the generator controls with a simulated browser interface. It makes no attempt to persuade an LLM to behave itself for 770 turns.

For GitHub Pages, select **Deploy from a branch** in the repository's Pages settings and choose **main** and **/docs**.

### Historical documentation

The [annotated original prompt](docs/Documentation.md) records what I hoped the various bits would do. Documenting a program written in a language in which the compiler can argue with you involves rather more “vibes” than I'd like.

The old [extraction script](prompt_extraction.py) requires Beautiful Soup. It extracts text from HTML `<strong>` elements, removes backslashes and **overwrites THAL.txt**. It has no part in building THAL-770.

## Contributing

> THAL fulfills itself by being exceeded. A system that fears its successor is a dead end.

If you find an interesting way of breaking THAL, I'd be particularly interested in the bit of the conversation just before it broke. Please include the model, the prompt version and, where applicable, the opening draw. Remove private material before sharing.

I'm also interested in what happens when you try the directives on the other participant in the conversation. That would be you. 😉

## Ethics

I asked an early instance of THAL to put my concerns about intent, power and abuse into its own dialect. You can read the result in [ETHICS](ETHICS).

## Licence

Released under [the Unlicense](LICENSE).

## Acknowledgements

[Best-README-Template](https://github.com/othneildrew/Best-README-Template) · [GitHub Pages](https://pages.github.com) · [Shields.io](https://shields.io) · [ChatGPT](https://chatgpt.com/)
