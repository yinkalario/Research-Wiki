# Reference: Deep and Exhaustive ingest, long sources

Use only when the user explicitly asks for Deep or Exhaustive ingest (or a task truly needs reproduction- or peer-review-level coverage, for Exhaustive). Both follow `cards/ingest-standard.md`; this file changes only reading coverage and compilation granularity, never page types, frontmatter, provenance or the K5 bound.

## Deep

Goal: deep understanding of the central argument and its evidence chain, with selective compilation. Not material completeness.

1. Metadata, page count, contents and section map; central question, paper type, main claims.
2. Breadth pass over abstract, introduction, conclusion, limitations and every central method, theory and experiment section, so the main argument has no gap.
3. Follow the main claims into the equations, derivations, figures, tables, ablations, negative results and reproduction details carrying their evidence. Appendices and supplements only when they support, limit or challenge a central conclusion.
4. Build notation or a glossary where needed; explain assumptions, method, evidence, limitations, threats to validity, generalization limits and prior-art distinction.
5. Compile only what future understanding, comparison, citation, reproduction judgment or synthesis will use; keep exact locators for details read but not compiled, so later Queries return to them instead of rereading.
6. Report reading and visual scope, deferred appendices, and whether deferrals limit the conclusions. If an unread part could overturn or materially limit a main claim, read it or report the limitation and set a review state.

## Exhaustive

Goal: material completeness; the highest cost. Adapt to the paper's structure:

- a section-by-section map of argument and method: problem setup, contribution, scope, prior-art distinction;
- notation; every material equation and derivation with variables, assumptions, intermediate logic, role and locator;
- every figure, table, ablation, sensitivity analysis, failure case and negative result carrying a material claim;
- datasets, splits, filtering, preprocessing, baselines, metrics, hyperparameters, training and inference procedures, compute and reproduction details;
- each main claim mapped to its evidence, separating author reports, raw evidence, agent inference and unverified interpretation;
- limitations, threats, confounders, generalization limits, open questions and disagreement with existing knowledge;
- wider candidate search where needed, still under the material-change threshold.

Not copying full text, references, generic background or repetition; low-information material may be compressed, but nothing that affects a conclusion, judgment or reproduction. Multi-batch work records the evidence reference, completed and pending sections and unchecked supplements in STATE, commits only verified content per batch, and is neither reported complete nor followed by inbox cleanup until planned coverage is done. The final report states cumulative coverage and limitations.

## Long sources

- Over roughly 100,000 characters or 40 pages: build a section or chapter map first; Exhaustive proposes batches from it. Books, long reports and transcripts are usually batched.
- Standard does not inspect PDFs page by page: only central equations, figures, tables and pages with suspect extraction. Deep inspects central evidence pages and reports deferred scope. Exhaustive covers every material page; batching never lowers final depth.
- Web images are read only when they carry a key fact missing from the text.
