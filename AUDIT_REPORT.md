# COPY BACK TO CHATGPT - SPEECH, INTELLIGENCE AND UX AUDIT

13 December 2026. The latest independent human mock scored **58/100**. The earlier **83.7/100** came from Codex reviewing typed questions. The 85/100 human target still requires a new independently graded mock.

1. **Root causes.** Typed input bypassed Whisper and live acceptance. A missed name could leave subsequent references unresolved. Retrieval could promote a project merely because its excerpt ranked first. Personal generation withheld every token until completion. Freeze held incoming questions, and browsing lacked an independent display position.
2. **Implementation.** The app records topic state when it accepts a question, separates browsing from inference, repairs ambiguous speech using local vocabulary and displays validated personal sentences during generation.
3. **Files.** Runtime changes span app.py, session_state.py, overlay_window.py, entity_resolution.py, transcriber.py, interview_intelligence.py, context_index.py, prompting.py and answer_engine.py. README.md documents the controls. New checks and model runs are in tests/test_refinement.py, tests/refinement_live_lab.py and tests/refinement_generalization_lab.py, alongside updates to test_intelligence.py and test_overlay.py. Historical changes and tests from the preceding pass appear below.
4. **Speech examples.** In explicit name slots, Full Tebra and Full Tivra resolved to Faultivra, Cordal AI and Cordalei to Caudal AI, My ABU to Mayabu, and A Thor AI to Ethara AI. Docket changed to docker alongside image and container. The courthouse docket stayed intact. These are transcript-level regression cases. Practice review retains the original transcript and corrected question.
5. **Paired Whisper trial.** Both CPU/int8 models received the same 15 synthesized clips, totaling 274 reference words. Base had 9 raw word errors and 2 after correction, recovered 4/5 names, recognized 17/17 technical terms, and took a median 0.720 s per clip. Small had 7 raw errors and 4 after correction, recovered 2/5 names, recognized 17/17 terms, and took 2.159 s. CPU time totaled 40.7 and 125.1 seconds respectively. Small recovered Mayabu from Mayabue. Base heard my review. No human speech samples were available.
6. **Conversation.** Accepted questions establish project and employer scope. Generated answers cannot select the next topic. Separate fields track the project, employer and prospective employer. Explicit comparisons can retrieve both companies. The typed run retained Mayabu for the PostgreSQL follow-up, moved to Faultivra on request, distinguished Caudal from Ethara, and treated micro1 as prospective.
7. **Actual generated excerpts.** An earlier run described ?SQLite for development reports.? After the prompt change, the live answer said ?I also handled Docker cleanup, WSL coordination, and crash recovery.? It then proposed SQLite persistence. That removed the false purpose but still spent time on an unrequested proposal. The revised isolation answer placed phantom reads under ?the same condition,? correcting the earlier different-query explanation.
8. **Naturalness and grounding.** First-person delivery improved in examples such as ?At Caudal AI, I evaluated AI systems by reviewing code repositories.? The guard drops unsupported denials and checks personal numbers and prospective employment claims. Some answers still extrapolate tool integrations, switch from past experience to advice, or omit the personal half of a question. A lexical check cannot verify all claims.
9. **Streaming.** Personal answers now deliver each completed and checked sentence through the existing model stream. The first introduction in the typed app run emitted a sentence at 17.26 s and completed at 27.20 s. Current can display the prefix while inference continues. Cancellation drops the pending sentence.
10. **Navigation.** Each of 13 pinned typed trials retained its displayed pair while the next answer generated. Current matched the latest text on all 15 trials. The spoken run also recorded zero unexpected changes to pinned pairs. Integration tests exercised multiple arrivals, an unfinished prefix, supersession, late tokens, Clear, scroll restoration and native Qt navigation. Freeze remains an explicit hold.
11. **Fixed 15 questions.** All 15 typed questions generated answers. Reviewer assessment: satisfactory Q1, Q2, Q5, Q9-Q14; partial Q3, Q4, Q6-Q8 and Q15. Q3 inferred tool integrations, Q4 substituted proposals for past steps, Q6 left the present database unclear, Q7 added a proposal, Q8 omitted useful professional detail, and Q15 skipped the experience question. Synthetic speech through the actual application workers completed 12/15. Q3, Q4 and Q6 failed to produce answers. Losing Mayabu affected more than one turn. Completion counts measure delivery only.
12. **Fresh profiles.** Two fresh profiles, eight real outputs. Five answered the central question, including the missing-timestamp follow-up, the two-employer comparison and prospective Northstar role. One answer skipped the Scala experience question, one lost a project reference, and one incorrectly described checksums and hashes as unique and implied a hash alone authenticates data. A targeted rerun after repairing the project reference correctly identified the desktop viewer and its lack of web-service deployment, though it broadened that to no online deployment. The eight original results retain their first-run assessment. All five empty-context technical questions Q10-Q14 generated substantive answers. The oracle answer correctly defined its reference role and then imprecisely said it sets the goal.
13. **Latency.** Typed medians were 0.60 ms for classification, 0.38 ms for retrieval, 1.77 ms for prompt construction including both, 6.57 s for model prompt processing and 18.18 s for complete generation. Across nine personal questions, model first token was 7.38 s, first validated sentence 12.00 s and review cost 1.61 ms. For the 12 completed spoken trials, median STT was 1.110 s, finalization wait 210 ms, question validation 0.51 ms, entity correction 1.08 ms and overlay update 0.17 ms. All 12 delivered a prefix before completion. A fresh device speech-end delay was unavailable in virtual replay. The last measured overlay delivery to paint dispatch was 22 ms. A test harness briefly counted old UI text as a new prefix on some typed turns. Those UI samples were excluded. The median wall-clock speed target remains unproven.
14. **Regression and integration.** 161 regression tests passed. Both application runs used real Tk, local model workers and synthetic evaluation input. The typed run finished with its Qt process alive and zero callback errors. The spoken trial used virtual capture segmentation. Device loopback evidence from the earlier pass appears below.
15. **Configuration.** Keep base.en CPU/int8, 500 ms capture buffer, 100 ms reads, RMS 0.012 and the existing discontinuity protection. The measured trial favors base overall. Selective retranscription needs more independent evidence before enabling an extra model. Startup remains `.\.venv\Scripts\python.exe app.py`.
16. **Remaining work.** Run a consented human mock with the same 15 questions and score it independently. For each missed name, compare raw Whisper output, corrected subject and accepted topic. Prioritize recovery after an unresolved project and grounded answers to mixed experience/advice questions. Repeat with unseen names and ordinary mistaken-word controls before adjusting correction thresholds. Human naturalness, accent robustness and an 85/100 score remain unverified.

# COPY BACK TO CHATGPT - CRITICAL INTELLIGENCE AND SPEECH RECOGNITION AUDIT

Completed 11 December 2026 (Asia/Calcutta). **Substantial changes are implemented, but the answer-quality acceptance targets are NOT met.** The final full typed sequence received **83.7/100 and 8/15 fully satisfactory answers in Codex's own review**, not independent human evaluation. This is not directly comparable to the user's independently reported 32/100. Passing software tests does not establish factual answer quality.

## 1. Confirmed causes and pipeline evidence

- The actual context directory is `C:\Users\anujk\Desktop\local_interview_assistant\context`. All eight intended files load: `profile.txt`, `resume.txt`, `projects.txt`, `internships.txt`, `skills.txt`, `company.txt`, `job_description.txt`, and `extra_notes.txt`. The final snapshot has 54 sections. Its content hash remains `db033ffd38e8dfc9211c8e79acc928a46028492f0d843b24c830fb1b43ecb7aa`. **No personal context file was edited.** README/AUDIT/source documentation is not indexed. The context's own interview-assistant project description is intentional candidate material.
- Typed Q3 was classified as system design before recognizing its personal project question. Retrieval supplied **zero project excerpts**, and real Ollama answered that it lacked information about Mayabu. The initial descriptive-title hypothesis was not confirmed for Mayabu: it was indexed; routing was the decisive failure.
- Employer matching required the full `Caudal AI / AirDawg Labs` name, missing the shorter spoken alias. `FREELANCE / CONTRACT:` did not establish a new entity boundary, so contract dates/work were attributed to the preceding employer and reported as conflicts.
- The personal selector admitted at most three fact IDs and rendered literal excerpts with ?My notes say.? Missing facets and unequal wording could override the entire response. Two compatible education descriptions replaced the introduction with a conflict warning.
- Byte-per-token budgeting unnecessarily discarded useful excerpts. Broad introduction snippets displaced employer-specific details; comparison budgeting could evict the active project. These were observed in the actual JSON sent to Ollama, not inferred from answer wording alone.
- Reference routing missed possessives/comparisons and sometimes treated an independent technical question as a follow-up. An unrecognized project in speech could instead retrieve professional work and contaminate subsequent questions.
- The actual audio acceptance gate could defer an uncertain transcript before name resolution ran. This now reaches the resolver before the final routing decision. Recognized background statements still remain subject to speech gating.
- Even with relevant excerpts, Qwen3 4B can infer unsupported implementation details or make technical mistakes. Routing repairs alone do not eliminate this model behavior.

## 2. Implemented changes

Personal responses now use **one grounded prose request**, with short candidate-perspective instructions, preserved source/entity labels, and no fact-selection inference call. General technical questions use model knowledge and relevant offline references without requiring candidate facts. Hypothetical advice remains distinguishable from completed work. Personal prose is buffered for cancellation and review before display; technical prose still streams.

A narrow deterministic denial guard qualifies unsupported categorical negatives while preserving supported content. Advisory review records suspicious claims and internal-source language. **Neither mechanism is a semantic fact verifier. Positive hallucinations remain possible.** The old excerpt renderer remains only for compatibility/testing, not normal response generation.

Retrieval now supports employer aliases, contract boundaries, Markdown headings/bullets, prose sections, and distinct same-stem TXT/Markdown files. Introductions prioritize identity plus actual professional sections. Comparisons offer the active project and each requested entity before extra detail. Whole sections are budgeted; the English token estimate is approximate, not an exact tokenizer guarantee. Source locations, omitted sections, conflicts, and timing details remain in Practice review.

Question-only conversation references replace generated-answer text in prompts. Accepted questions retain bounded topic state before answer success; unresolved explicit project changes clear the active entity instead of borrowing another topic. State remains capped at four RAM-only turns. Existing refresh invalidation, stale-request protection, cancellation, and queue bounds remain.

Context-derived spelling/consonant similarity repairs names only in explicit name slots, with a competing-candidate margin and an additional shared-suffix signal for some phonetic matches. Scores are heuristic similarities, not calibrated confidence probabilities. Raw transcripts remain in RAM in Practice review. No company/project name is hardcoded in runtime logic. Vocabulary extraction includes additional technical field labels, but blanket Whisper hints remain disabled.

Offline reference cards now distinguish image/container semantics, isolation phenomena versus serialization failures, benchmark oracle/verifier/reward roles, weak verifiers/reward hacking, and product identity versus similarity. Generic ?leakage? no longer retrieves machine-learning advice for spectral leakage. Sources reviewed include [Docker](https://docs.docker.com/learn/content/what-is-a-container/), [PostgreSQL isolation](https://www.postgresql.org/docs/current/transaction-iso.html), [Harbor tasks](https://docs.harborframework.com/tasks/overview), and [SciPy spectral analysis](https://docs.scipy.org/doc/scipy/tutorial/signal.html#spectral-analysis). Runtime remains offline.

## 3. Actual generated before/after examples

These are excerpts from real local Ollama responses, not expected-answer fixtures.

| Question | Before | After / remaining issue |
| --- | --- | --- |
| Mayabu purpose/design | ?I don't have information about Mayabu or any application related to it.? | ?I worked on Mayabu, a personal project started in January 2026, to help users compare products and pricing across retailers.? The same final answer also inferred collection via REST APIs: still unsupported. |
| Introduction | ?My notes give these descriptions of Education?? followed by two compatible variants | ?I'm currently working as an independent AI Benchmark & Evaluation Engineer, focusing on designing technical tasks and environments for coding agents.? Correct employer-specific context now reaches generation. |
| Employer comparison | ?The requested detail isn't established in my notes.? | ?At Caudal AI, I evaluated AI systems by reviewing code repositories, reproducing issues in Docker/Linux environments, and analyzing agent execution logs?? followed by a supported Ethara data/evaluation comparison. |
| Oracle/verifier/reward | Oracle ?provides perfect, ideal actions for any state? | Oracle is ?a known reference implementation that proves a task is solvable, not a perfect policy for all states.? |
| Unknown professional tooling | ?No, I haven't professionally used OpenFOAM or Gmsh.? despite absent confirmation | ?I'd need to confirm that detail. If tasked with a software engineering project involving one of these tools?? followed by a hypothetical approach. |

Remaining concrete errors include ?SQLite for development reports? in Q7, unsupported certainty about earlier PostgreSQL use in Q6, and an overstated simulation-versus-evaluation distinction in Q8. Q6 still uses ?not documented.? Q7 has a vague qualification introduced by the denial guard. Naturalness improved, but is not uniformly satisfactory.

## 4. Fixed 15-question benchmark: actual answer review

Run A used all 15 supplied questions sequentially, unchanged candidate files, real Ollama, and bounded history. Rubric: relevance, personal factual support, technical correctness, completeness, and naturalness, each 0?4. Scores below total **251/300 = 83.7/100**. ?Satisfactory? requires useful complete coverage without a material grounding/technical defect; it is not a keyword check.

Run B used all 15 questions with Windows synthetic speech, the actual capture segmenter at saved settings, Whisper, name resolution, routing, retrieval, and Ollama. Segments from each known reference clip were joined in the harness. This **does not prove automatic grouping of an unrestricted live multi-question conversation**, and is not real human speech validation.

| # | Topic | Typed /20 | Typed assessment | Spoken assessment |
| --- | --- | ---: | --- | --- |
| 1 | Introduction | 20 | Satisfactory; correct profile and professional roles | Satisfactory |
| 2 | micro1 alignment | 19 | Satisfactory; supported motivation and relevant work | Satisfactory despite ?Micro One? transcript |
| 3 | Mayabu design | 14 | Partial; relevant facts but inferred REST acquisition/integration | Clarification: ?my review? was not confidently resolved |
| 4 | Project challenge | 14 | Partial; challenge supported, approach hypothetical and technically overconfident | Clarification; unresolved project retained |
| 5 | Product matching improvement | 19 | Satisfactory; identity attributes, identifiers, hard negatives, abstention | Satisfactory general hypothetical explanation |
| 6 | PostgreSQL/current architecture | 12 | Partial; overstates earlier use; current architecture still unknown | Clarification; no unrelated project substituted |
| 7 | Faultivra | 13 | Partial; core work retrieved, unsupported SQLite purpose and vague qualification | Partial; correct project, same SQLite inference |
| 8 | Personal versus professional work | 15 | Partial; both contexts retrieved, distinction overstated | Partial; identities correct, distinction remains simplified |
| 9 | Caudal versus Ethara | 20 | Satisfactory; correct employer boundaries | Satisfactory after both names resolve |
| 10 | Passing tests, incorrect implementation | 19 | Satisfactory; spec/reference/verifier/held-out checks | Satisfactory |
| 11 | Oracle/verifier/reward | 19 | Satisfactory; core concepts distinguished | Satisfactory |
| 12 | Generators/yield/lists | 18 | Satisfactory; lazy production, suspension, memory use | Satisfactory; also mentions single-pass use |
| 13 | Docker/reproducibility | 19 | Satisfactory; immutable image, instance, pinned dependencies and inputs | Satisfactory |
| 14 | Isolation anomalies | 14 | Partial; says ?a different query? for phantoms instead of the same predicate | Satisfactory; correctly says ?same condition? |
| 15 | Unconfirmed specialized tools | 16 | Partial; safe qualification, useful but generic approach | Partial; no unsupported categorical denial |

Run A: **8 satisfactory, 7 partial, zero blanket refusals, zero project substitutions, at least four answers with unsupported/overstated personal claims (3, 6, 7, 8), one material technical-definition error (14).** There are zero explicit AI-self descriptions, but source-availability wording and a vague qualification remain. Zero blanket refusals must not be interpreted as perfectly calibrated uncertainty.

Run B: **9 satisfactory, 3 partial, 3 clarification-only responses**. One unresolved project name prevented Q3/Q4/Q6 from being answered. This is safer than the earlier run's incorrect substitution of professional benchmark work, but does not meet the practical hearing target. No user clarification was injected to make this fixed sequence pass.

## 5. Speech comparison and examples

Final paired comparison: the same 15 synthetic clips per model, 274 normalized reference words, CPU/int8, beam size 1, no vocabulary hints. Both models were already cached; no model download was needed. The final comparison ran without concurrent LLM inference. Earlier overlapped timings were excluded from this comparison.

| Metric | base.en | small.en |
| --- | ---: | ---: |
| Raw WER | 9/274 = 3.28% | 7/274 = 2.55% |
| WER after conservative entity resolution | 2/274 = 0.73% | 4/274 = 1.46% |
| Exact named entities, raw ? resolved | 0/5 ? 4/5 | 0/5 ? 2/5 |
| Complete normalized questions, raw ? resolved | 11/15 ? 14/15 | 11/15 ? 13/15 |
| Target technical-term occurrences | 17/17 | 17/17 |
| Median STT time | 0.595 s | 1.807 s |
| Total process CPU for 15 transcriptions | 36.80 CPU-s | 107.38 CPU-s |
| Maximum sampled process working set | 235.07 MiB | 437.20 MiB |
| Median / maximum name-resolution time | 0.045 / 0.845 ms | 0.047 / 1.420 ms |

RAM figures are sampled process working sets, not peak model-only memory. Entity counts require exact canonical names/recognized aliases, not merely phonetic intelligibility. Technical terms are a declared 17-occurrence fixture, not a universal terminology score. Full-clip comparison and separately synthesized/segmented Run B can produce different text variants: ?Micro 1? was repaired in the paired test, whereas Run B said ?Micro One.?

Actual synthetic examples:

- base.en: `fault Evra` ? `Faultivra`; `CODL AI` ? `Caudal AI`; `EtherAI` ? `Ethara AI`; `Micro 1` ? `micro1`.
- base.en: `my review` remains unresolved; it is **not** blindly replaced with Mayabu.
- small.en: `Mayabue` ? `Mayabu`, but `Kotl.ai` and `Ethereal.ai` remain unresolved.
- The user's reported `My ABU` and `Full Tivra` also resolve in **text-only checks**. `Cordalei` and `A Thor AI` do not pass the conservative threshold. These checks are not evidence about the user's original recordings.

No real-human/Indian-English recordings were available in the workspace. No new real-human WER, accent, background-noise, or microphone sensitivity accuracy claim is made. The paired 15-clip test is clean synthetic speech; Run B exercises generated pauses and multiple segments. Do not present it as a noisy human-interview benchmark.

## 6. Empty-context and generalization evaluation

Run C: five actual generated answers (Q10?Q14), **empty candidate context**, all five satisfactory in Codex review, zero refusals. Median completion 11.346 s. Correct technical responses do not depend on resume facts. Their wording can still vary, as Q14 in Run A demonstrated.

Run D: nine newly authored questions across two fictional profiles, unfamiliar projects/employers, Go/Julia/R/C# work, DNS, concurrency, Erlang, and signal processing. Initial review: **4/9 satisfactory**. Observed failures were retained:

- Concurrent ledger design overpromised exactly-once/in-order behavior without a complete atomicity protocol.
- Employer comparison invented an environmental-monitoring domain.
- The denial guard initially removed a supported no-field-deployment clause, leaving only a qualification.
- Mutex/semaphore output overgeneralized race prevention and count behavior.
- Spectral-leakage output included irrelevant sampling/overlap advice; retrieval had supplied an unrelated ML-leakage card.

Two targeted corrections followed the complete sequences: preserve an explicitly supported negative clause within a longer sentence, and disambiguate the ML reference term to ?data leakage.? Real Ollama retests produced:

> ?I'd need to confirm that detail. The project involved analyzing synthetic tidal observations in an R notebook and had no field deployment.?

> ?I would choose a window based on the signal's nature and the desired trade-off between main lobe width and side lobe level.?

The spectral retest used no unrelated ML card. Counting these targeted retests gives **5/9 satisfactory**, but that is **not an untouched holdout score**. The final tiny guard/reference changes were tested specifically, not followed by another complete 30-answer rerun. The final GUI speech-gate change is separately regression-tested with an uncertain, misspelled project question.

## 7. Stage timings and real integration

Final Run A medians (15 real requests):

| Stage | Measurement |
| --- | ---: |
| Speech end | 0.9 s in virtual capture; absent from typed run |
| Whisper | 0.595 s in isolated base.en comparison |
| Entity resolution | 0.045 ms in paired speech comparison |
| Intent classification | 0.803 ms |
| Context retrieval | 0.278 ms |
| Separate fact-selection inference | **0 calls / 0 s** |
| Prompt construction | 1.531 ms, includes classification/retrieval |
| Ollama prompt processing | 4.452 s |
| Model first token | 4.634 s |
| First response callback | 8.890 s; personal responses wait for review |
| Complete answer | 15.620 s |
| Deterministic answer review | 0.412 ms median across all 15 |
| Native overlay delivery-to-paint | 34.3 ms in separate live loopback test |

First callback is not a direct measurement of semantic usefulness or a GUI paint. Technical first-sentence timing and personal buffered completion differ. The first typed request took 36.280 s, including 7.667 s model loading and 16.487 s prompt processing. No global latency improvement is claimed. The user's 17.8 s reading/speaking-inclusive observation is not a comparable inference baseline.

Run B's 12 generated answers completed in a median 12.956 s after transcription; three clarification responses use no model. Do not count those instant clarifications as successful speed improvements. The saved completion grace is 0.2 s; it was not separately sampled in the final live run.

Earlier development runs overlapped inference requests and are not valid before/after latency controls. An earlier typed sequence also recorded two real TimeoutErrors, one with an anomalous 12,786 s wall-clock interval and another at 221 s. Their cause is unconfirmed; they are not ordinary inference-duration estimates. Separate retries succeeded. The final full typed and spoken sequences had no request errors.

Real Tk/Qt/Ollama/Whisper/WASAPI integration passed: startup, typed response, personal response, two follow-ups, cancellation, injected closed-port failure, recovery, Practice review, and overlay display. Widget text matched every successful generated response. Cancellation superseded the old request, queue size returned to zero, and recovery produced an answer in 9.992 s.

Synthetic speaker ? actual system loopback ? capture ? Whisper ? answer ? overlay: **10/10 accepted words, 13.854 s from playback start to completion, 0.470 s STT, zero discontinuities/damaged utterances/drops, zero Tk callback errors**. The saved threshold 0.012 and 500 ms buffer were used. No new human microphone or long-duration soak test was performed.

## 8. Regression, files, configuration, and remaining work

Final command `.\.venv\Scripts\python.exe -m unittest discover -s tests -q`: **150 passed, zero failures/skips, 7.764 s**. Compilation and `git diff --check` passed. Legacy renderer checks remain; three generation expectations were updated to test the new prose/buffering behavior rather than claim validated fact-ID output. New tests cover retrieval boundaries, unresolved topics, aliases, budgets, context refresh/formatting, speech gating, denials, and reference disambiguation.

Modified: `answer_engine.py`, `app.py`, `context_index.py`, `interview_intelligence.py`, `prompting.py`, `technical_knowledge.json`, `tests/audio_lab.py`, `tests/test_intelligence.py`, `README.md`, `AUDIT_REPORT.md`.

Added: `entity_resolution.py`, `tests/standard_questions.json`, `tests/standard_lab.py`, `tests/standard_audio_lab.py`, `tests/practical_generalization_lab.py`, `tests/test_practical_quality.py`.

`config.json` already had an overlay x-position change when work began; that user change was preserved. No model/audio preference or candidate file was changed. GUI controls, Freeze/Follow, pass-through, streaming placement, capture visibility controls, cancellation, reconnection, discontinuity handling, and RAM-only conversation storage remain. Physical controls across every recorder/display combination were not manually revalidated.

**Recommended configuration remains:** `qwen3:4b-instruct-2507-q4_K_M`, Whisper `base.en`, CPU/int8, RMS 0.012, 500 ms buffer, 100 ms reads, 0.9 s end silence, blanket vocabulary hints off. Retain the startup command:

```powershell
.\.venv\Scripts\python.exe app.py
```

Rejected/deferred: restoring the restrictive ID-only renderer; retaining unconstrained long personal answers; using generated answers as factual history; blanket vocabulary prompting; switching globally to small.en; lowering microphone sensitivity without new human calibration; claiming speed gains from overlapping/cache-mismatched runs; downloading another answer model before isolating these pipeline defects.

**Unmet targets:** 85/100, 12/15 satisfactory, zero unsupported personal claims, uniformly correct technical explanations, reliable real-human entity recognition, and demonstrated overall latency improvement. The code is better at using context and avoiding blanket refusals, but it is not certified as a reliably accurate interview answerer.

Exact next steps: (1) repeat the same mock interview manually and inspect Q3/Q6/Q7/Q8/Q14 claims; (2) use consented real Indian-English clips with names, pauses, and noise to compare models and calibrate microphone sensitivity; (3) strengthen positive-claim support and narrowly test atomicity/semaphore reasoning, without treating lexical overlap as proof; (4) measure cold/warm first-display latency in isolated runs; (5) verify multi-segment automatic question grouping in a real spoken sequence. Correct the displayed name or type it when recognition remains ambiguous. Do not treat missing evidence as a claim of no experience.

Normal operation still does not automatically save audio, transcripts, answers, or interview history. Opt-in lab responses were printed for requested review; numeric artifacts contain metrics/case IDs, not private responses. The excerpts above are saved only because this audit was explicitly requested. The application remains for independent practice and explicitly permitted assistance.

Earlier entries below describe historical implementations and are superseded by this entry where behavior differs.

---

# COPY BACK TO CHATGPT - INTELLIGENCE AND MODEL OPTIMIZATION AUDIT

Completed 10 December 2026 (Asia/Calcutta), following the 9 December reliability baseline. This entry describes only this intelligence pass; earlier audit entries remain below. **Implemented and validated. Keep the existing Qwen3 4B Instruct configuration. Personal grounding improved substantially; technical correctness remains limited. Microphone playback required audible output and temporary test sensitivity, not a saved configuration change.**

## 1. Confirmed root causes addressed

- Personal answers previously streamed unconstrained model prose before advisory checks. Actual baseline answers invented implementation details, motives, learning, performance improvements and personal outcomes. A warning after display did not prevent those claims.
- Routing missed some active-project references ("What results did it achieve?") and named-project questions without "you/your." Conversely, pronouns referring to a subject introduced in the same compound question could trigger an unnecessary hold.
- Technical generation had no local reference facts and repeatedly omitted mechanisms or made false claims. Small-model reasoning remains a limitation even when correct reference facts are supplied.
- Strictly blocking every unequal field description suppressed the real education answer: two source entries described the same degree/year/CGPA in different wording. The renderer now presents both source versions without claiming they contradict each other, merging them, or choosing one. Source files are untouched.
- Acoustic validation initially failed because Windows speakers were muted. Microphone mono RMS peaked at 0.00889, below saved threshold 0.012; neither separate channel nor amplified raw capture recovered the muted test speech. Digital loopback still worked. This explains this pass's playback failures, not the historical connection regression.

Actual exceptions: one baseline evaluation call raised `OllamaError: Ollama response error (TimeoutError): timed out`; the same case succeeded on one retry in 6.71 seconds. Its underlying stall was not established. Deliberate closed-port injection produced `ConnectionRefusedError: [WinError 10061]`; subsequent real generation recovered. Transport and timeout implementation were not changed. A native-window regression test failed while another live test overlay overlapped it, then passed in the isolated full suite; both logs are retained.

## 2. Useful techniques verified in public implementations

All five repositories were available; actual implementation files and license information were inspected. No repository code was copied.

- **local-ai-interviewer ? MIT:** [resume profile merging](https://github.com/Yuvakunaal/local-ai-interviewer/blob/main/backend/app/services/resume_profile.py) scopes roles by company/title/date; [evaluator](https://github.com/Yuvakunaal/local-ai-interviewer/blob/main/backend/app/services/evaluator.py) validates structured results and applies application-side policy. Adapted explicit validation and scoped evidence; rejected a second repair-model call on every question.
- **DeepInterview ? Apache-2.0:** [knowledge adapter](https://github.com/ngoanpv/DeepInterview/blob/main/apps/agent/src/deepinterview_agent/core/adapters/knowledge.py) returns citations and uses a LightRAG HTTP sidecar; its default implementation is a mock. Kept source provenance, avoided adding that service/framework.
- **AI-Helper ? no declared repository license found:** [retrieval](https://github.com/Gitodear/AI-Helper/blob/master/src/retrieval.py) fuzzy-ranks stories; [coach](https://github.com/Gitodear/AI-Helper/blob/master/src/coach.py) uses structured output. Inspected only; no code reuse. JSON prose alone does not establish factual grounding, so this implementation permits only validated fact IDs.
- **open-interviewer ? MIT:** [application](https://github.com/saber0830/open-interviewer/blob/main/src/app.js) calls local Ollama but its fallback evaluation rewards length, keywords, structure and numbers. Rejected these as accuracy measures.
- **grillkit ? Apache-2.0 in the actual LICENSE/source headers:** [section evaluation](https://github.com/Forkfield/grillkit/blob/main/app/interview/domain/section_evaluation.py) uses deterministic aggregation; [Whisper adapter](https://github.com/Forkfield/grillkit/blob/main/app/ai/whisper_stt.py) keeps an in-memory model and offloads blocking work. Retained existing local Whisper and deterministic validation, not its application stack.

## 3. Implemented improvements

- One short personal fact-selection call, capped at 96 tokens. Strict JSON shape/ID validation occurs before any generated text reaches the UI. Only complete, attributed source excerpts are rendered; arbitrary generated achievements cannot pass this route. Missing facts/conflict alternatives can be answered deterministically with no model call.
- Preserve negations, synthetic-test qualifications, entities and metrics together. Conservatively flag missing challenge/motive/learning/metric/tool details. This is selective coverage checking, not a general entailment classifier.
- Personal selection tokens remain hidden; visible latency includes validation. Technical answers retain token streaming, existing cancellation and epoch protection. Practice review records selection/source details and clears stale validation fields between requests.
- Fifteen small offline technical reference cards, independently written factual summaries with source links, original-note CC0 permission and no copied documentation/code. Bounded lexical retrieval adds up to two notes when matched and evicts whole notes to fit the existing byte budget. Domains cover programming/DSA/OOP, SQL, OS, networking, Docker/Linux/Git, ML, testing and API/cache design. This is limited coverage, not an exhaustive knowledge base or prepared answer bank.
- Fixed reference-routing cases while respecting explicit typed/review overrides. A newly introduced guard briefly blocked a confirmed SQL question ending in WHERE; validation caught it, it was corrected, and a regression test was added.
- Windows test helper reads speaker mute/volume and supports explicitly requested temporary audible playback with restoration. No production audio, Whisper, transport or overlay implementation was rewritten.

## 4. Modified and added files in this pass

Production: `app.py`, `prompting.py`, `interview_intelligence.py`; added `answer_engine.py`, `technical_knowledge.py`, `technical_knowledge.json`.

Validation: added `tests/intelligence_cases.json`, `tests/intelligence_lab.py`, `tests/test_intelligence.py`, `tests/audio_endpoint_lab.py`; updated `tests/architecture_model_lab.py`, `tests/critical_live_lab.py`, `tests/test_critical_regression.py`.

Documentation: `README.md`, `AUDIT_REPORT.md`. Earlier uncommitted work remains intact. Personal context files, saved configuration, models already installed, capture buffer, Whisper and overlay controls were preserved. No dependency installation, application rebuild or ZIP. Only one additional model package was downloaded.

## 5. Models and configurations investigated/tested

`ollama list` was checked before downloading; C: had about 84.0 GB free. Usable physical RAM was 16.57 GB with 14 logical processors; the desktop sometimes had only about 1.5 GB free while the current model was resident. The current model reports zero VRAM offload.

| Candidate | Verified package | Runtime comparison |
|---|---|---|
| Existing Qwen3 4B Instruct 2507 | Q4_K_M, about 2.5 GB | Baseline and updated application, full quality evaluation |
| [Qwen3.5 4B](https://ollama.com/library/qwen3.5:4b-q4_K_M) | 4.21B, Q4_K_M, about 3.3 GB including packaged vision projector | Downloaded once; eight matched development cases, thinking disabled |
| [Qwen3 8B](https://ollama.com/library/qwen3:8b-q4_K_M) | 8.19B, Q4_K_M, 5.2 GB | Availability inspected; not downloaded or benchmarked |
| [Llama 3.1 8B](https://ollama.com/library/llama3.1:8b) | 8.03B, Q4_K_M, 4.9 GB | Availability inspected; not downloaded or benchmarked |

The two 8B candidates would need their weights plus runtime/KV/compute buffers; roughly 6?8 GB is a planning estimate at modest context, **not a measurement on this machine**. Prioritized the smaller Qwen3.5 alternative rather than downloading all candidates. Existing Qwen2.5 3B and older Qwen3 4B packages were preserved, not benchmarked in this pass.

Matched comparison: same eight questions, fictional facts, reference notes, temperature 0.2, context 3072, ordinary answer cap 260 and personal selection cap 96. One cold request followed by seven warm requests per model; the other model was unloaded first. Qwen3.5 used `think=false`; the current Instruct model is non-thinking. No configuration file was switched.

## 6. Measured model comparison

| Metric | Current Qwen3 4B | Qwen3.5 4B |
|---|---:|---:|
| Technical rubric: full / partial / material failure, 5 questions | 3 / 2 / 0 | 3 / 2 / 0 |
| Grounded personal answers, 3 questions | 3/3 | 3/3 |
| Cold visible first token | 10.21 s | 12.27 s |
| Cold complete answer | 17.39 s | 26.93 s |
| Warm median visible first token | 1.55 s | 5.77 s |
| Warm median first complete sentence | 2.84 s | 7.80 s |
| Warm median complete answer | 6.96 s | 15.76 s |
| Warm technical median total, four cases | 8.78 s | 17.58 s |
| Personal median total, three cases | 1.48 s | 5.97 s |
| Maximum sampled Ollama + llama-server working set | 3.24 GB | 3.91 GB |
| Warm median process CPU seconds per response | 49.05 | 98.34 |

GB is decimal; working-set samples are not peak committed memory and exclude Whisper/desktop processes. CPU seconds aggregate cores, not elapsed time. First sentence uses a punctuation timing proxy; it is not a semantic usefulness detector. Small, single-pass comparisons do not establish statistical significance. Initial exploratory resource sampling missed `llama-server`; those RAM/CPU values were discarded and the matched comparison was rerun with the correct processes. Qwen3.5 was more verbose without a clear correctness gain. Current model is the practical winner **among the configurations actually tested**, not a claim about all local models.

## 7. Technical accuracy before and after

48 diverse cases: 24 development, 16 initial holdout cases subsequently treated as validation after a guard failure, and a fresh eight-case final holdout. Actual answers were read against factual rubrics by this agent, not keyword-scored or independently/blindly judged. Scores: full, partial/incomplete, material failure. Baseline content scoring uses the successful retry for the one timeout and reports that service failure separately.

| Technical subset | Before: full / partial / failure | After: full / partial / failure |
|---|---:|---:|
| Development, 14 | 2 / 10 / 2 | 7 / 6 / 1 |
| Validation, 10 | 0 / 7 / 3 | 1 / 7 / 2 |
| Fresh final holdout, 5 | 0 / 4 / 1 | 0 / 5 / 0 |
| Total, 29 | 2 / 21 / 6 | 8 / 18 / 3 |

Reference-supported development answers improved on indexing, TCP framing, idempotency and leakage. **Broad generalization is not established:** all five final technical answers remained incomplete. Remaining material failures include an incorrect binary-search insertion claim in one run, a contradictory deadlock answer, and an overgeneralized LEFT JOIN/WHERE explanation. Correct reference notes do not guarantee correct synthesis.

The fresh final generation implementation was frozen before those outputs were inspected. A later live-only change displays conflicting field variants instead of blanket withholding; the final fixtures had no conflicts, and dedicated tests cover that added branch. All evaluation cases are now exposed and must not be treated as untouched in future tuning.

## 8. Personal factual consistency before and after

Across 17 personal cases, **12 baseline answers contained unsupported personal claims; 0 updated answers did**. This includes new projects/employers, missing dates/revenue/motives/learning, cross-project technology and active-topic follow-ups. The strict renderer enforces source wording; it does not certify source truth or perfect routing/relevance. Personal wording is less conversational, especially labeled profile excerpts.

Median personal completion across these cases fell from **5.80 s to 2.08 s** (mixed warm/cache conditions, descriptive rather than a controlled speedup claim). Eight manually annotated fact-retrieval checks covered 11 requested source propositions: recall improved 10/11 to 11/11. Strict relevance precision was 10/12 before and 11/14 after: extra same-entity context remains, so retrieval precision did **not** improve. No other project's facts were substituted in those checks.

## 9. Actual before-and-after examples

- Aurora challenge, before: invented false-positive problems, missing delimiters, large datasets and balancing performance. After: quotes the Rust validator and 23 malformed rows in a synthetic fixture, then says **"The requested detail isn't established in my notes."**
- Cinder language choice, before: invented Windows/cross-platform, Visual Studio, .NET and debugging motivations. After: **"The requested detail isn't established in my notes."**
- Payment retry, before: check whether a key exists and reject/ignore duplicates, omitting the race. After: includes **atomic recording of the operation result** and explicit concurrent-duplicate/key-reuse semantics.
- ML leakage, before: generic clean-data/splitting advice. After: split before preprocessing, fit transforms only on training folds, use pipelines and respect time/group boundaries.
- Remaining failure: updated LEFT JOIN answer claimed WHERE filtering makes the join inner, then used `WHERE B.id IS NULL` as its example. It remains incorrect; the audit does not count it as repaired by merely adding references.

## 10. Regression and real integration results

**129 regression tests passed, zero failures/skips, 5.59 seconds, exit 0**, when run separately from the live overlay. `git diff --check` found no whitespace errors. The overlapping-window failure and isolated passing log are retained.

Actual Tk app, Practice review, Ollama, Whisper, WASAPI devices and Qt overlay were used. Only preference-file writes were disabled in the harness; inference and UI were real.

- Startup reached Ready with the original Qwen and `base.en`.
- Typed technical answer: 497 characters, 8.53 s, widget exactly matched generated text.
- Real resume question: 459 characters showing source alternatives, 0.54 s. This deterministic evidence answer intentionally uses no LLM call. Two follow-ups displayed the same supported facts without fabricating elaboration.
- Six-turn fictional real-service conversation preserved Lantern, disclosed missing challenge, switched to Delta, answered SQL theory, and handled action/check-in without inference.
- Cancellation superseded the prior request; successor produced 562 characters in 13.00 s, queue empty. Closed-port error was exposed; restored endpoint produced 471 characters in 8.31 s.
- Loopback: ten reference words, zero word errors; 524-character answer in 12.39 s, Whisper 0.47 s; zero discontinuities, damaged utterances or queue drops. Saved capture threshold 0.012 used.
- Final microphone: the **actual accepted question** matched all ten reference words with zero errors; 518-character answer in 13.57 s, Whisper 0.59 s; 219,200 captured frames, zero discontinuities/damaged utterances/drops. Required temporary speaker volume 60%, unmuted output and test-only microphone threshold 0.004. The saved 0.012 threshold remains unchanged. This proves the calibrated acoustic pipeline, not reliable playback recognition under every room/volume condition.
- Overlay was visible, real paint observed (final mic delivery-to-paint about 26 ms), answer widgets matched output and no Tk callback errors occurred. Technical answers streamed; personal answers appeared after validation.

Initial muted-speaker and low-level microphone runs failed and remain recorded. A later run produced an answer while its latest transcript had already changed; the harness now verifies the accepted question separately and fails on a mismatch. Original speaker volume **0.900959** and **muted=true** were verified restored after audible tests. No audio recordings or actual resume answers were saved in test artifacts.

Evidence lives under ignored `test-artifacts/intelligence/`: baseline/updated JSONL outputs, `review.json`, matched model comparisons, `fact-retrieval.json`, `thread-experiment.json`, `conversation.jsonl`, live application/audio results, endpoint/microphone measurements and regression logs.

## 11. Rejected experiments and reasons

- Qwen3.5 default adoption: no clear accuracy gain in the matched sample; about twice the warm completion/CPU cost and more RAM. Download remains available, original model retained.
- Manual thread reduction: warm TCP request took 6.83 s at default, 7.78 s with six threads, 7.79 s with four. First requests after changing thread count triggered reloads and were not treated as warm comparisons. One CPU-counter delta crossed a runner restart and was invalid. Insufficient benefit to change settings.
- Prompt-only or after-the-fact warning grounding, keyword accuracy grading, a second LLM judge per answer, fuzzy cross-entity matching, a vector database/RAG sidecar, new Whisper models and downloading every 8B candidate: unnecessary or not supported by evidence.
- Blanket withholding for unequal field wording: replaced with exact source alternatives after actual education context exposed the problem.
- Saved audio sensitivity reduction: not applied. Muted/quiet playback was a test condition; capture buffers, channels, sample rate and production thresholds remain intact.

## 12. Recommended model and configuration

Keep `qwen3:4b-instruct-2507-q4_K_M`, temperature **0.2**, `num_ctx=3072`, ordinary cap **260**, automatic threads, existing **60-minute residency**, and Whisper **base.en**. Personal selection internally caps at 96 tokens. Keep the 500 ms capture buffer/100 ms reads and the user's saved settings. No configuration or personal fact file was rewritten by this pass.

Startup remains:

```powershell
.\.venv\Scripts\python.exe app.py
```

## 13. Remaining limitations and exact next steps

1. Start the app with the unchanged command and inspect Practice review on personal questions. Source excerpts are intentionally cautious; correct or clarify source files yourself where necessary. Different field descriptions are not automatically declared equivalent.
2. For repeatable speaker-to-microphone validation, run `tests/audio_endpoint_lab.py --speaker-volume 0.6 --mic-threshold 0.004` with the venv Python. It explicitly makes playback audible, runs the real microphone pipeline and restores speaker settings. It does not save microphone sensitivity. Test ordinary human speech separately before selecting a permanent sensitivity; no live human-voice test was performed.
3. Do not treat technical responses as authoritative. The next justified improvement is broader, independently reviewed reference coverage and unseen rubrics for joins, concurrency and algorithmic complexity, not another architectural rewrite. Use a new holdout; these 48 cases are now exposed.
4. Personal routing and lexical retrieval can still miss intent/relevance. Whole-source excerpts are less natural and may include extra context. Source correctness, semantic equivalence and arbitrary contradictions are not automatically verified.
5. One baseline service timeout recovered but its original stall remains unexplained. Long-duration sessions, diverse accents/noise, stronger statistical model comparisons and independently graded answers remain unvalidated. The 8B alternatives were not benchmarked.

---

# COPY BACK TO CHATGPT - CRITICAL CONNECTION AND AUDIO REGRESSION FIX

9 December 2026. This entry supersedes earlier connectivity/audio validation statements where inconsistent.

## Confirmed root causes

1. **Practice review could stop answer delivery.** The new `practice_request` event supplied `category` both explicitly and through `**diagnostics` to `dict.update`. This raised `TypeError` inside `_drain_events`, before its next Tk callback was scheduled. Ollama could generate tokens while the UI stopped consuming events. Reproduced with the application's actual `build_messages` diagnostics, not a guessed payload.
2. **Clear retained stale duplicate-question state.** `clear_all()` cleared the displayed question, answer and history but retained `_active_question`. The audio acceptance path then rejected the same spoken question after Clear. Reproduced and covered by a new test. Context reload now also resets that marker. An initial microphone-to-answer run failed; the final run successfully repeated the same question across microphone and loopback after Clear.
3. **The overlay error label was misleading.** Audio, transcription, context, UI and answer errors were all rendered as ?Connection issue.? They now have stage-specific labels; the actual exception remains accessible in Timing details and Practice review.
4. **The default recording buffer had little scheduling headroom.** On this machine, SoundCard's device-period default produced a 356-frame buffer at 16 kHz, about 22.25 ms. Injecting 50 ms delays between reads caused 62 microphone discontinuities in about four seconds and approximately 0.85 seconds of inferred missing device audio. An 8,000-frame/500 ms buffer eliminated those discontinuities in the same probe. Reads remain 1,600 frames/100 ms; speech-end settings and sample rate are unchanged.

The exact historical exception from the user's original session was unavailable: the remaining old overlay had no discoverable main application window/backend process. The bugs above are confirmed reproductions, not a claim that every historical ?Connection issue? had one cause. Idle capture produced no discontinuities; CPU/scheduling contention is a demonstrated vulnerability, but the original hundreds of warnings were not recorded with a scheduling trace.

## Actual exceptions identified

- **Application regression:** `TypeError: dict.update() got multiple values for keyword argument 'category'`.
- **Deliberately injected live network failure:** `OllamaError: Ollama response error (ConnectionRefusedError): [WinError 10061] No connection could be made because the target machine actively refused it`. Restoring the correct endpoint recovered generation.
- **Validation-harness defect, not an application defect:** `binascii.Error: Invalid base64-encoded string...` when PowerShell serialized one synthesized audio sample as a JSON string instead of a list. Fixed the single-sample handling in `tests/audio_lab.py` and repeated the live audio tests.

No ordinary Ollama chat transport exception was reproduced against the healthy endpoint. Three exact application prompts succeeded through both the previous `requests` transport and the cancellable transport: **6/6 real chat calls** before transport hardening. Therefore the reliable cancellation behavior was retained instead of rolling back without evidence.

## Changes implemented

- Merge diagnostic dictionaries without duplicate keyword arguments. A malformed event or overlay-sync failure no longer permanently stops the UI polling schedule.
- Preserve exception types and details in RAM diagnostics, including startup availability failures. HTTP errors include the server's bounded error body; malformed stream packets now produce explicit parsing errors.
- Explicit UTF-8 HTTP request bytes and correct byte-based content length. Close sockets after connection setup failures. Preserve the serialized request lock, cancellation watcher and request-epoch protection.
- Reset duplicate detection on Clear and context reload. Keep the last nonempty transcript available in Practice review so a later empty noise/silence transcript does not erase the useful diagnostic evidence.
- Request a 500 ms WASAPI buffer while retaining 100 ms application reads. Observe native discontinuity flags without filtering or suppressing SoundCard warnings. Record received frames, read time, discontinuities and damaged utterances.
- On a detected gap, invalidate pending fragments and withhold the damaged utterance rather than generate from potentially incomplete speech. The user is asked to repeat or type the question. Native capture continues; fatal device errors retain the existing stop/restart behavior.

Microsoft defines the discontinuity flag as a glitch indication; device positions are frame-based. The test probe normalizes device positions using the endpoint's 48 kHz rate rather than incorrectly treating them as 16 kHz output positions. The small approximately 1.94 ms startup/resampling offset also appeared in no-loss trials. [Microsoft GetBuffer documentation](https://learn.microsoft.com/en-us/windows/win32/api/audioclient/nf-audioclient-iaudiocaptureclient-getbuffer)

Context indexing, intent classification, conversation-memory architecture, models and personal facts were preserved. No model downloads, new dependencies, rebuild or further intelligence upgrade was performed.

## Modified files

- `app.py`: event-drain recovery, diagnostic merge, exception stages/details, Clear/reload duplicate reset, transcript retention and audio-health integration.
- `audio_capture.py`: buffer headroom, native gap counters, damaged-utterance handling and read metrics.
- `cancellable_http.py`: UTF-8 payload, connection cleanup and HTTP error details.
- `ollama_client.py`: readiness exception retention and explicit transport/stream errors.
- `tests/test_critical_regression.py` (new): diagnostic delivery/recovery, repeated spoken questions after Clear, audio gaps, UTF-8/chunked HTTP, HTTP error bodies and readiness failures.
- `tests/critical_live_lab.py` (new): actual application, local services, cancellation/recovery and microphone/loopback playback checks. Non-successful checks produce a failing exit status.
- `tests/audio_buffer_lab.py` (new): Windows buffer/scheduling-stall probe with numeric output only.
- `tests/audio_lab.py`: handle a single synthesized sample correctly.
- `tests/test_state_app.py`: assert the corrected answer-error label and diagnostic guidance.
- `README.md`, `AUDIT_REPORT.md`: current recovery instructions, audio counters and evidence.

Other uncommitted changes predated this repair and were preserved. `config.json`, `prompting.py`, `context_index.py`, `interview_intelligence.py`, `transcriber.py`, and overlay implementation files were not changed by this repair.

## Real Ollama and application integration results

The live harness used actual Tk widgets, the real overlay child, actual Whisper and Ollama, and real audio devices. It only disabled preference-file writes to avoid changing user settings; inference, capture, transcription, workers, startup and event delivery were not mocked. Practice review was enabled throughout.

| Mandatory check | Actual result |
|---|---|
| Startup/model readiness | Reached Ready; configured Qwen and `base.en` loaded; no error. |
| Typed technical question | 478 answer characters in 8.67 s; displayed Tk text exactly matched generated text. |
| Resume-based question | 206 answer characters in 6.45 s using the actual loaded profile; widget match confirmed. |
| Continuous follow-ups | Two answers, 347/304 characters, 7.72/7.42 s; history advanced to four turns. |
| Microphone transcription and answer | Final speaker-to-microphone trial: 10 reference words, 0 word errors, 512 answer characters, 13.74 s from playback start to completion. |
| System-loopback transcription and answer | Final trial: 10 reference words, 0 word errors, 508 answer characters, 14.01 s from playback start to completion. |
| Cancellation then generation | Prior request superseded after about 0.3 s; subsequent answer completed, 605 characters; pending queue empty. This is not a measurement of server-side cancellation latency. |
| Overlay streaming/rendering | Real child running and visible; paint callback observed (latest delivery-to-paint about 42.9 ms); no Tk callback exceptions. Main answer widgets matched generated text. |
| Connection-failure recovery | An intentionally closed local port produced WinError 10061 with diagnostic details. Restoring `127.0.0.1:11434` produced a 572-character answer in 11.16 s. |
| Full regression suite | 110 passed, 0 failed, 0 skipped; Python exit code 0. |

The initially failed microphone trial is retained in `test-artifacts/critical-live-results.json`; the successful final repeated-question microphone/loopback results are separately recorded in `test-artifacts/critical-audio-live-results.json`. Do not mistake the earlier failure for the final outcome or omit it from the investigation history.

Desktop inspection was stopped with the physical Escape key. No further computer-use calls were made. Subsequent validation used the authorized application test harness and rendering telemetry, not a claim of independent human visual review.

## Audio reliability results

- Default devices: Microphone Array (Intel Smart Sound Technology for Digital Microphones), two channels; Speakers (Realtek Audio), two channels.
- Application capture rate stays 16 kHz; device-position probe observed a 48 kHz endpoint clock. No sample-rate or device-setting changes were made.
- Idle microphone/default buffer: zero warnings/discontinuities over approximately four seconds. Idle loopback had no native packets, so its zero count is not evidence about active playback.
- Microphone/default buffer with injected 50 ms stalls: **62 discontinuities**, 51,200 returned frames over 4.12 s, approximately **0.8565 s inferred device-position loss** including the small startup offset.
- Microphone/500 ms buffer with the same stalls: **0 discontinuities**, 64,000 returned frames over 4.07 s; only the same approximately 1.94 ms startup offset.
- Final live microphone capture with Whisper/Ollama loaded: **220,800 frames, 0 discontinuities, 0 damaged utterances, 0 queue-dropped questions**. Maximum blocking read about 0.121 s; latest STT 0.568 s.
- Final active loopback capture: **228,800 frames, 0 discontinuities, 0 damaged utterances, 0 queue-dropped questions**. Maximum blocking read about 0.138 s; latest STT 0.476 s.
- A separate recorded-in-RAM acoustic probe transcribed the synthetic question with 0 word errors from the mixed signal and each channel separately. This ruled out channel cancellation as the cause in that trial; channel selection was not changed.

Warnings were not simply suppressed. The buffer change addresses a reproduced scheduling failure; native flags remain observable, and any future damaged utterances are explicitly counted/withheld. Historical loss from the user's original warning storm cannot be quantified retrospectively without its packets or audio.

## Regression test results

**Final: 110 passed, 0 failed, 0 skipped, 5.135 s; Python exit code 0.** No final ResourceWarnings. `py_compile` and `git diff --check` passed; Git only noted normal Windows LF/CRLF conversion notices.

The suite includes real loopback HTTP tests for UTF-8 payloads split across chunked HTTP packets, detailed error bodies, stalled-header cancellation followed by a successful request, UI delivery with real diagnostics, recovery from a malformed event, and damaged-utterance handling. Existing context, memory, Freeze, queue, stale-response and overlay tests remain included.

An intermediate native hit-target test failed while the real integration overlay was also running. It passed in the final isolated suite; running multiple topmost test windows concurrently interferes with that native hit-test assertion. The final run was isolated and retained the original assertion.

Evidence: `test-artifacts/critical-tests-final.txt`, `critical-live-results.json`, `critical-audio-live-results.json`, `regression-buffer-measured.jsonl`. Audio and resume answers were not saved by these checks; metrics and actual error descriptions were saved deliberately for the audit.

## Remaining limitations

- The exact exception from the original historical session is not available. Confirmed reproductions and successful current runs establish the repaired paths, not every possible original cause.
- Acoustic TTS playback was tested through the real microphone at the user's request; a long session with live human speech, noise, device switching and unplug/replug still needs validation.
- Native gap monitoring uses the installed SoundCard Windows recorder interface. It detects discontinuities but does not reconstruct lost samples. The test-only device-position adapter is backend-specific.
- Server-side inference termination remains controlled by Ollama. Client cancellation, serialization and subsequent generation were tested; connect and warmup retain their separate timeouts.
- The previous answer-quality limitations remain. This pass restores delivery/capture reliability and does not claim factual correctness of generated answers.

## Exact next steps

1. Restart the main application and its old overlay so the running processes load this code: `.\.venv\Scripts\python.exe app.py`.
2. Keep Practice review open during a short normal session. Confirm typed answers, then microphone or loopback; monitor the new audio-health counters.
3. If an issue recurs, copy the actual exception/error stage and audio counters from Practice review or Timing details. Do not infer an Ollama outage solely from a short overlay label.
4. Repeat a longer human-speech session under the normal workload. Leave the models, transcription settings and 500 ms capture buffer unchanged unless measured evidence justifies another reliability adjustment.

---

# COPY BACK TO CHATGPT - INTERVIEW ASSISTANT ARCHITECTURE AUDIT

9 December 2026. This section supersedes older architecture and evaluation claims below.

## 1. Overall status

Implemented a coordinated local architecture upgrade and validated it with offline tests, actual Ollama generation, synthetic Whisper audio, real system loopback, a microphone-open check, native GUI tests and a continuous simulated session. The app remains runnable with `.\.venv\Scripts\python.exe app.py`.

The reliability objective is **not fully met**. Routing, source separation, freshness, budgeting and cancellation are materially improved, but generated technical errors and unsupported personal claims remain. Suitable for supervised independent practice with verification, not unattended factual assistance. No personal context files were edited, no ZIP was made, no models were changed, and no external paid service was introduced. Existing uncommitted work was preserved.

## 2. Confirmed root causes

| Cause | Evidence | Correction / status |
|---|---|---|
| Fixed discovery and silent text cuts | Previous loader read eight named files and sliced them at 2,500?9,000 characters. The current project notes extend well beyond that architecture. | Recursive TXT/Markdown discovery; full source read; sentence/section indexing; whole-fact budgeting with omission diagnostics. |
| Profile-specific routing | Source contained employer and benchmark names and a degree/domain-specific prepared introduction. | Removed those routing and canned-answer dependencies. New entities come from context. |
| Missing personal intent | Baseline answered ?I didn't work at Cedar Labs? despite supplied fictional employer facts. Later testing exposed ?work you completed? as another missed past-tense construction. | Personal/hypothetical/theory separation, entity matching and past-tense cues; added regressions. |
| Lexical gates miss real questions | ?Does READ COMMITTED?? was held; ?a service that fails? was treated as a conversation reference. | Broader question auxiliaries; narrowed pronoun patterns so relative clauses do not automatically inherit a topic. |
| Context documents had instruction authority | Previous prompt placed selected document text in the system message. | Stable instructions in system role; source-tagged facts, conflicts, history and question in a JSON user payload. Documents are explicitly untrusted data. |
| Thin conversation state | Prior turns primarily stored question/answer/category and a concatenated anchor. | Four bounded RAM turns now retain active entity/project/employer, referenced files, tools, task and topic-change metadata. Selective follow-up context. |
| Stalled cancellation | Old cancellation was checked only after `iter_lines` yielded. A silent server could retain the worker until timeout. | Synchronous cancellable HTTP transport with a socket shutdown watcher; lock stays held until request unwinds. A stalled-header server test cancels in under one second and completes the next request. No detached generation worker. |
| Unbounded pending model requests | Model request queue was unbounded even though candidate review was bounded. | One pending request, replacing superseded pending work. Eight review candidates retained. |
| Model factual errors despite better context | SQL, C++, OS and benchmark answers contained material misconceptions; a project follow-up invented its challenge and another claimed optimization never supplied. | Candidate perspective instructions and lightweight action/number/result warnings added. **Not solved** by prompting or validation heuristics. |
| Vocabulary hints can hurt recognition | Baseline synthetic WER 4/118; short hints produced 5/118 errors. | Vocabulary extraction available but disabled by default. No fuzzy transcript rewriting. |

Not confirmed: the exact transcription or UI cause of the historical mock-interview incident, because its original audio and full request trace were not provided. Speaker attribution, arbitrary prose conflicts, semantic reference ambiguity and third-party Ollama cancellation timing remain limitations rather than proven fixes.

## 3. Architectural improvements

Context: recursive UTF-8 discovery; source paths/paragraph lines; content fingerprints refreshed before generation; duplicate sections; conservative entity/field conflicts without newest-file precedence; entity-scoped retrieval; optional version suffix recognition; conservative UTF-8-byte prompt budget with response reservation. There is no persistent retrieval cache to become stale. Formatting and labeled headers materially affect extraction quality.

Understanding: local linguistic patterns, exact entities and conversation signals route personal answers, technical explanations, hypotheticals, action cues, incomplete questions, uncertain candidates, acknowledgements and communication checks. Confidence is a heuristic score, not a calibrated probability. Education/background currently share the profile category. No extra per-question inference call.

Memory: at most four RAM turns, with one active entity and selective relevant history. Explicit new named topics do not inherit the prior project's facts. This is not full semantic resolution of every folder, ordinal run, earlier decision or ambiguous reference.

Generation: instructions separated from reference data; facts retain source metadata; documents do not get system authority; old generated answers are cleared from the local prompt history when context changes. No profile-specific prepared intro. A personal-answer review warning flags some unsupported numbers, actions, deployment and repeated-run claims. It can miss paraphrases and can produce false positives; streamed text is not guaranteed factually correct.

Experience: existing overlay controls, stationary streaming, Freeze, Follow, font, opacity, movement, resizing, topmost, pass-through, Settings, Copy/Clear, review and minimize/restore retained. Demonstrations produce a cue, not an action or completion claim. Practice review includes complete messages, classification reasons, references, sources, conflicts, omitted sections, revision, validation warnings and timings. Application interview content stays RAM-only. Synthetic evaluation artifacts are deliberately written under ignored `test-artifacts/`.

## 4. Files modified

Modified in this pass:

- `app.py`: routing, fresh context snapshots, bounded pending queue, structured turn metadata, diagnostics and claim warnings.
- `prompting.py`: generalized classification integration, reference-aware retrieval, structured messages and budget checks; removed old specialized selection/instruction code.
- `question_processing.py`: removed profile-specific prepared intro and expanded complete-question openings.
- `session_state.py`: bounded turn metadata extraction.
- `ollama_client.py`: cancellable transport integration and cancel-aware lock acquisition.
- `transcriber.py`: optional bounded vocabulary hints; normal decoding unchanged.
- `tests/test_interview_logic.py`, `tests/test_fast_response.py`: fictional facts and new prompt/intro contracts, replacing brittle assertions about the real resume and removed benchmark category.
- `tests/test_pipeline_improvements.py`, `tests/test_reliability.py`: facts now checked in reference payload, not system instructions.
- `tests/test_overlay.py`: transcriber stub supports vocabulary; earlier unrelated changes preserved.
- `tests/test_state_app.py`: distinct question epochs plus newest-pending queue contract.
- `tests/audio_lab.py`: controlled optional hint comparison.
- `tests/performance_lab.py`: rejects obsolete style-only baselines rather than silently measuring the wrong prompt.
- `README.md`, `AUDIT_REPORT.md`: current usage, evidence and limitations.

Added:

- `context_index.py`: discovery, indexing, source metadata, duplicate/conflict detection, entity separation and vocabulary extraction.
- `interview_intelligence.py`: intent/routing, reference decisions and claim-review signals.
- `cancellable_http.py`: synchronous socket-aware local streaming transport.
- `tests/test_architecture.py`: freshness/conflicts, source separation, budgeting, routing, unsupported claims and stalled cancellation regressions.
- `tests/architecture_eval.py`, `tests/architecture_cases.json`: 188 synthetic routing/retrieval cases and metric runner.
- `tests/architecture_model_lab.py`, `tests/architecture_answer_cases.json`: fictional model comparisons, continuous conversations and 17 explicit technical rubrics.

`config.json`, `overlay_bridge.py`, `overlay_window.py` and `tests/practice_lab.py` already had changes when this task started; this pass did not author their existing changes. Personal `context/` files were not rewritten.

## 5. Before-and-after examples

Actual local Qwen outputs, not illustrative rewrites:

**Documented Docker employment:** Before: ?I didn?t work at Cedar Labs, so I never used Docker there.? After: ?At Cedar Labs, I built Docker test environments to support development and testing workflows.? The after answer retains the documented no-production boundary, but adds plausible workflow benefits not explicitly supplied.

**Python generator mechanism:** Before: ?When a generator yields, it pauses and saves its current state?variables, position in code?so it can resume later.? After: ?When a generator yields, execution pauses, and the frame is suspended, preserving local variables and the execution point.? Both useful; no claim that the baseline was wrong.

**Retrying HTTP POST:** Before: ?I'd retry a failed HTTP POST if the error is transient, like a 5xx server error or timeout.? After: ?I?d set a maximum number of retries and only retry on transient errors like 5xx or connection timeouts? I?d ensure idempotency if the endpoint supports it.? Better coverage of jitter/idempotency, still insufficiently explicit about unsafe non-idempotent retries.

**SQL failure:** The after answer stated ?READ COMMITTED allows dirty reads?. This is incorrect and is recorded as a failure, not an improvement.

**Personal hallucination remains:** A later result answer added ?The detection was consistent across multiple test runs? although the fictional facts only supplied 18 malformed records in a synthetic fixture. A continuous follow-up invented a challenge, and a project switch invented query optimization. These defeat any claim of guaranteed grounding.

Raw fictional outputs: `test-artifacts/architecture-model.jsonl`, `architecture-comparable.jsonl`, `architecture-domains.jsonl`, `architecture-conversation.jsonl`.

## 6. Generalization results

188 synthetic cases across eight fictional profiles/employers/projects and 20 technical subjects: 124 development and 64 initially held-out cases. Holdout uses separate names and technical subjects but shares some templates. Its wording diversity is limited; this is not an independently authored generalization benchmark.

Development: 124/124 intent and routing decisions correct. Holdout first evaluation: 63/64 intent/routing correct (98.44%), with ?Some random words? classified as incomplete rather than uncertain. That failure was not tuned away. Later regressions addressed independently observed GUI/model cases; final recheck retained the same holdout result. Holdout is now exposed and must be retired for future generalization claims.

Known-source entity retrieval: development 40/40, holdout 24/24 required entities recovered, no extra entities in those cases. Precision and recall therefore both 100% **at entity level**, not fact-level precision/recall. Holdout active-reference resolution: 6/6. Unknown-employer, versioned project, edits, additions, conflicts and source isolation have separate regression tests.

## 7. Evaluation results

Automated holdout: acceptance 64/64; zero false answer triggers; zero missed genuine questions; zero observed cross-entity contamination among the 24 retrieval cases. These small, structured cases do not establish arbitrary-resume performance.

Seventeen actual technical answers generated during the pass were reviewed against predeclared criteria by this agent: **3 fully met, 10 partial, 4 failed**. Full: Python generator state, Floyd cycle detection and container determinism limitations. Material failures: C++ lifetime safety, SQL dirty reads, page-fault behavior and shortcut-resistant benchmarking. Several other answers omitted essential mechanisms or qualifications. All 17 ended with punctuation and none reported token-limit termination; grammatical completion is not content completeness. Review records are in `test-artifacts/architecture-answer-review.json`.

Relevance/naturalness: generally direct and readable, but no independent calibrated score is claimed. Unsupported personal claims were observed in real generated answers; warning checks are not an entailment verifier. The domain run preceded the final question-auxiliary and write-permission routing corrections; its full generation set was not repeated after those changes. Independent human-reviewed answers: **0**. No fabricated factual-consistency percentage.

The live continuous conversation generated four answers across a project, follow-up, new project and technical topic; action/check-in turns generated no model answer. Topic routing worked; personal hallucinations remained.

## 8. Performance results

Same Qwen model, 3,072 context, temperature 0.2 and 260 answer tokens; serial A/B calls with alternated order on four unfamiliar formulations:

| Median | Before | During upgraded pass |
|---|---:|---:|
| First token | 0.524 s | 0.659 s |
| First sentence | 2.330 s | 2.494 s |
| Complete answer | 6.936 s | 7.469 s |

Small exploratory sample, mixed answer lengths/cache prefixes; regression checks briefly overlapped startup. One after response was an incorrect missing-context fallback whose routing was subsequently corrected. These figures do **not** establish a speedup or a strict final-build A/B improvement. The earlier Docker sample overlapped audio work and must not be used as a speedup claim.

Final four-question GUI run: median first token **0.807 s**, first sentence **2.869 s**, first visible paint **0.856 s**, completion **10.541 s**, context refresh/prompt stage about **0.010 s**. Paint is recorded only while the overlay is visible and not minimized; subsequent exposure snapshots sometimes show minimization. No comparable pre-change visible-paint measurement was captured in this pass. First sentence is punctuation-based, not independently scored for usefulness.

Final holdout indexing/understanding/retrieval mean about **0.219 ms** with small in-memory fixtures. This excludes model and disk load. Cancellation integration test bounds stalled-header cancellation below one second. DNS/connect can still take up to the connection timeout; warmup has a separate timeout, and server-side job cleanup remains Ollama's responsibility.

## 9. Regression tests

Initial baseline: **102 tests, 7 failures, 1 error**. Some failures were pre-existing assertions tied to outdated personal context. Final migrated suite: **102 passed, 0 failed, 0 skipped, 4.914 s**. The old and new suites are not identical: obsolete profile-specific tests were replaced and architecture regressions added. Final test output contained no ResourceWarning. An early socket-test resource warning was fixed; final socket regression passes. `git diff --check` reports no whitespace errors (Windows LF/CRLF notices only).

Actual integrations:

- Synthetic Whisper baseline: 12 utterances, **4/118 word errors (3.39%)**, silence produced no transcript. Incomplete prompt deferred; acknowledgement rejected. Multiple utterances still split around pauses.
- Hint comparison: **5/118 errors (4.24%)**; no improvement, feature defaults off. Different concurrent load means STT timings are not a controlled speed comparison.
- Real synthetic loopback: one final chunk, **0/11 word errors**, 0.720 s STT, approximately 0.899 s speech-end detection; no device error.
- Microphone opened and captured 1,600 frames; no audio saved or transcribed. This is not a microphone recognition-accuracy test.
- Continuous simulated session: **300 turns in 9.521 s**, 25 injected stale responses with **0 displayed**, 0 callback failures, 150 filler-preservation checks, 0 remaining backend workers, overlay child exited. Forced overload intentionally dropped 74 audio candidates; peak audio queue 8, model queue 1. Injected model/STT failures were 4/13. Private memory grew about 1.75 MiB. Not a long-duration real interview.
- Four real GUI/model requests completed on the final routing path. Live technical rubric run used 17 model calls; comparison and conversation outputs are separately identified above.

## 10. Remaining limitations

The broad reliability objective remains open: model hallucinations and incorrect technical explanations; weak semantic conflict detection; heuristic and uncalibrated intent confidence; ambiguous/ordinal references; imperfect extraction from unstructured notes; no diarization; short technical transcription errors; conservative budgeting can omit useful facts; no proof that server inference has stopped immediately after socket closure. Acknowledged omissions are not equivalent to verified negative facts.

Claim warnings are advisory, may flag paraphrases and do not retroactively prevent unsupported streamed text. Full correctness, answer relevance/completeness and naturalness do not have independent human scores. The 188-case suite is template-heavy; fact-level retrieval metrics and a new untouched independently authored evaluation set remain necessary. Long-session, noisy human speech and multi-monitor manual checks remain outstanding.

## 11. Current configuration

Windows 11 user environment; requested hardware Core Ultra 5 225H, 16 GB RAM, integrated graphics. Models unchanged: Whisper `base.en` CPU/int8; Ollama `qwen3:4b-instruct-2507-q4_K_M`. Whisper beam/best-of 1, no previous-text conditioning. Sample rate 16 kHz, chunks 100 ms, RMS threshold 0.012, speech-end silence 0.9 s, utterances 0.25?45 s, pre-roll 180 ms, previews 1.8 s / 4.5 s window. Complete-question grace 0.2 s, normal finalization 0.7 s plus 1.25 s incomplete wait.

Ollama temperature 0.2, context 3,072, ordinary answer cap 260 (coding 400), top-p 0.82, top-k 20, repeat penalty 1.04, keep-alive 60 minutes. Selected history defaults to one turn; four turns retained. Existing overlay dimensions/preferences preserved. Vocabulary hints default off. Tk backend, optional PySide6 overlay, serialized audio/model workers, request epochs and source-tagged local section retrieval.

## 12. Exact next steps

1. Resolve hallucination risk before treating personal answers as reliable: evaluate conservative evidence-only output or a measured factual verification strategy, including unsupported actions and negative claims.
2. Run a controlled local-model/decoding comparison on new technical rubrics; retain current models until a better practical alternative is demonstrated on this hardware.
3. Obtain independent human review and a newly authored holdout with natural, unfamiliar wording, multi-turn ambiguity and actual fact-level labels. Do not tune further against the exposed 64 cases and call them unseen.
4. Improve explicit context schemas/aliases, temporal conflicts and multi-reference memory without altering the user's facts; add omission-sensitive retrieval tests.
5. Validate long/noisy microphone and loopback conversations, interrupted streaming, connect/warmup cancellation and sustained resource behavior.
6. Repeat cold/warm latency measurements with fixed process load, randomized trials and matched answer lengths; independently score first useful sentence. Keep `enable_context_vocabulary` off unless a representative controlled audio set demonstrates benefit.

---

# Historical audit entries (superseded where inconsistent)

# Performance and reliability audit

## 8 December 2026 capture privacy preference update

Final overlay suite: 35 passed, zero failed/skipped, 4.233 s. Native affinity remains 0x11 for the overlay and toolbar across repeated mouse-mode changes; local visibility remains true.

At the user's explicit follow-up request, capture privacy is now always requested for the overlay and its separate pass-through toolbar. Both mouse modes retain exclusion; removed the privacy checkbox and ignore stale false preferences. Updated saved preference to true. Reapply affinity when switching window flags; verify toolbar affinity when its handle is created. This supersedes the earlier capture-visible pass-through behavior below. The overlay remains visible locally; this is Windows best-effort capture exclusion, not a guarantee of invisibility in every capture application or during every window transition. Main Tk window and Practice review are not protected by this overlay setting. No new bypass technique or inference changes.

Overlay tests: 34/34 passed before adding a dedicated native affinity persistence test; final result recorded below. Native checks verify flags, not every third-party recording path. Restart required for the running app to use these changes. Manual verification with the intended capture application remains necessary.


## 8 December 2026 overlay interaction and startup

Implemented session-only pass-through using Qt WindowTransparentForInput and WindowDoesNotAcceptFocus. A separate owned, topmost toolbar remains interactive with Interactive, Settings, Freeze/resume and Minimize. Main-window Interactive overlay is an independent recovery path. Overlay process restart defaults to Interactive; no saved pass-through lockout. Pass-through forces capture privacy off, checks that reset succeeds before enabling input transparency, and keeps topmost on. Capture privacy is not automatically restored on exit. Capture-affinity implementation unchanged. No assessment setup automation.

Added persisted auto_start preference, default true, independent of current enabled/visible state, with an embedded Settings checkbox. Existing geometry/appearance restoration and Whisper/Ollama background preparation retained. Initial overlay placeholder now Getting ready. Existing loading/error statuses and Ready after service initialization retained. Model keep-alive and Whisper reuse unchanged; no new inference, dependencies or model downloads.

Fresh baseline: 98 tests run, seven failure entries (including four subtest failures) and one error, before changes. Existing tests assume older live context: prepared intro facts, a project name/challenge and empty company notes. Those assumptions do not match current files. Personal context and unrelated question routing were not rewritten to make these tests pass.

Final full suite: 101 tests run in 5.019 s, same seven failure entries and one error, zero skipped. No new failures. Separate overlay suite: 34/34 passed in 3.900 s. Added startup-preference, pass-through recovery/capture visibility/minimize/restore, and Windows native hit-target tests. Native hit test confirms answer-area hit testing selects underlying synthetic window in pass-through and overlay after Interactive. Existing native geometry, focus flags, capture privacy, streaming, shortcuts and settings tests retained. Flag and hit tests do not prove real browser typing/scrolling or every capture application.

Performance: 100 synthetic streamed updates per mode in the same process: median interactive update plus Qt event processing 4.536 ms; pass-through 5.345 ms. Single sequential sample, different growing text lengths, not a controlled before/after implementation benchmark. No inference speedup claimed; no fresh model or audio timing measured. Pass-through adds no model requests.

Modified: overlay_window.py, overlay_bridge.py, app.py, tests/test_overlay.py, README.md, AUDIT_REPORT.md. Reference: https://doc.qt.io/qt-6/qt.html (window input/focus flags).

Remaining/manual: verify clicks, links, text fields, wheel scrolling and keyboard focus in the intended browser; Alt-Tab/topmost behavior; actual screen-sharing capture visibility; mixed-DPI monitor movement; toolbar placement on very small screens. Full regression suite remains non-green due to baseline context-dependent failures; replace those live-context assumptions with stable fixtures in a separate targeted pass. Restart using .\.venv\Scripts\python.exe app.py, wait for Ready, enable Pass-through and verify Interactive recovery before practice.


## 5 December 2026 mock-interview review

Final verification after all code changes: 98 passed, 0 failed, 0 skipped in 4.574 s with ResourceWarning treated as an error.

The reported 64/100, 5/10 technical/resume scores, 7.5 s median spoken gap and 58.2 s initial spoken gap are user-reported outcomes. No aligned recording/transcript/generated-answer trace was supplied. They cannot establish application causation.

Fresh baseline: 96 regression tests passed, 0 failed/skipped, 8.868 s. Targeted local generation reproduced Harbor being confused with a container registry, unsupported first-person attribution on a theory question, and weak verifier advice (requiring reasoning rather than checking outcomes). Environment-versus-agent failure incorrectly routed as behavioral, selecting personal context. These are confirmed app/model failures on synthetic prompts, not a reconstruction of the interview.

Grounding: all eight context files reviewed. CSD, expected 2027, CGPA 7.54 and listed employment dates agree across profile/resume/internships; agreement is not verification. Confirmation requested for current Caudal status, dates and 100+ delivered-task claim. CSE is explicitly described as a broader label, not the official degree. Caudal/Ethara overlap April-May is not inherently a conflict. Contributor/contract roles must not become formal internships. Accepted counts are unknown, not zero. Certifications are conditional; language proficiency is self-reported. Projects/resume say Whisper small.en while current config is base.en: confirmed stale architecture detail. Personal files were left unchanged pending confirmation.

Changes: benchmark theory/hypothetical prompts exclude personal history; failure-analysis and reasoning-evaluation route to benchmark guidance. Technical guidance distinguishes Harbor framework from registry, encourages digests/locked inputs, independent outcomes and negative tests, and qualifies reasoning evidence. Personal benchmark instructions retain their original focus with explicit role/count distinctions. Source checks: https://docs.harborframework.com/ ; https://docs.docker.com/build/building/best-practices/ ; https://arxiv.org/abs/2601.11868 . These are technical references, not evidence of the user's work.

Practice review: optional main-window button, disabled until opened. Keeps the latest final transcript/source/intent, current request question/category/selected system prompt, streamed answer and latest stage timings in RAM. Explicit Copy sends this to the clipboard (OS clipboard history may persist). Close or Clear removes review data. Request IDs reject stale diagnostic prompt events. It is a latest-state diagnostic, not a per-turn recording or a replay of acceptance decisions; transcript classification is not proof a request was accepted. Prepared introductions do not use an LLM prompt. Model/Whisper startup durations and punctuation-based first-sentence timing added. Sentence boundary timing does not certify usefulness, correctness or physical display; final implementation waits for punctuation plus whitespace or completed response, avoiding a period at an intermediate token end.

Generation review: eight fixed questions before and after, one trial each, plus two corrective retests. Harbor confusion corrected; Docker answer became specific about digests and fixed inputs. Verifier answer improved outcome checking but still overstated guarantees. Candidate reasoning answer wrongly said matching output proves valid reasoning; added explicit caveat and retested: now mentions held-out cases, perturbations and human review, but remains simplistic. Candidate acceptance answer invented zero fully passing tasks/formal internship; restricted technical guidance to theory and added role/count rules. Retest says count unknown, but mixes Dynamo delivered counts with Thanos early validation: residual cross-role ambiguity remains. Degree and Ethara dates matched the files, not independent confirmation. No numerical quality score or universal accuracy claim.

Timing examples (before -> initial candidate; seconds, first token / first punctuation sentence / full response): Harbor 17.517 / 19.695 / 25.173 -> 3.868 / 6.164 / 11.292; Docker 3.653 / 7.110 / 12.115 -> 0.354 / 2.143 / 6.691. Baseline Harbor load was 9.891 s with 7.444 s prompt evaluation; candidate load 0.006 s. Cache/load and prompt differences confound comparisons: no speedup percentage or causal inference. Final corrective reasoning retest 1.274 / 2.546 / 7.104; acceptance-count retest 5.982 / 7.129 / 10.816. These sentence figures used an earlier punctuation heuristic; final boundary refinement is unit-tested but not re-benchmarked.

Separate real Tk/Qt/Ollama five-question run: median first token 1.102 s, first nonempty paint dispatch 1.182 s, complete answer 7.985 s. Ranges: 0.360-6.447, 0.387-6.497, 7.069-13.403 s respectively. Project prompt processing alone 6.344 s; Python selection <1 ms. Numerical metrics only saved to test-artifacts/dec5-visible.json. No physical-pixel or first-useful-sentence display measurement. Fresh speech-end-to-answer timing and CPU/RAM comparison remain unmeasured. Existing 0.9 s silence and 0.2 s complete-question grace unchanged.

Controlled delayed localhost HTTP check: cancel at 0.05 s, return at 1.009 s, late answer discarded. Serial request transport unchanged: stale content is protected, but stalled old work can delay newer work until data/read timeout. No unsafe competing inference workers introduced. Interruptible transport remains unresolved.

Final tests include diagnostic opt-in/clear, theory/personal separation and sentence metric ordering, alongside existing check-in, acknowledgement, follow-up, pause, Freeze, stale response, overlay, Follow and capture-affinity coverage. No fresh real-microphone/loopback or long wall-clock soak. Full suite passed 98/98 with ResourceWarnings treated as errors before the final sentence-boundary refinement; final rerun recorded below.

Files: app.py, prompting.py, ollama_client.py, tests/practice_lab.py (new), tests/performance_lab.py, tests/test_interview_logic.py, tests/test_reliability.py, tests/test_overlay.py, AUDIT_REPORT.md. No dependencies, models, capture-affinity or overlay presentation changes. Current model qwen3:4b-instruct-2507-q4_K_M, temperature 0.2, context 3072, normal answer limit 260; Whisper base.en CPU/int8, English, 16 kHz, 100 ms chunks. Next: confirm personal facts; use practice review during an authorized mock; align transcript/decision/prompt/output with spoken response; resolve cross-role retrieval; test an interruptible transport against delayed servers; repeat controlled cold/warm trials and real audio.


## 3 December 2026 targeted update

Fresh baseline: 93 tests passed (7.331 s). Final: 96 passed, zero failed/skipped (4.365 s). Native Qt tests now cover stationary streaming and optional following; app tests cover candidate bounds and answer protection. Existing preferences, geometry, controls and capture-affinity tests still pass.

Implemented: new 820 x 540 default preserving saved sizes; stationary reading by default; session-only Follow checkbox; accepted questions protected from audio previews; local audio intent filtering; deduplicated candidates bounded to eight with Next/Dismiss. Frozen queues share the bound. Oldest candidates are dropped when full. Typed input remains explicit. Model, prompts, audio thresholds and personal context are unchanged.

Structural evaluation after corrections: 82/82 genuine questions accepted, 5/5 fragments deferred. Of 16 rejection fixtures, 11 classify as acknowledgements, two as background, one as check-in, one uncertain and one incomplete. None automatically generates, but some are held rather than discarded. These are tuned fixtures, not real-audio accuracy. New explicit tests include 11 genuine questions, six check-ins, six acknowledgements, two background statements and one fragment. Gate cost averaged 0.077 ms across 10,300 classifications before the final small command-pattern correction.

Five real Ollama/Qt requests: first-token median 2.440 s (0.313–4.491), first paint median 2.485 s (0.365–4.516), complete median 8.117 s (6.022–12.348). The existing unseen mode runs five prompts once regardless of --runs. Concurrent stress and uncontrolled caches mean these are not a causal before/after comparison. No inference speedup claimed. First useful sentence was not measured. Metrics are in test-artifacts/december-performance.json.

Accelerated mocked stress: 1,800 steps in 48.715 s; 5.922 CPU seconds; 150 stale injections with zero stale displays; zero callback failures; 900 filler checks; five overlay restarts. Intentional overload dropped 469 audio chunks with notifications. Final queues empty, children exited, zero remaining backend workers. Private memory 475.70 to 476.77 MiB. Heartbeat median 21.11 ms, p90 22.51 ms, maximum 584.59 ms including restart handling. This is not a real long-session soak. Metrics are in test-artifacts/december-stress.json.

Controlled delayed HTTP server: cancellation after 0.05 s returned after 1.018 s and discarded the answer. Transport remains unchanged; stalled requests still wait for data/read timeout. No competing inference workers were added.

Full requested validation remains unfinished: first-useful-sentence timing, matched repeated inference trials, real microphone/loopback accuracy, vocabulary investigation, 30–60 minute wall-clock soak, manual reading during font/window resizing, mixed-DPI screens, separate live preview area and persisted Follow preference. Broad grammatical rules can misclassify unfamiliar speech. No speaker identification or improved Whisper accuracy is claimed.

Changed: app.py, question_processing.py, overlay_bridge.py, overlay_window.py, tests/test_overlay.py, tests/test_reliability.py, README.md and AUDIT_REPORT.md. Historical results below remain historical.

Reviewed 6 November 2026. **Readiness: Functional but needs testing.**

The application remains local and uses the existing Whisper and Ollama models. The retained speed improvement prepares the existing answer instructions during startup, reducing the wait after Ready. It moves work earlier; it does not make the model itself faster. A shorter-prompt experiment was rejected after an answer-quality regression.

## Architecture and scope

Tkinter owns capture, transcription, context, history and request queues. Faster-whisper runs on CPU/int8; Ollama streams answers over loopback HTTP. PySide6 runs in a separate child process over parent-owned pipes. Request IDs and audio/manual epochs reject stale work. UI updates remain on the respective GUI threads.

The existing overlay, Settings, shortcuts, topmost behavior, preferences, Freeze/Next, history and capture-affinity implementation were preserved. Model, temperature, context size and answer-token limits are unchanged. No dependencies or models were installed. Personal context files were not rewritten.

## Conditions and baseline

Machine checked again: Windows 11 Home Single Language 10.0.26200; Python 3.13.14; PySide6 6.12.0; Intel Core Ultra 5 225H, 14 logical processors, about 15.44 GiB usable RAM. Existing models: base.en and qwen3:4b-instruct-2507-q4_K_M. Ollama context 3072, temperature 0.2, answer limit 260; coding requests retain their existing larger allowance.

The unmodified suite passed **83/83** before changes. The first unmodified benchmark produced 11 completed trials: three cold, repeated-warm and project trials, and two internship trials. It then timed out waiting for an overlay paint event even though inference had finished. A second diagnostic run also encountered minimize actions. These were measurement failures, not evidence of an inference timeout. The probe was corrected to record unavailable paint timing instead of waiting indefinitely.

After the user authorized continuing with the test window open, repeated controls and final GUI trials completed with a visible, non-minimized overlay. A source-encoding discrepancy in one diagnostic prompt snapshot was corrected; that diagnostic run is excluded from the comparison below. The original prompt strings were then checked for exact equality after restoration.

Cold means the configured model was explicitly unloaded, not a reboot or cold filesystem cache. Desktop load and filesystem caching were not controlled. Samples are small; no statistical significance or guaranteed latency is claimed. P90 is omitted for groups with fewer than ten samples.

## Performance before and after

The final answer instructions are identical to the original instructions. Only startup preparation changes in this comparison. The GUI check uses real Tk workers, Ollama streaming, private IPC and an instrumented Qt child. Whisper initialization is excluded from this typed-question check.

Each number below is **median [minimum–maximum]**, in seconds; two trials per condition.

| First technical answer after Ready | Previous model-only preparation | Retained instruction preparation |
| --- | ---: | ---: |
| First token | 2.317 [2.312–2.322] | 0.271 [0.254–0.288] |
| First visible-text paint dispatch | 2.377 [2.362–2.391] | 0.315 [0.272–0.359] |
| Complete answer at the main UI | 9.679 [9.578–9.780] | 7.720 [7.523–7.916] |

“Visible” means the first paint dispatch containing nonempty new answer text in the non-minimized overlay. It is not a measurement of physical monitor presentation or time to a complete useful sentence. Network first-token timing and visible-text timing are measured separately. The UI polling intervals were not changed.

A separate paired API check measured the startup tradeoff, again two trials per condition:

| Measurement | Before median [min–max] | After median [min–max] |
| --- | ---: | ---: |
| Ollama preparation | 4.249 [3.699–4.800] s | 5.915 [5.624–6.206] s |
| First token after preparation | 2.356 [2.354–2.358] s | 0.305 [0.281–0.329] s |
| Complete request after preparation | 9.174 [8.830–9.518] s | 7.478 [7.451–7.504] s |
| Preparation plus complete request | 13.423 [13.217–13.630] s | 13.393 [13.129–13.658] s |
| Ollama process-tree CPU time | 71.45 CPU-seconds | 73.85 CPU-seconds |
| Ollama process-tree working set | 2948.45 MiB | 2945.02 MiB |
| Ollama private committed memory | 3143.55 MiB | 3140.93 MiB |

The practical benefit is about two seconds less waiting after Ready, with roughly 1.7 seconds more preparation. Total preparation-plus-answer time was effectively unchanged. These memory snapshots show no meaningful extra residency cost; they are not peak-memory measurements. CPU counters include llama-server, the server and tray process. Private committed memory is not all resident RAM.

### Cold and varied-prompt reference

A repeat control using the restored original instructions ran three trials per scenario. These are current reference measurements, not speed improvements attributed to the final patch.

| Scenario | First token median [min–max] | First paint median [min–max] | Complete median [min–max] |
| --- | ---: | ---: | ---: |
| Cold model, preparation bypassed | 6.626 [6.365–7.252] s | 6.637 [6.421–7.337] s | 13.886 [13.549–14.513] s |
| Identical warm question | 0.120 [0.118–0.131] s | 0.193 [0.166–0.212] s | 7.409 [6.661–7.518] s |
| New project prompt | 5.245 [4.355–5.268] s | 5.266 [4.391–5.340] s | 12.002 [11.884–12.299] s |
| New internship prompt | 3.495 [3.395–3.609] s | 3.561 [3.467–3.663] s | 8.850 [8.657–9.045] s |

Cold load time was 3.661–4.937 seconds in that control; cold prompt evaluation was 2.288–2.671 seconds. Project prompt evaluation reached 5.205 seconds. Context selection and prompt construction together took 0.12–0.47 milliseconds. Model loading, prompt evaluation and decoding dominate; Python retrieval is not a useful optimization target here.

Five additional questions, excluded from prompt optimization, covered transaction isolation, C++ overloading/overriding, product collection, an internship learning question and binary-search complexity. With the restored instructions, first-token median was 0.309 seconds [0.246–1.614], first-paint median 0.374 [0.291–1.654], and complete-answer median 6.131 [5.372–7.583]. These are different questions, but they can reuse context-prefix caches from earlier work. They are not cold or cache-free measurements.

The original 60-minute keep-alive remains. Preparation now uses the same system instructions as normal technical answers, allowing observed prefix reuse without changing selected facts or retaining generated answers. API timing-field and keep-alive meanings are documented in [Ollama chat](https://docs.ollama.com/api/chat) and the [Ollama FAQ](https://docs.ollama.com/faq).

## Question-understanding evaluation

The committed fixture contains **103 cases, 102 distinct prompts and 81 distinct genuine interview questions**. It includes direct/natural wording, profile, projects, internships, Python, C++, OOP, DSA, SQL, benchmark work, behavioral questions, fragments, long questions, repeated/contextual variants, acknowledgements and background statements.

Expected labels and factual markers come from current context files. The evaluator checks the final-audio acceptance/deferral rule, topic, expected context blocks, exclusions and follow-up anchors. These are objective structural checks, not generated-answer quality scores. Typed input deliberately remains an explicit submission path.

| Evaluation stage | Acceptance/deferral | Topic | Context checks | Follow-ups |
| --- | ---: | ---: | ---: | ---: |
| Development baseline, before changes | 35/41 | 30/31 | 31/31 | 5/5 |
| Development after initial fixes | 39/41 | 31/31 | 31/31 | 5/5 |
| First held-out split, first pass | 38/42 | 32/34 | 33/34 | 4/5 |
| New final split, first pass | 20/20 | 16/17 | 16/17 | 2/2 |
| All cases after documented corrections | 99/103 | 81/82 | 82/82 | 12/12 |

The first holdout exposed two completion regressions and a tech-stack follow-up error. Those were corrected, and a separate 20-case final split was added. Its first pass exposed a conversational college-question routing miss; this was also corrected and covered by a regression test. The all-cases row includes those post-evaluation corrections and **is not an untouched generalization score**. The first-pass results remain recorded above.

All 12 acknowledgement cases were rejected. All four background statements failed the desired rejection rule: three were accepted and one deferred. This pipeline cannot reliably identify the speaker or distinguish all unrelated speech. One remaining label mismatch classifies a heap/stack comparison as coding rather than technical; it still excludes personal context. Context checks passing does not prove every generated answer is relevant or factual.

## Generated-answer review and rejected optimization

Rubric used for each reviewed answer:

- Relevance: answer the actual request and keep the correct subject.
- Personal factual support: each personal claim must be supported by the selected notes; plausible implementation details are marked uncertain.
- Technical correctness: definitions, prerequisites, caveats and complexity must be accurate.
- Completeness: cover the requested parts, state material assumptions and finish without token-limit termination.
- Naturalness: concise spoken wording, without unnecessary proof or filler.

This was **agent review against the supplied notes and technical knowledge, not independent human review**. Expected keywords alone were never treated as proof of correctness.

The shorter-prompt experiment reduced some latencies, but one version lengthened project answers to about 88 words and made them slower. A later revision omitted the virtual-function requirement in a C++ overriding answer. The original-prompt comparison included it. **All experimental answer-style changes were therefore reverted**, and the restored instructions were checked byte-for-byte against the captured baseline strings.

For the five final-instruction review questions, all five stayed relevant and completed without token-limit termination. Both personal responses stayed on the requested experience. The product-collection answer inferred that retailer data was fetched through REST APIs; the notes establish APIs in the stack, not necessarily that exact acquisition method, so that detail remains uncertain. The internship-learning answer was supported. C++ and binary-search answers were usable, but their scope still needs qualification: overloading is not restricted to class members, and O(1) binary-search space describes the iterative version. Transaction-isolation explanations need isolation-level qualifications for advanced use.

Technical certainty and personal factual consistency are therefore **partial validation**, not 100% accuracy. The model can still overgeneralize or invent a plausible detail. No automatic fact-checker or larger model was added. The final change does not rely on shortening answers or lowering token limits.

## Speech and audio

Twelve synthetic clips used the installed Windows speech synthesizer, existing cached base.en, CPU/int8 and a deterministic noise seed. They cover clear/fast/slow speech, short and long questions, repetition, fragments, acknowledgements, technical terms, a 550 ms inserted pause, and approximately 10 dB additive noise. Audio and recognized text stayed in RAM; no temporary audio files were created.

| Check | Result |
| --- | --- |
| Transcription WER | 4 edits / 118 reference words = **3.39%**, before and after |
| Exact normalized transcripts | 9/12 clips |
| Final transcription time | Median 0.451 s; min 0.404; max 0.509; fixture-set P90 0.502 |
| Earlier synthetic timing | Approximately 0.55–0.79 s; no STT speedup is claimed because the transcriber was unchanged and machine load differed |
| Model initialization | 0.528 s in the final synthetic run |
| Silence | Empty transcript and zero captured utterances in the synthetic check |
| Synthetic speech-end delay | 0.9 s for each detected end |
| Completion grace | Complete requests now use up to 0.2 s; fragments stay pending after the grace period |
| Real default microphone | 32,000 finite, nonzero samples; no speech-accuracy claim |
| Real speaker → loopback → segmentation → STT | One synthetic question; one 3.7 s captured chunk; all 11 words correct; STT 0.461 s; speech-end 0.925 s |

WER uses lowercase word tokens and edit distance. C plus plus becoming C++ accounts for two token edits without a semantic error. SQL became “equal” in the short clip, a genuine meaning-changing error; another SQL pronunciation became “sequel.” These cases remain visible limitations, rather than being silently rewritten by a risky text substitution.

The pause and long clips sometimes produced more than one capture segment. Segment merging/completion is regression-tested, but that does not prove all multi-part conversational questions remain intact.

The real loopback check emitted **one SoundCard data-discontinuity warning**, although transcription was correct. No capture exception occurred. It is a device-path warning to investigate in longer sessions, not evidence of flawless audio. A complete live spoken interview through automatic answering is still untested.

## Reliability and resource measurements

The final accelerated run used real Tk/Qt, queues, timers, worker threads and IPC, with controlled model/STT mocks. It executed **1,800 activity steps in 46.925 seconds**. At one scripted activity per second, that is a nominal 30-minute activity schedule compressed in time. It is **not a 30-minute elapsed soak test**.

| Observation | Result |
| --- | --- |
| Mock model calls / simulated connection failures | 784 / 25 |
| Mock STT calls / simulated transcription failures | 1,313 / 77 |
| Stale tokens injected / displayed | 150 / **0** |
| Acknowledgements preserving active request | **900/900** |
| Overlay restarts / reported minimizes | 5 / 61; restore and hide/show activity included |
| Maximum audio / question / event / held queues | 8 / 4 / 46 / 2 |
| Deliberately overloaded audio | 487 chunks dropped from 1,800 submitted; the eight-item cap held |
| Overload-alert observations | 516 activity checkpoints; these are observations, not distinct drops |
| Queues after final reset/drain | All zero |
| Callback failures / unexpected crashes | **0 / 0** |
| Backend private memory | 476.164 → 477.285 MiB, +1.121 MiB; plateaued after initial allocation |
| Backend working set | 76.207 → 76.098 MiB |
| Backend CPU | 3.703 CPU-seconds; approximately 0.56% of the whole 14-thread machine over this run |
| UI heartbeat | Median 21.061 ms, P90 22.327 ms, maximum 569.975 ms |
| Overlay children / idle backend workers after exit | Children exited; **0** remaining workers |

The maximum UI pause includes explicit synchronous overlay shutdown/restart. Ordinary responsiveness was much better, but the approximately half-second restart pause remains. Memory measurements cover the backend process, not the entire desktop or model process tree.

The baseline 180-step check left two idle backend workers waiting after closure. The final workers use bounded queue waits and exit when the app closes. Five additional independent application launches, each with 36 activity steps, completed with no callback failure or stale display, empty final queues, closed overlay children and zero remaining backend workers.

A local controlled HTTP server also confirmed the existing cancellation limit: cancellation requested after 0.05 seconds returned only when delayed data arrived at 1.009 seconds. Request IDs prevented stale output. The implementation still cannot interrupt a read that has received no new data; a stalled request can occupy the worker until data arrives or the read timeout expires. This remains open.

## Regression tests and preserved features

Final requested command:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

**93 executed, 93 passed, 0 failed, 0 skipped**, in 3.357 seconds. The final strict run with ResourceWarning promoted to an error also passed all 93 in 4.384 seconds. No warnings were observed in those suite runs. The separate loopback test's one SoundCard warning is reported above.

The suite count excludes the 103 evaluation cases, live-model trials, synthetic audio fixtures and stress steps. Evaluation failures are not hidden inside the passing regression count.

| Area | Verification / boundary |
| --- | --- |
| Context, history, topic switches, acknowledgements | Existing regressions plus new conversational-profile, fragment and stack-follow-up tests |
| Real streaming and first display | Native child-process benchmark with local Ollama; temporary paint probe only |
| Freeze, held questions, Clear, duplicate/stale requests | Regression tests and accelerated activity |
| Settings, preferences, compact mode, shortcuts | Existing native/Qt regressions retained; real physical keystroke/gesture checks still limited |
| Topmost, focus, minimize/restore, restart/exit | Native tests and stress activity; mixed-DPI hardware testing remains manual |
| Optional capture privacy | Fresh OFF/ON/OFF capture smoke passed for answer and embedded Settings using QScreen.grabWindow(0) |
| Model/STT failure recovery | Controlled mocks, real delayed-server check and repeated lifecycle checks |

Capture privacy remains optional and disabled by default. It covers only the overlay, including embedded Settings. The separate main window is outside it. A pass on this capture path does not certify other recorders; see [Microsoft display-affinity limitations](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-setwindowdisplayaffinity) and the checklist in OVERLAY.md.

## Retained changes

- Prime the existing answer instructions during normal model warmup. Keep serialization, 60-minute residency, token limits and all selected facts.
- Hold incomplete audio questions instead of generating an answer from a fragment. Recognize short complete requests and complete preposition-ending questions correctly; apply the short completion grace to complete requests.
- Route conversational education questions and ambiguous project tech-stack follow-ups correctly; recognize common strength/weakness wording.
- Let idle transcription and answer workers exit after closure.
- Keep missed-audio warnings visible briefly despite subsequent status events, and expose a cumulative drop count in Timing details.
- Add focused evaluation, audio, GUI-performance and reliability utilities plus ten regression tests. Update this report and README.

Modified source/docs: app.py, ollama_client.py, prompting.py, question_processing.py, README.md, AUDIT_REPORT.md.
Added tests/tools: tests/evaluation_cases.py, tests/performance_lab.py, tests/audio_lab.py, tests/reliability_lab.py, tests/test_reliability.py.

The earlier audit's configuration validation, stale-audio invalidation, bounded audio queue and native-window fixes remain. No capture-affinity implementation, dependency, model configuration or personal context file was changed in this round.

## Storage and reproducibility

Normal operation still does not automatically save audio, transcripts, answers or conversation history. Preferences are whitelisted and written to config.json. Timing/error/drop details remain in memory. Copy is explicit and follows Windows clipboard settings. OS paging, crash dumps and Ollama's own service logging are outside this app's control.

Optional lab output files contain numeric metrics, case IDs and expected/actual labels, never generated answers or recordings. The optional review flag prints explicitly requested test responses for review without including them in saved JSON. Synthetic rendering previews remain in ignored test-artifacts/.

Representative commands:

```powershell
.\.venv\Scripts\python.exe tests/performance_lab.py --understanding all
.\.venv\Scripts\python.exe tests/performance_lab.py --warmup-check --runs 2
.\.venv\Scripts\python.exe tests/performance_lab.py --startup-before --runs 2
.\.venv\Scripts\python.exe tests/performance_lab.py --primed --runs 2
.\.venv\Scripts\python.exe tests/performance_lab.py --runs 3
.\.venv\Scripts\python.exe tests/audio_lab.py
.\.venv\Scripts\python.exe tests/audio_lab.py --loopback
.\.venv\Scripts\python.exe -W error::ResourceWarning tests/reliability_lab.py --turns 1800
```

The cold/performance checks deliberately unload the configured model and briefly show synthetic/test overlay content. Keep the test window visible for paint timing. The loopback option plays synthetic speech through the default speaker. The original-style snapshot and numeric experimental results are retained under ignored test-artifacts/ for auditability; rejected prompt results are not claimed as final performance.

## Remaining issues and priorities

| Severity | Confirmed issue or testing gap | Next step |
| --- | --- | --- |
| High | Short technical terms can be misrecognized; SQL became “equal.” Background statements are not reliably rejected. | Check the displayed question; collect a consented real-audio evaluation set before changing recognition bias or adding semantic filtering. |
| High | Generated answers can omit qualifications or infer unsupported personal implementation details. | Human-review a larger factual/technical set. No universal accuracy claim is justified. |
| Medium | A stalled HTTP read delays cancellation and the next request. | Design and test interruptible transport without creating overlapping orphan inference jobs. |
| Medium | Synchronous overlay restart produced a roughly 0.57 s UI pause. | Consider asynchronous shutdown only if this disrupts actual use. |
| Medium | One loopback data-discontinuity warning; long elapsed sessions, device changes and real conversational end-to-end latency remain untested. | Run a 30–60 minute real session and monitor device warnings, missed questions and memory. |
| Low | One coding-versus-theory label mismatch for heap/stack; supplied assistant-project notes still mention older technologies. | Review taxonomy and reconcile the user-maintained project narrative. |
| Untested | Other recorders, mixed-DPI monitors, physical monitor removal and exclusive fullscreen behavior. | Follow the manual checklist in OVERLAY.md. |

Held questions and generic event queues are not hard-capped for arbitrary-length sessions. Simultaneous app instances can still overwrite preferences. The obsolete .overlay-test-deps folder remains unused from the earlier audit; no new deletion attempt was made.

The evidence supports continued local practice and permitted-assistance testing. First-answer waiting after Ready is lower without retaining the prompt-quality regression. Real conversational reliability and independent answer review are still needed before calling the application stable for broad everyday use.
