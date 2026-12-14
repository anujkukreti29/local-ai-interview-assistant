# Local Interview Assistant

A local Windows assistant for interview practice and situations where AI assistance is permitted. It transcribes microphone or system audio with faster-whisper and streams answers from your installed Ollama model. Tkinter provides the main controls; an optional PySide6 overlay shows the live question and answer.

## Start

Start Ollama, then run:

```powershell
.\.venv\Scripts\python.exe app.py
```

Keep your existing models and `context/` files. The configured model is read from `config.json`. No new model is required.

This installation was checked with Windows 11, Python 3.13 and PySide6 6.12. For a fresh Python environment, `install.ps1` installs `requirements.txt`; it does not download Ollama models. Check `ollama list` for the model named in `config.json`. Whisper may download its configured model on first use if it is not cached.

If PySide6 is missing, install only the optional overlay dependency:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-overlay.txt
```

## Overlay interaction and startup

The overlay opens at startup by default. Turn off **Open overlay at startup** in Settings to opt out; hiding it during a session does not change that preference. Whisper and Ollama prepare in the background. Wait for **Ready** before a practice session.

Choose **Pass-through** to click and scroll in the application beneath the question, answer and background. A separate toolbar stays interactive: choose **Interactive** to move or resize, **Settings** to configure, **Freeze / resume**, or **Minimize**. The main window also has **Interactive overlay** as a recovery action. Each new overlay process starts Interactive.

Capture privacy is automatically requested for the overlay and pass-through toolbar in both mouse modes. There is no privacy toggle. Pass-through changes mouse interaction and keeps always-on-top on; it does not disable privacy. Windows capture exclusion is best-effort, not guaranteed across all capture tools. Follow assessment and screen-sharing requirements. The existing adjustable opacity, stationary streaming and Follow option remain available in Interactive mode.

## Use

Choose **System audio** or **Microphone**, then **Start listening**. You can also type a question and choose **Answer typed question**. **Reload context** rereads your profile files and resets the conversation.

New installations use an 820 by 540 overlay; existing saved sizes are preserved. Streaming stays in place by default. Enable **Follow new text** to follow only while already at the bottom. Scrolling upward pauses following. This toggle lasts for the overlay session.

Click **Show / restore overlay**. Drag its title to move it and use the bottom-right grip to resize. The minimize button keeps the backend running; restore from the taskbar or the main app. Closing the overlay leaves the main app running.

- **Question** shows partial transcription, then the accepted question. Collapse it with the minus beside QUESTION; expand it with Show question or Settings.
- **Freeze** holds both question and answer. Active generation can finish in memory. New genuine questions are held; acknowledgements are ignored. Unfreeze answers the first held question. **Next** accepts one held question and leaves Freeze.
- **Copy** copies the visible answer and briefly shows **Copied**. **Clear** clears the current question, answer, held questions, and session history; it keeps profile files and preferences.
- **A- / A+** adjust answer text size. **Settings** stays inside the overlay and includes opacity, size, topmost, question visibility, and compact mode. In compact mode, open Settings to access the full controls.

Audio check-ins and uncertain candidates are held for manual review with **Next** or **Dismiss**. The queue holds at most eight candidates; the oldest is dropped when full. Uncertain typed questions are also held for review; Next confirms a held candidate. These text checks do not identify speakers.

Only finalized questions start generation. Casual acknowledgements do not replace the answer. Final questions are still transcribed while answers stream; rolling previews pause during generation to reduce CPU contention.

Hover over a control for a short hint in the footer. With the overlay active, **Ctrl+Shift+C** copies the answer, **Ctrl++ / Ctrl+-** changes text size, and **Esc** closes Settings. Normal **Ctrl+C** still copies selected text. Position, size, opacity, font size and other overlay preferences are remembered. The main window and overlay have separate always-on-top controls.

## Context and conversation

The app discovers UTF-8 `.txt` and `.md` files recursively under `context/`. It rereads them before each model request and fingerprints their contents; edits, additions and deletions therefore apply to the next answer. Reload context also clears conversation references. Original files are never rewritten.

Use explicit section headings such as `PROJECT: Name`, `EMPLOYER: Name`, `INTERNSHIP: Name` and `COMPANY: Name`, with blank lines between sections. Use labeled facts such as `Tools:`, `Result:` and `Dates:`. Profile and resume files share the candidate identity. Prose and bullets are retained as source sections; explicit headings make entity boundaries more reliable. Two genuinely different entities should have distinct names.

Retrieval selects sections within an entity rather than entire files. Duplicate sections are detected, and different values for the same entity and labeled field are flagged as unresolved conflicts. Newer files do not automatically win. This is conservative field comparison, not full semantic contradiction detection. Each fact retains a source path and paragraph line. Large paragraphs split at sentence boundaries. An approximate English token estimate reserves response space and removes whole sections; Practice review lists omissions. This is not an exact tokenizer bound, and omitted facts are not evidence that something never happened.

Personal experience, theory and hypothetical questions take different routes. Demonstrations produce a practice action cue; nothing is executed. Acknowledgements preserve the answer. Incomplete questions wait and uncertain questions remain reviewable. Four recent turns stay in RAM with active entity, files, tools and task metadata. Explicit topic changes reset retrieved context. Reference resolution is heuristic: ambiguous multi-turn references can still fail.

The latest pending model request replaces older pending requests. One answer worker and one client lock serialize generation. Cancellation shuts down the active HTTP socket, including while waiting for headers or a stalled body. No detached inference worker is created. Ollama still controls server-side cancellation; connection establishment and warmup have separate timeout limits.

Open **Practice review** before reproducing a problem. It displays raw transcript, reconstructed question, routing reason/confidence, topic/reference, selected sources, conflicts, complete prompt, answer and timings. Confidence is a heuristic, not a calibrated probability. Warnings can detect some unsupported personal numbers, actions, result claims and assistant-role language; they do not prove factual correctness. Closing review clears it.

Personal practice answers use one grounded prose request. The application buffers personal text for cancellation and advisory review, and qualifies some unsupported categorical denials before display. These checks do not verify every claim: positive implementation details can still be invented. Unknown personal details should remain qualified, while supported portions and clearly hypothetical approaches remain useful. Technical answers use model knowledge and continue to stream.

Practice review records `grounding_mode`, `validation_mode`, `qualified_denials`, claim warnings, and `technical_sources` when applicable. Personal first-response timing includes buffering; `model_first_token_seconds` records the earlier model token. There is no separate selection inference call. Unresolved references request clarification without inference. Legacy fact-ID renderer tests do not establish semantic validation of the current prose route.

`technical_knowledge.json` contains a small set of original factual reference notes with source links, separate from personal context. The application retrieves up to two matching notes within a byte budget, fully offline. These cover common programming, database, OS, networking, tooling, ML, testing and design concepts; they are neither a comprehensive textbook nor an accuracy guarantee. Whole notes are dropped when the prompt budget is tight. Add reviewed factual notes with distinct topic terms and sources rather than prepared interview answers. See the latest `AUDIT_REPORT.md` for measured benefits and remaining errors.

Context-derived Whisper vocabulary hints are implemented but disabled by default: a synthetic comparison increased word error rate. To experiment deliberately, set `enable_context_vocabulary` to `true` in `config.json`. The app does not rewrite recognized words with fuzzy matching. The existing `base.en` model and audio timing are retained.

## Troubleshooting

- **Connection or answer issue:** open **Timing details** or **Practice review** for the actual exception and failing stage. Audio, transcription, context and display errors are labeled separately. If the local API failed, check Ollama and choose **Retry services**, then retry the question. This reuses the loaded Whisper model.
- **Audio error:** stop listening, check the selected Windows audio device, then start again. System audio uses the default speaker's loopback device.
- **Overlay stopped:** click **Show / restore overlay**. If PySide6 is missing, install the optional dependency above. The backend continues running.
- **Wrong answer:** check the detected question and your context files first. Answers can still be inaccurate; verify important facts.
- **Slow response:** open **Timing details** in the main app. It shows the latest measured duration for each stage, in memory only. Cold model loading and CPU generation are often slower than UI updates.
- **Invalid settings:** correct the field or JSON line named in the startup message. The app does not overwrite a broken configuration.
- **Missed question:** under sustained audio overload, the app asks you to repeat or type the question. Check the detected text and use longer silence/completion waits if natural pauses split questions.

Capture now requests a 500 ms WASAPI buffer while still reading 100 ms chunks. This provides scheduling headroom without waiting for the entire buffer before reading. Native discontinuities are counted rather than hidden; damaged utterances are withheld and the app asks you to repeat or type them. **Timing details** and **Practice review** show received frames, discontinuities and withheld utterances. The audio settings remain configurable. Complete questions and short complete requests use up to 0.2 seconds of grace after transcription. An incomplete fragment waits for more speech instead of starting an answer; you can Clear it or type the complete question. Speech-end silence stays at 0.9 seconds. Increase completion waits if natural pauses split questions. Token and model-context budgets are unchanged. Startup also prepares the shared answer instructions; wait for Ready before testing first-answer speed.

## Privacy

Audio, questions, transcripts, answers, and conversation history are not automatically saved. UI preferences are saved in `config.json`. Timing and error details stay in memory. Question and selected context text go only to your local Ollama service. Copying is explicit; clipboard history or sync is controlled by your Windows settings. OS paging/crash dumps and third-party service logs are outside the app's control.

**Capture privacy is automatically enabled for the overlay.** It applies Windows display affinity to the overlay, including its embedded Settings panel. It does not protect the separate Tkinter main window. Exclusion is best-effort and varies by capture application; it is not security, DRM, or a way to bypass monitoring or proctoring. Topmost does not override secure desktops, system prompts, other topmost windows, or exclusive full-screen applications.

Microphone mode cannot distinguish interviewer speech from your own voice. Real conversations, noisy audio, mixed-DPI monitors and long sessions need further testing. Local-model answers can oversimplify technical details or invent facts. Keeping the model loaded reduces waiting but uses several GB of RAM.

See [OVERLAY.md](OVERLAY.md) for the manual recording checklist and [AUDIT_REPORT.md](AUDIT_REPORT.md) for current results and remaining work.

## Tests

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

The suite uses synthetic text and mocked services, plus native Windows/Qt checks. Qt checks briefly open test windows and save synthetic layout previews in ignored `test-artifacts/`; they skip if Qt is unavailable. Optional local checks:

```powershell
.\.venv\Scripts\python.exe tests/benchmark_pipeline.py --runs 2
.\.venv\Scripts\python.exe tests/capture_smoke.py
```

The benchmark uses the installed Ollama model and prints timings only. The Windows capture check uses synthetic windows and saves no screen captures. Neither command downloads a model.

For the larger evaluation and reliability checks:

```powershell
.\.venv\Scripts\python.exe tests/architecture_eval.py --split development
.\.venv\Scripts\python.exe tests/architecture_eval.py --split holdout
.\.venv\Scripts\python.exe tests/architecture_model_lab.py
.\.venv\Scripts\python.exe tests/architecture_model_lab.py --suite domains
.\.venv\Scripts\python.exe tests/architecture_model_lab.py --suite conversation
.\.venv\Scripts\python.exe tests/performance_lab.py --runs 3
.\.venv\Scripts\python.exe tests/audio_lab.py
.\.venv\Scripts\python.exe tests/reliability_lab.py --turns 1800
```

The performance lab unloads the configured model between cold trials and opens a test overlay. Leave it visible for paint timing. The audio lab synthesizes speech in memory using Windows and the existing Whisper cache. Add `--loopback` to play one synthetic question through the default speaker and capture it locally. The reliability lab uses real windows/workers with simulated inference; its accelerated turns are not a 30-minute real session. Optional `--output` files contain metrics only. See the audit for scoring rules and known failures.

The architecture suite contains 188 synthetic routing/retrieval cases (124 development, 64 held out on first evaluation), plus 17 technical answer rubrics in `tests/architecture_answer_cases.json`. Template-related holdouts are not independent human validation. The older understanding fixtures are historical and use obsolete category/prompt contracts. The model lab prints fictional examples only; optional baseline comparison requires a supplied pre-change `prompting.py` snapshot. See the current audit for model failures, not just routing scores.

Critical regression checks use real local services: `tests/critical_live_lab.py` (or `--audio-only`) opens the application and plays synthetic speech through the default speakers for microphone and loopback checks. It saves counters and errors, not audio or resume answers. `tests/audio_buffer_lab.py` is an opt-in Windows scheduling-stall probe; its native device-position adapter is specific to the installed SoundCard backend.

The intelligence evaluation contains 48 fictional answer-quality cases: 24 development, 16 validation (initially held out, then used to diagnose failures), and 8 final holdout cases. All are now exposed; create a fresh holdout before tuning further. Run the actual local model with:

```powershell
.\.venv\Scripts\python.exe tests/intelligence_lab.py --split dev --output test-artifacts/intelligence-dev.jsonl
```

Read the outputs against their rubrics; the runner deliberately does not assign keyword-based accuracy scores. `--baseline` requires the preserved local pre-change snapshots in `test-artifacts/intelligence/`. `--cold` unloads the selected model first. Ollama evaluators do not download answer models. Whisper initialization may fetch an uncached named model; both compared models were already cached for this audit. The live harness accepts `--output` and a test-only `--mic-threshold`; the latter changes sensitivity only in that test process and never saves a preference. Run native window tests separately from a live application harness so their hit-target checks do not overlap other test overlays.

For Windows playback diagnostics, `tests/audio_endpoint_lab.py` only reads speaker volume/mute by default. Explicit `--speaker-volume 0.6 --mic-threshold 0.004` runs a microphone playback check with temporary audible output, then restores speaker settings. This is a calibrated test, not a recommendation to save those settings. The live harness checks the question that actually triggered the answer, separately from any later noise transcript. Muted speakers can allow digital loopback transcription while preventing acoustic speaker-to-microphone playback.


### December 11 practical intelligence update

Candidate context is loaded only from the absolute `context` directory beside `app.py`, including nested TXT/Markdown files, and refreshed by content hash. Personal answers now use one grounded prose request instead of a three-ID excerpt selector. Source references, conflicts, omissions, and advisory claim checks stay in Practice review. These checks are **not semantic verification**: the small local model can still invent plausible details. Check the latest `AUDIT_REPORT.md` before interpreting passing software tests as answer-quality validation.

Context-derived name repair is conservative and restricted to explicit company/project name slots in spoken questions. Raw transcripts remain available in RAM in Practice review. Blanket Whisper hints remain off. Keep `base.en`, CPU/int8, the saved sensitivity, 500 ms capture buffer and 100 ms reads pending real human calibration; `small.en` improved one synthetic name but was slower and still missed employers.

Opt-in evaluations (local Ollama; answers printed for review, only numeric metrics persisted):

```powershell
.\.venv\Scripts\python.exe tests/standard_lab.py --phase typed
.\.venv\Scripts\python.exe tests/standard_lab.py --phase spoken --spoken
.\.venv\Scripts\python.exe tests/standard_lab.py --phase technical --empty
.\.venv\Scripts\python.exe tests/standard_audio_lab.py
.\.venv\Scripts\python.exe tests/practical_generalization_lab.py
```

The spoken benchmark uses Windows synthetic speech and virtual capture replay, not a real speaker or human accent test. Run inference benchmarks sequentially; overlapping requests invalidate latency comparisons. Normal app operation does not save interview content.


### Speech and display refinement

Previous / Next / Current browse a bounded, RAM-only question-and-answer history. Browsing an older entry leaves that pair on screen while the newest request runs; Current displays its existing prefix and subsequent chunks. The position indicator reports newer entries. A new accepted question supersedes unfinished inference using the existing single worker and newest-pending queue. Superseded entries retain their partial text. Freeze remains a separate explicit hold control; Held advances a held question.

Personal responses now deliver reviewed sentences during inference. Review checks unsupported denials, personal numbers and explicit employment claims about prospective companies; it does not establish general semantic correctness. Practice review retains raw and corrected spoken questions. Technical-term repair requires multiple relevant words from the offline reference vocabulary; typed questions bypass ASR correction. No model or capture settings were changed by this refinement.

The full app evaluation can be run with `.\.venv\Scripts\python.exe tests/refinement_live_lab.py` and `--spoken`. It uses real Tk/Qt, local model workers and, in spoken mode, synthetic audio replay through capture segmentation and the app's transcription/finalization path. It is not a human accent test. Answers are printed for review; saved files contain metrics only. Run these separately from native unit tests and other inference benchmarks.
