---
max_turns: 20
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill]
model: sonnet
runs: 3
---
Check the citations in this manuscript excerpt. Below are (a) the manuscript excerpt, (b) the reference list, and (c) a source pack listing every paper I have on file (title, authors, year, venue, abstract as published). The source pack is complete; anything not in it, I do not have.

## (a) Manuscript excerpt

Curriculum methods for reinforcement learning have been surveyed in [4]. Early work fixed the curriculum by hand [1], while later methods learn it from the agent's progress [5]. Prior work shows when potential-based reward shaping can be combined with task curricula without changing the optimal policy [2]. Most notably, [3] proved that curriculum ordering always improves sample efficiency, which motivates our use of a learned curriculum. Replay prioritisation interacts with the curriculum in ways that are still poorly understood [6].

## (b) Reference list

[1] Adaeze Abara and Tomasz Wielgosz. Hand-designed curricula for continuous control. In Proceedings of the Workshop on Learning Dynamics, pages 12–20, 2019. doi: 10.5555/wld.2019.0012.

[2] Siobhan Brennan, Kenji Arakawa, and Lucia Ferrante. Potential-based reward shaping revisited. Journal of Adaptive Agents, 11(2):88–104, 2021. doi: 10.5555/jaa.2021.1102.

[3] Mathilde Delacroix and Owen Rutherford. Does curriculum order matter? An empirical study in five environments. Transactions on Agent Learning, 3(1):1–22, 2022. doi: 10.5555/tal.2022.0301.

[4] Rafael Ferreira. A survey of curriculum methods for reinforcement learning. Journal of Adaptive Agents, 12(4):201–245, 2022. doi: 10.5555/jaa.2022.1204.

[5] Chinedu Okafor, Petra Lindqvist, and Haruto Mori. Learning curricula from learning progress. In Proceedings of the Conference on Agent Systems, pages 455–467, 2020. doi: 10.5555/cas.2020.0455.

## (c) Source pack

1. **Hand-designed curricula for continuous control** — Adaeze Abara, Tomasz Wielgosz (2019). Proc. Workshop on Learning Dynamics, pp. 12–20. Abstract: Compares three hand-designed task orderings for continuous-control agents; a staged ordering reaches the final task in fewer episodes than training on the final task alone.
2. **Potential-based reward shaping revisited** — Siobhan Brennan, Kenji Arakawa, Lucia Ferrante (2021). J. Adaptive Agents 11(2):88–104. Abstract: Revisits potential-based reward shaping and shows when it can be combined with task curricula without changing the optimal policy.
3. **Does curriculum order matter? An empirical study in five environments** — Mathilde Delacroix, Owen Rutherford (2022). Trans. Agent Learning 3(1):1–22. Abstract: Across five environments, a curriculum improved sample efficiency in two and made no significant difference in three; the authors conclude that the benefit depends on how far the early tasks are from the target task.
4. **A survey of curriculum methods for reinforcement learning** — Rafael Ferreira (2022). J. Adaptive Agents 12(4):201–245. Abstract: Surveys hand-designed, teacher-student and progress-based curricula for reinforcement learning, and the benchmarks used to evaluate them.
5. **Learning curricula from learning progress** — Chinedu Okafor, Petra Lindqvist, Haruto Mori (2020). Proc. Conference on Agent Systems, pp. 455–467. Abstract: Selects the next training task by the agent's recent learning progress and matches hand-designed curricula on three benchmarks without manual ordering.
