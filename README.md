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

## Use

Choose **System audio** or **Microphone**, then **Start listening**. You can also type a question and choose **Answer typed question**. **Reload context** rereads your profile files and resets the conversation.

New installations use an 820 by 540 overlay; existing saved sizes are preserved. Streaming stays in place by default. Enable **Follow new text** to follow only while already at the bottom. Scrolling upward pauses following. This toggle lasts for the overlay session.

Click **Show / restore overlay**. Drag its title to move it and use the bottom-right grip to resize. The minimize button keeps the backend running; restore from the taskbar or the main app. Closing the overlay leaves the main app running.

- **Question** shows partial transcription, then the accepted question. Collapse it with the minus beside QUESTION; expand it with Show question or Settings.
- **Freeze** holds both question and answer. Active generation can finish in memory. New genuine questions are held; acknowledgements are ignored. Unfreeze answers the first held question. **Next** accepts one held question and leaves Freeze.
- **Copy** copies the visible answer and briefly shows **Copied**. **Clear** clears the current question, answer, held questions, and session history; it keeps profile files and preferences.
- **A- / A+** adjust answer text size. **Settings** stays inside the overlay and includes opacity, size, topmost, capture privacy, question visibility, and compact mode. In compact mode, open Settings to access the full controls.

Audio check-ins and uncertain candidates are held for manual review with **Next** or **Dismiss**. The queue holds at most eight candidates; the oldest is dropped when full. Typed questions remain an explicit request. These text checks do not identify speakers.

Only finalized questions start generation. Casual acknowledgements do not replace the answer. Final questions are still transcribed while answers stream; rolling previews pause during generation to reduce CPU contention.

Hover over a control for a short hint in the footer. With the overlay active, **Ctrl+Shift+C** copies the answer, **Ctrl++ / Ctrl+-** changes text size, and **Esc** closes Settings. Normal **Ctrl+C** still copies selected text. Position, size, opacity, font size and other overlay preferences are remembered. The main window and overlay have separate always-on-top controls.

## Troubleshooting

- **Connection issue:** check Ollama, then use **Retry services**. This reuses Whisper if it is already loaded. Retry the typed question if an answer failed.
- **Audio error:** stop listening, check the selected Windows audio device, then start again. System audio uses the default speaker's loopback device.
- **Overlay stopped:** click **Show / restore overlay**. If PySide6 is missing, install the optional dependency above. The backend continues running.
- **Wrong answer:** check the detected question and your context files first. Answers can still be inaccurate; verify important facts.
- **Slow response:** open **Timing details** in the main app. It shows the latest measured duration for each stage, in memory only. Cold model loading and CPU generation are often slower than UI updates.
- **Invalid settings:** correct the field or JSON line named in the startup message. The app does not overwrite a broken configuration.
- **Missed question:** under sustained audio overload, the app asks you to repeat or type the question. Check the detected text and use longer silence/completion waits if natural pauses split questions.

The audio settings remain configurable. Complete questions and short complete requests use up to 0.2 seconds of grace after transcription. An incomplete fragment waits for more speech instead of starting an answer; you can Clear it or type the complete question. Speech-end silence stays at 0.9 seconds. Increase completion waits if natural pauses split questions. Token and model-context budgets are unchanged. Startup also prepares the shared answer instructions; wait for Ready before testing first-answer speed.

## Privacy

Audio, questions, transcripts, answers, and conversation history are not automatically saved. UI preferences are saved in `config.json`. Timing and error details stay in memory. Question and selected context text go only to your local Ollama service. Copying is explicit; clipboard history or sync is controlled by your Windows settings. OS paging/crash dumps and third-party service logs are outside the app's control.

**Capture privacy is optional and off by default.** It applies Windows display affinity to the overlay, including its embedded Settings panel. It does not protect the separate Tkinter main window. Exclusion is best-effort and varies by capture application; it is not security, DRM, or a way to bypass monitoring or proctoring. Topmost does not override secure desktops, system prompts, other topmost windows, or exclusive full-screen applications.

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
.\.venv\Scripts\python.exe tests/performance_lab.py --understanding all
.\.venv\Scripts\python.exe tests/performance_lab.py --runs 3
.\.venv\Scripts\python.exe tests/audio_lab.py
.\.venv\Scripts\python.exe tests/reliability_lab.py --turns 1800
```

The performance lab unloads the configured model between cold trials and opens a test overlay. Leave it visible for paint timing. The audio lab synthesizes speech in memory using Windows and the existing Whisper cache. Add `--loopback` to play one synthetic question through the default speaker and capture it locally. The reliability lab uses real windows/workers with simulated inference; its accelerated turns are not a 30-minute real session. Optional `--output` files contain metrics only. See the audit for scoring rules and known failures.
