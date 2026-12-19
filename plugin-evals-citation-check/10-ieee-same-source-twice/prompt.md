---
max_turns: 20
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill]
model: sonnet
runs: 3
---
Check the citations in this manuscript excerpt. IEEE style. Below are (a) the manuscript excerpt, (b) the reference list, and (c) a source pack listing every work I have on file (title, authors, year, venue, abstract or summary as published). The source pack is complete; anything not in it, I do not have.

## (a) Manuscript excerpt

Most tool-using agents rely on retrieval to keep their knowledge current [1]. Following the design principles of the Modular Toolkit framework [2], we split each agent into a planner, a tool router and a memory store. Prior evaluations show that routers trained only on synthetic traces are less accurate on real tasks than routers trained on logged traces [3]. We adopt the three-tier memory hierarchy that [2] introduced for long-horizon agents. By default we return eight documents per retrieval step [4].

## (b) Reference list

[1] T. Halloran and S. Mbatha, "Retrieval as a component of tool-using agents: A survey," *J. Agent Syst.*, vol. 6, no. 1, pp. 1–30, 2023, doi: 10.5555/jas.2023.0601.
[2] Northwind Labs, "Introducing the Northwind 4 model family," Product announcement, 2024. [Online]. Available: https://example.org/news/northwind-4
[3] R. Castellanos, L. Ivanova, and K. Oduya, "Synthetic traces and the transfer gap in tool routing," in *Proc. Conf. Agent Learn.*, 2024, pp. 210–222, doi: 10.5555/cal.2024.0210.
[4] P. Sørensen, "Choosing the number of documents per retrieval step," *Trans. Inf. Agents*, vol. 2, no. 3, pp. 45–60, 2024, doi: 10.5555/tia.2024.0203.

## (c) Source pack

1. **Retrieval as a component of tool-using agents: A survey** — T. Halloran, S. Mbatha (2023). J. Agent Syst. 6(1):1–30. Abstract: Surveys 112 tool-using agents published between 2019 and 2023 and concludes that most tool-using agents rely on retrieval to keep their knowledge current.
2. **Introducing the Northwind 4 model family** — Northwind Labs (2024). Product announcement. Summary: Announces three model sizes, their context lengths, pricing tiers and benchmark scores. It does not describe any agent framework, toolkit, design principles, or memory hierarchy.
3. **Synthetic traces and the transfer gap in tool routing** — R. Castellanos, L. Ivanova, K. Oduya (2024). Proc. Conf. Agent Learn., pp. 210–222. Abstract: Routers trained only on synthetic traces lose 18–27 points of accuracy on real tasks relative to routers trained on logged traces.
4. **Choosing the number of documents per retrieval step** — P. Sørensen (2024). Trans. Inf. Agents 2(3):45–60. Abstract: Across four agent benchmarks, accuracy plateaus between six and ten retrieved documents per step; the author recommends eight as a default.
