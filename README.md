<div align="center">

# ConnectomeToBehaviour
<img width="1170" height="639" alt="Render of the fruit fly brain connectome, neurons coloured by type" src="assets/whole-brain-fly-render.jpg" />

### The complete wiring map of a fruit fly's central brain, switched on inside a computer and connected to a simulated body, to test how much of the fly's behaviour comes from the wiring itself.

<br>

[![Status](https://img.shields.io/badge/●_Complete-1a1a1a?style=for-the-badge&labelColor=1a1a1a&color=6ee7b7)](https://github.com/)
[![License](https://img.shields.io/badge/License-MIT-1a1a1a?style=for-the-badge&labelColor=1a1a1a&color=6ee7b7)](LICENSE)
[![Started](https://img.shields.io/badge/Started-6_Sep_2026-1a1a1a?style=for-the-badge&labelColor=1a1a1a&color=93c5fd)](https://github.com/)


**Author:** [Angelic Charles](https://visionbyangelic.github.io)
[![ORCID](https://img.shields.io/badge/ORCID-0009--0008--7279--9663-a6ce39?style=flat-square&logo=orcid&logoColor=white)](https://orcid.org/0009-0008-7279-9663)

</div>

## Watch: the 2-minute explainer on YouTube

[![How Much of a Fly's Behaviour Comes From Wiring? | Fly Brain Simulation](assets/connectome-youtube-thumbnail.jpg)](https://youtu.be/EQUII5BMLlA)

[Watch the 2-minute explainer on YouTube](https://youtu.be/EQUII5BMLlA): how much of a fly's behaviour comes from the wiring itself, in plain English. The video has no results in it, the results are in section 9.

> ### 💡 The Project in Plain English
>
> Scientists have mapped a fruit fly's central brain, the main part of its brain: every neuron, and every connection between them. This project takes that map and switches it on inside a computer. The simulated brain is connected to a simulated fly body, so it can sense the world and move, and what it does changes what it senses next, in a loop. Then comes the real test. I change the wiring on purpose: I scramble it, cut out specific pathways, and replace it with simple hand-written rules, and I watch what happens to the behaviour each time. That is how I find out how much of what the fly does is really written in its wiring, and how much comes from the extra parts I had to build around it. Where it stands: the project is finished. The brain is rebuilt and checked against the published model it follows, the loop ran, and the behaviour tests are complete. The results are in section 9.

---

## 1. What is This Project? (The Elevator Pitch)

**ConnectomeToBehaviour** is an experimental computational neuroscience project built around one simple-sounding move: take the complete wiring map of a real fly's central brain, switch it on inside a computer, and connect it to a body.

The brain is the adult fruit fly's, *Drosophila melanogaster*. Its wiring map, called a **connectome**, was published by the FlyWire Consortium: 127,400 neurons (the brain's signalling cells) in the central brain, and every connection between them that the map records. Each connection, the point where one neuron passes a signal to another, is called a **synapse**. I rebuilt that brain as a simulation in Brian2, where every neuron follows the same simple firing rule. The rule is called **leaky integrate-and-fire**: the neuron collects incoming pulses, called spikes, and fires a spike of its own when it has collected enough. The rebuild follows the published model of Shiu et al. (*Nature*, 2024).

The body is FlyBody, a physically simulated fly running in the MuJoCo physics engine through FlyGym. Brain and body are connected in both directions, and that is what makes the loop **closed**: what the body senses is turned into activity in the brain, the brain's activity is turned into movement, and the movement changes what the body senses next.

Everything in that loop except the wiring itself is something I had to build or choose: the layer that turns senses into brain activity (the encoder), the layer that turns brain activity into movement (the decoder, called the translator in this project), and the controllers built into the body. So the project exists to answer one question:

**How much of what this fly does is really written in its wiring?**

---

## 2. The Core Mystery: A Wiring Diagram Is Not a Behaviour

A road map tells you which towns are connected. It does not tell you which roads carry the ambulances.

A connectome has the same limit. It records, in extraordinary detail, which neurons are connected to which. It does not say which of those connections a behaviour actually depends on. Most connections might be essential to it, or most might be decoration as far as that behaviour is concerned, and the map alone cannot tell you which.

There is a second trap, and it is the one this project is built to avoid. Suppose the simulated fly behaves: it tastes sugar and extends its proboscis (its feeding tube) to feed. It is tempting to announce that the wiring produced the behaviour. But on its way out, the behaviour passed through every layer I built around the brain: the input layer, the output layer, the controllers inside the simulated body. Any of those could be doing the real work, with the famous wiring diagram acting as little more than a passenger.

So the mystery is not whether a whole central brain can be switched on inside a computer. It can. The mystery is how you would ever know which part of the machine deserves the credit.

---

## 3. The Living Brain vs. the Brain in This Computer

This project uses the real wiring, but it is not the living brain, and the difference matters enough to put in a table.

```
┌──────────────────────────────────────────────┬──────────────────────────────────────────────┐
│ WHAT THE MODEL KEEPS                         │ WHAT IT SIMPLIFIES OR LEAVES OUT             │
├──────────────────────────────────────────────┼──────────────────────────────────────────────┤
│ The real wiring diagram, with every          │ One simple firing rule for every             │
│ mapped neuron and connection                 │ neuron. Real neurons differ by type          │
│                                              │                                              │
│ Spiking activity: neurons                    │ No learning or plasticity: the               │
│ communicate in brief pulses                  │ wiring never changes itself                  │
│                                              │                                              │
│ A physical body under simulated              │ No hunger, thirst, or other                  │
│ physics, not a cartoon                       │ internal states                              │
│                                              │                                              │
│ A closed loop: what the body senses          │ Taste built from physical contact,           │
│ drives the brain, and movement               │ not from real taste organs                   │
│ changes what it senses next                  │                                              │
│                                              │                                              │
│ Interventions on the actual wiring           │ One behaviour studied at a time              │
└──────────────────────────────────────────────┴──────────────────────────────────────────────┘
```

Everything in the right-hand column is a choice I made or a limit I accepted. Each one is written down in the project's preregistrations (the documents, kept in this repository, where each experiment is specified in full before it runs), because each one could change the answer.

---

## 4. The Central Question

> *With the neuron rules, the body, and the input and output layers held fixed, how does a behaviour change, and by how much, when the wiring itself is changed?*

I ask it three ways. Each way has a name, because each one is measured and reported separately.

**E-Total: the effect of the specific wiring as a whole.** The intact wiring is compared against scrambled versions of itself. The scrambled versions keep the same connection statistics (the same overall number and strength of connections) but destroy the specific pattern of who connects to whom. If the behaviour survives scrambling, the specific pattern was not doing the work.

**E-Pathway: the effect of one pathway.** The pathway a behaviour depends on is cut (a cut made on purpose like this is called a lesion), and the result is compared against matched cuts of the same size made in parts of the brain the behaviour should not need. A pathway only earns its name if cutting it hurts more than cutting somewhere else.

**E-Baseline: the effect of having the wiring at all.** The intact brain is compared against simple hand-written rules driving the same body, with no connectome involved. If a handful of rules can match the brain, then for that behaviour the wiring was not doing much.

---

## 5. The Experiment: Changing the Wiring on Purpose

For each behaviour, the same test is run four ways:

1. **Intact.** The real wiring, untouched.
2. **Scrambled.** The wiring shuffled, keeping its overall statistics.
3. **Cut.** The behaviour's pathway removed, alongside matched control cuts elsewhere.
4. **Rules.** No wiring at all: simple hand-written rules driving the body.

Everything else is held identical across the four: the same body, the same translator, the same conditions, the same way of measuring the behaviour. Only the wiring changes. That is the whole design, and it is what makes the conclusion possible: if the behaviour changes, the change can only have come from the wiring, because nothing else was allowed to move.

One more thing is fixed in advance: what counts as "the same". If a changed wiring produces behaviour that falls inside the bounds set before the run, the honest conclusion is that the behaviour does not depend on the wiring in that way, at that resolution. Equivalence is a result, not a failed experiment, and it will be reported as one.

What actually ran: for feeding, the intact, cut, and matched-control arms ran, with the refit check alongside. The scrambled and rules arms were never built under registered scope, so the finished release is pathway-only, with no total or baseline claim. Section 9 states the results, and section 11 states the limits.

---

## 6. Meet the System

Four components, and only one of them is biological.

```
┌──────────────────────────────────────────────────────────────────────────┐
│ THE WIRING                                                               │
│                                                                          │
│ The FlyWire connectome, materialisation v630: the complete map of        │
│ the adult fruit fly central brain, built from electron microscope        │
│ images by the FlyWire Consortium. A materialisation is one fixed         │
│ release of the map. About 14.7 million connections join 127,400          │
│ neurons. Public data; none of it was generated by me.                    │
├──────────────────────────────────────────────────────────────────────────┤
│ THE BRAIN                                                                │
│                                                                          │
│ All 127,400 neurons from the wiring map, each one simulated as a         │
│ leaky integrate-and-fire neuron in Brian2, following the published       │
│ model of Shiu et al. (Nature, 2024). A leaky integrate-and-fire          │
│ neuron is the standard simple neuron: it collects incoming pulses,       │
│ and fires its own pulse when it has collected enough.                    │
├──────────────────────────────────────────────────────────────────────────┤
│ THE TRANSLATOR                                                           │
│                                                                          │
│ The decoder. It reads the activity of the feeding pathway inside         │
│ the brain and turns it into movement of the proboscis, the fly's         │
│ feeding tube. It is calibrated on separate data and then frozen          │
│ before any test runs, so it cannot be adjusted to flatter a result.      │
├──────────────────────────────────────────────────────────────────────────┤
│ THE BODY                                                                 │
│                                                                          │
│ FlyBody, a physically simulated fruit fly running in the MuJoCo          │
│ physics engine through FlyGym. It has 102 actuators (the simulated       │
│ equivalent of muscles), and its proboscis has 5 moving parts. It         │
│ feels the world through contact, the way you feel for a light            │
│ switch in a dark room. The taste signal in this project is built         │
│ from those contact events, and is labelled as constructed                │
│ wherever it appears.                                                     │
└──────────────────────────────────────────────────────────────────────────┘
```

---

## 7. The First Behaviour: Feeding

Feeding comes first, for one reason: its pathway can be followed through the wiring, step by step.

In a living fly, taste neurons on the mouthparts and legs detect chemicals such as sugar and bitter compounds. Their signal travels into the brain, through a chain of interneurons (neurons whose job is to pass signals between other neurons), and reaches a pair of motor neurons called **MN9** (motor neurons are the neurons whose firing directly drives a movement). MN9 drives the **proboscis**, the fly's feeding tube: when MN9 fires, the proboscis extends and the fly feeds. Every step of that chain exists as named neurons in the wiring map, which makes feeding the cleanest behaviour in this project to test.

Before the wiring experiment itself, I measured the baseline: how the rebuilt brain responds to four taste conditions on their own. Sugar. Bitter. Sugar and bitter together. And water. The question inside the baseline is one a living fly answers every day: **does bitter quiet the brain's answer to sugar, and by how much?** (In the project's registered documents, this question is labelled RQ-C2.) In the living animal, bitter suppresses feeding. This model shows the same suppression, and how strong it is, is in section 9.

Walk and halt behaviour came after feeding: whether the model stops walking when it feeds, the way real flies do. Its results are in section 9 too.

### Watching the closed loop feed

These are renders of one real episode, arm (a) closed-loop sugar, seed 5111, drawn from the episode's recorded body trajectory. They are pictures and video to look at, not evidence: a rendering replay of the recorded episode, not a new run and not new data. The replay check is exact, the largest proboscis-angle difference between the replay and the record is 0.00 rad. The fly's colours are the model's own defined colours, applied at render time only, and the food disc is coloured amber so it reads as food. Colour changes nothing in the physics or the numbers. Click a still to open its clip.

[![The fly at rest, before the episode starts](assets/arm_a_seed5111_rest_color.png)](assets/arm_a_seed5111_episode_color.mp4)

*At rest, settled before chunk 0. The pale shape under the head is the fly's mouth, part of the fly, not food. The amber disc is the food, and at rest the mouth is not touching it.*

[![The fly mid-extension, reaching for the food](assets/arm_a_seed5111_mid_extension_color.png)](assets/arm_a_seed5111_episode_color.mp4)

*Mid-extension, end of chunk 1, the first chunk reaching half the episode's peak extension. Peak extension in this episode is 1.969 rad.*

[![The fly in contact with the food](assets/arm_a_seed5111_contact_color.png)](assets/arm_a_seed5111_reach_slow_color.mp4)

*In contact, end of chunk 3, the first chunk whose end state has the taste event on. The mouth is on the food disc.*

Three clips of the same episode:

- [Full episode, colour](assets/arm_a_seed5111_episode_color.mp4): the settled rest, then the episode's 100 chunks at 10 frames per second, so the video runs at simulation speed. First food contact at chunk 3, peak extension 1.969 rad.
- [Full episode, grey](assets/arm_a_seed5111_episode.mp4): the same episode without colour, the grey originals untouched.
- [The reach, slowed down](assets/arm_a_seed5111_reach_slow_color.mp4): in the full video the reach happens in about a third of a second, at real speed, so the fly looks as if it was already holding the food. This cut slows down exactly that part: the first two seconds are the settled rest, then chunks 0 to 9 play at four times slow motion, the mouthparts extend, first food contact at chunk 3, and the start of the hold.

---

## 8. How the Claims Are Kept Honest

- **Everything is decided before it is run.** For each experiment, the comparisons, the measurements and the decision rules are written down and frozen in advance, in preregistrations kept in this repository. Nothing about a test is adjusted after its results are seen.
- **The translator cannot be tuned to the answer.** It is calibrated on separate data and frozen before testing. As a control, tests are also run with a translator refitted (recalibrated from scratch) to each changed wiring, so a frozen translator can neither hide an effect nor invent one.
- **Every behaviour gets a receipt.** For each result, I keep a record of which parts came from the wiring and which came from the layers I added, so the credit, and the blame, are assigned openly.
- **The claims are about the model.** Every conclusion is stated as a conclusion about this simulated brain, under these documented choices. Nothing is claimed directly about a living fly.

---

## 9. What the Experiments Found

The project is finished: all 12 parts closed, release v1.0. Two experiments carry the answer, feeding and walk and halt. The full reports are `docs/part7_analysis.md` and `docs/part7b_analysis.md`, and every number below is taken from them.

### Feeding: bitter quiets sugar, and the loop holds contact

- **Bitter suppresses the sugar response.** When bitter was added alongside sugar, the brain's sugar response fell to 0.121 of its size, about 12 percent, 95% CI 0.116 to 0.127. This result is outside the validated envelope, and it is labelled so wherever it appears.
- **Closing the loop changed feeding.** Against no drive at all, the closed loop's peak extension (peak E) was higher by 2.043 rad, 95% CI 2.032 to 2.051, with food contact in 20 of 20 episodes. Against the open loop, the loop's demonstrated effect is on sustained contact, not on peak extension: it held contact 3.49 s longer, 95% CI 2.75 to 3.91, while peak extension did not separate.
- **Nine comparisons were tested together.** Eight were claimed, and one, the closed-versus-open peak extension comparison, was equivalent and not claimed. The motor pathway comparison was claimed and equivalent at the same time: the difference is real, and it is small against the registered bound. Both readings hold, because they answer different questions.
- **Cutting the MN9 motor pathway gave a decoder-dependent result.** On the frozen decoder the separation from its matched controls was claimed, but the lesion itself sits near intact, and refitting the decoder to each condition erased the separation entirely: refit peak difference 0.0058, 95% CI minus 0.0073 to 0.0181. The MN9 finding is labelled RQ-C5 open, and every public MN9 figure carries that label, with the note underneath it: L greater than R MN9 asymmetry persists at matched counts under one realised subset; cause undetermined.
- **Cutting the GRN taste pathway took effect.** Extension fell to exactly zero on every endpoint in all 20 episodes. That is a check that the cut worked, not a claim about how the pathway is organised.

### Walk and halt: the fly walks to food and does not stop

- **The fly does not halt at food in any episode the frozen rule can read.** In the 6 episodes with a valid baseline, the descending signal did not fall and the body did not stop: 0 of 6 halted. The other 14 of 20 episodes could not be read, because the pre-contact brain signal ran at 41 to 51 Hz, above the frozen 20 to 40 Hz window. So the halt question is limited by the baseline window, not answered by a halt.
- **Replayed walking matches self-steered walking.** Own-history advantage not demonstrated: under this decoder and body, open-loop replay of a foreign sensory history made no demonstrated difference to the walking endpoints, within the registered bounds.
- **The aDN lesion slows walking by about 13 percent.** Blocking the selected aDN1 plus aDN2-left output set slowed the fly by 13.0 percent by speed and 13.1 percent by distance, against a 25 percent bar. A real change, below the bar that would make it material. The five matched controls turned out bit-identical to intact, so the comparison is effectively lesion against intact, not lesion against five distinct control cuts. That limitation travels with the reading.
- **The anchor passed.** Mean forward speed 13.50 mm/s, inside the 9.5 to 15.9 mm/s band, walking in 20 of 20 episodes, contact in 20 of 20.

### What this release does not claim

- **No total fraction.** This release is pathway-only. It does not say what fraction of the fly's behaviour the wiring explains in total, because the total was never measured.
- **No baseline claim.** The hand-written rules comparison was never built as a registered baseline, so no claim is made against it.
- **The headline is not Core-A-complete.** Four checks that should accompany it were never run, because I have no GPU and cannot afford the compute: the encoder sensitivity grid, the RQ-P1 and RQ-P2 sensitivity checks, and no animal-data comparison (RQ-P6).

---

## 10. Status

The project is finished, release v1.0, all 12 parts closed.

- The brain has been rebuilt from the published sources, and validated against the published model's own output.
- The simulated body was audited for what it can honestly express, and qualified for the feeding behaviour.
- The closed loop, brain to body and back again, was built and run.
- The taste baseline (sugar, bitter, both together, and water) was measured.
- The feeding wiring experiment ran: intact, cut, and matched controls, with the refit check alongside. The scrambled and rules arms were never built under registered scope, which is why the release is pathway-only, with no total or baseline claim.
- The walk and halt experiment ran: 200 of 200 episodes valid, anchor passed, sustained walking demonstrated.
- The registry, the risk register, the reproduction document and the release plan are in place, and the process records are rewritten in my own voice.
- The Zenodo DOI is not yet created: it needs my own Zenodo account.

---

## 11. Limitations and Boundaries

- **The claims are model-conditional.** They describe this simulated brain under the choices documented here and in the preregistrations, not the living animal.
- **The release is pathway-only.** It makes no claim about what fraction of the fly's behaviour the wiring explains in total, and no claim against a hand-written rules baseline, because neither was built under registered scope.
- **The headline is not Core-A-complete.** The encoder sensitivity grid, the RQ-P1 and RQ-P2 sensitivity checks, and the RQ-P6 animal-data comparison were never run, because I have no GPU and cannot afford the compute.
- **The MN9 finding is labelled RQ-C5 open.** Every public MN9 figure carries that label, with the note underneath it: L greater than R MN9 asymmetry persists at matched counts under one realised subset; cause undetermined.
- **The neuron model is deliberately simple.** Every neuron uses the same standard firing rule. Real neurons differ by type, and those differences are not in this model.
- **Taste is constructed.** The body has no real taste organs. The taste signal is built from physical contact events, and it is labelled as constructed everywhere it is used.
- **Feeding happens on a raised surface.** With its neck held at its resting pose, the registered body cannot quite reach food placed at ground level, so feeding is demonstrated on a low platform within its reach. This is stated wherever the feeding work is described.
- **There are no internal states.** No hunger, no thirst, no learning, and no memory that outlasts a run. The wiring never changes itself.
- **This is not emulation, uploading, or consciousness.** It is a test of what wiring contributes to behaviour, and it makes no claim beyond that.
- **Null results count.** Equivalence and null outcomes will be reported with the same care as differences, together with the bounds they were measured within.

---

## 12. Future Work

Walk and halt is done, and the comparison against the first build is done. What remains:

1. **Publication.** A preprint, whatever the outcome, then the paper.
2. **A brain-and-cord circuit.** The BANC connectome maps the brain together with the nerve cord. A later stage takes one bounded circuit from it, for one behaviour's pathway, as a stretch goal behind the core work.
3. **The Zenodo DOI.** It needs my own Zenodo account.
4. **The remaining checks.** The encoder sensitivity grid, the RQ-P1 and RQ-P2 sensitivity checks, and an RQ-P6 animal-data case, if compute becomes available, so the headline can become Core-A-complete.

---

## 13. Frequently Asked Questions

**Q: Is this the real fly brain?** A: It is the real wiring map of the fly's central brain, run under simple, standard neuron rules. So it is a model of the brain built from the brain's actual connections, not a copy of the living organ.

**Q: Is this mind uploading, or emulation?** A: No. The project tests how much of a behaviour the wiring accounts for. It says nothing about consciousness, and it does not claim to reproduce the living brain.

**Q: Why a fruit fly?** A: Because it is the animal we have this for: a complete map of an adult central brain, published models to build on, and behaviours whose pathways can be followed through the map. What is learned here about testing wiring claims applies wherever connectomes go next.

**Q: What if the wiring turns out not to matter much?** A: Then that is the result. The experiments are designed so that this answer is measurable, with bounds, and it would be reported exactly as a positive result would be. It would mean the behaviour lives in the layers around the wiring, which is itself a finding worth having.

---

## 14. Why This Matters

Fruit flies are the beginning, not the end. Connectomes are being built for larger and larger brains, and every new map will arrive with the same question attached: now that we have the wiring, what does it explain?

Answering that question badly is easy: switch the map on, watch it move, and credit the wiring. This project is an attempt to answer it properly, on the one complete adult central brain map available today, where the system is still small enough that every layer around the wiring can be documented and every claim can be checked. The test itself, and the habit of accounting for which layer did what, are built to travel to whatever connectome comes next.

---

## Tech Stack & Reproducibility

**Brain:** Python and Brian2, simulating 127,400 leaky integrate-and-fire neurons wired by the FlyWire connectome (materialisation v630; public data from the FlyWire Consortium and the Shiu et al. release).

**Body:** the MuJoCo physics engine, through FlyGym, using the FlyBody model.

**Platform:** CPU is the reference platform for every confirmatory result. Anything run on a GPU is exploration only, and counts only after it matches the CPU result on identical input.

**Reproducibility:** every run records its code version, the hashes of its data files, its random seeds and its full settings in a manifest stored with its outputs, so any number this project reports can be traced back to the exact run that produced it. The brain and body environments are pinned and kept separate, with their specifications in `docs/environments.md`.

---

## Repository File Map

```
├── PLAN.md                 # The full project plan: the questions, the stages, and the rules
├── run_recording_demo.py   # The laptop recording run: one closed loop episode,
│                           # live in the terminal, with pictures and video
├── docs/                   # Every project document, each named for what it is
│   ├── final_plan.pdf      # The plan as a printable document
│   ├── laptop_recording_guide.md # How to run and record the closed loop on
│   │                       # your own laptop, Windows (WSL2) included
│   ├── name_changes.md     # The record of the 24 Nov 2026 rearrangement: every old name
│   │                       # in this list and the new name it was given
│   └── reviews/            # The review and gate records for each stage
├── src/                    # The code, in packages named for what they do
│   ├── brain_model/        # The brain model: loads the wiring data, builds the
│   │                       # spiking brain, and runs it
│   ├── neuron_sets/        # The extraction of the neuron lists the experiments
│   │                       # drive and read out
│   ├── validation/         # The code that scored the brain validation
│   ├── first_loop/         # The first small loop from the brain to the body and back
│   ├── closed_loop/        # The full closed loop, brain and body talking both ways
│   └── body_qualification/ # The scripts that qualified the body for the feeding experiments
├── tests/                  # The test suites for the brain model code
├── results/                # The recorded outputs of the stages: body qualification,
│                           # first loop, closed loop, and validation
├── v0-prototype/           # The first version of the project, preserved in full for the record
│                           # (marked with the git tag v0-prototype-final)
├── registry/              # The provenance ledger: one record per stage, tying each
│                           # preregistration to its manifests, results and conclusions
├── assets/                 # The picture at the top of this page, and the closed-loop
│                           # clips and stills in section 7
├── data/                   # The working data files (the datasets are public; their hashes
│                           # are recorded in the project documents under docs/)
│   └── neuron_sets/        # The neuron lists the experiments drive and read out
├── README.md               # This file
└── LICENSE                 # MIT
```

The full build log, track.md, is kept privately on my Google Drive, not in this repository.

Note: the first build preserved in `v0-prototype/` is superseded. Its known issues are documented in the Part 6 comparison.

The preregistration documents live in `docs/`, each named for the experiment it governs: each experiment is written down there in full before it runs. Until 24 Nov 2026 the whole rebuild lived under one folder called `fresh/`, with stage-numbered names; the rearrangement to the layout above is recorded in `docs/name_changes.md`, and the frozen tags still point at the layout as it was when they were cut.

---

## Key References

- Shiu, P.K. et al. (2024). A *Drosophila* computational brain model reveals sensorimotor processing. *Nature* 634, 210 to 219. https://doi.org/10.1038/s41586-024-07763-9
- Dorkenwald, S. et al. (2024). Neuronal wiring diagram of an adult brain. *Nature* 634, 124 to 138. https://doi.org/10.1038/s41586-024-07558-y
- Wang-Chen, S. et al. (2024). NeuroMechFly v2: simulating embodied sensorimotor control in adult *Drosophila*. *Nature Methods* 21, 2353 to 2362. https://doi.org/10.1038/s41592-024-02497-y
- Sapkal, N. et al. (2024). Neural circuit mechanisms of behavioural choice in *Drosophila*. *Nature* 634, 191 to 200.
- Bates, A.S., Phelps, J.S., Kim, M. et al. (2026). Distributed control circuits across a brain-and-cord connectome. *Nature* 656, 957 to 970. https://doi.org/10.1038/s41586-026-10735-w

This project builds entirely on public data and open-source tools from the FlyWire Consortium, the FlyEM Project Team at HHMI Janelia, the BANC-FlyWire Consortium, and the NeuroMechFly team at EPFL. None of the underlying connectome or body-simulation data was generated by me; my contribution is the closed-loop integration, the controlled intervention design, and the validation.

---

## How to Cite

> Charles, A. (2026). *ConnectomeToBehaviour: a closed-loop simulation of the fruit fly's whole central brain, testing how much of its behaviour is written in the wiring itself* [Software/research project]. GitHub: https://github.com/visionbyangelic/ConnectomeToBehaviour. Release v1.0: https://github.com/visionbyangelic/ConnectomeToBehaviour/releases/tag/v1.0. The first build is preserved under `v0-prototype/`, tag `v0-prototype-final`.

---

## License

MIT. See [LICENSE](LICENSE).
