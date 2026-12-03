# Performance and reliability audit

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
