# ezreader - Research Report

A macOS CLI tool to OCR Japanese text from Steam games and display it in Chrome for Yomitan lookup.

## Table of Contents

- [Problem Statement](#problem-statement)
- [Technical Architecture Analysis](#technical-architecture-analysis)
- [UX Analysis](#ux-analysis)
- [Devil's Advocate: Risks and Alternatives](#devils-advocate-risks-and-alternatives)
- [Comparative Approaches](#comparative-approaches)
- [Recommendation](#recommendation)

---

## Problem Statement

Japanese visual novels and Steam games render text as pixels -- copy/paste is impossible. The user wants to:

1. Press a hotkey while playing
2. Capture the screen, OCR the Japanese text
3. Display extracted text as HTML in Chrome
4. Use Yomitan (Chrome extension) to look up words and create Anki cards

---

## Technical Architecture Analysis

### 1. Screenshot Capture

| Approach | CGO? | Latency | Complexity |
|---|---|---|---|
| `screencapture -x` CLI | No | ~150ms | Trivial |
| `github.com/kbinani/screenshot` (CoreGraphics) | Yes | ~50ms | Low |
| ScreenCaptureKit via CGO | Yes | ~50ms | High (async ObjC) |

**Verdict: `screencapture -x` CLI.** Zero dependencies, zero CGO for this layer. The ~150ms overhead is negligible since the user waits for OCR anyway. Supports `-l <windowID>` for window-specific capture if needed later.

```go
cmd := exec.Command("screencapture", "-x", "-t", "png", "/tmp/screenshot.png")
err := cmd.Run()
```

### 2. Global Hotkey

| Approach | CGO? | Permissions | Notes |
|---|---|---|---|
| `golang.design/x/hotkey` | Yes | None extra | Uses Carbon `RegisterEventHotKey` |
| CGEventTap via CGO | Yes | Accessibility | Lower-level, more complex |
| External tool (skhd) | No | Accessibility | Extra dependency |
| Swift helper for hotkey | No (for Go) | Varies | Adds build complexity |

**Verdict: `golang.design/x/hotkey`.** Simple API, well-maintained, no extra permissions beyond Screen Recording. Carbon API is deprecated but still functional on macOS 15.

```go
hk := hotkey.New([]hotkey.Modifier{hotkey.ModCtrl, hotkey.ModShift}, hotkey.KeyZ)
err := hk.Register()
<-hk.Keydown() // blocks until pressed
```

### 3. OCR for Japanese Text

| Engine | Accuracy (game text) | Dependencies | Latency | Cost |
|---|---|---|---|---|
| macOS Vision (VNRecognizeTextRequest) | Good (clean text), mediocre (stylized) | CGO + ObjC bridge | 100-500ms | Free |
| Claude API (Vision) | Excellent (all styles) | Internet + API key | 1-3s | ~$0.01-0.03/call |
| manga-ocr (Python) | Excellent (game/manga text) | Python + PyTorch (~400MB) | 1-3s | Free |
| Tesseract (gosseract) | Poor for Japanese | brew install tesseract | 200-800ms | Free |

**Verdict: Two-tier approach.**
- **Primary:** macOS Vision framework via CGO -- zero dependencies, fast, good enough for clean dialogue text.
- **Upgrade path:** Claude API with `--cloud` flag for stylized fonts where Vision struggles.

Vision framework OCR via CGO (Objective-C bridge):

```go
/*
#cgo LDFLAGS: -framework Vision -framework Foundation -framework CoreGraphics -framework ImageIO
#import <Vision/Vision.h>
// ... ObjC bridge code calling VNRecognizeTextRequest with recognitionLanguages = @[@"ja", @"en"]
*/
import "C"
```

Alternatively, a **Swift helper binary** (~20 lines) avoids writing ObjC in CGO:

```swift
import Vision
let url = URL(fileURLWithPath: CommandLine.arguments[1])
let handler = VNImageRequestHandler(url: url)
let request = VNRecognizeTextRequest()
request.recognitionLevel = .accurate
request.recognitionLanguages = ["ja", "en"]
try handler.perform([request])
print(request.results?.compactMap { $0.topCandidates(1).first?.string }.joined(separator: "\n") ?? "")
```

### 4. Displaying HTML in Chrome

| Approach | Complexity | Live updates? | Yomitan? |
|---|---|---|---|
| Go HTTP server + SSE | Low | Yes (instant) | Yes |
| Write HTML file + `<meta refresh>` | Trivial | Yes (1-2s delay) | Yes |
| Write HTML file + JS fetch polling | Low | Yes (~1s delay) | Yes |
| WebSocket server | Medium | Yes (instant) | Yes |
| Chrome extension | High | Yes | Yes |

**Verdict: Go `net/http` server + SSE (Server-Sent Events).**

SSE is simpler than WebSockets for one-way server-to-client updates. No external library needed.

Server:
```go
http.HandleFunc("/events", func(w http.ResponseWriter, r *http.Request) {
    w.Header().Set("Content-Type", "text/event-stream")
    flusher := w.(http.Flusher)
    for {
        select {
        case <-textUpdated:
            fmt.Fprintf(w, "data: %s\n\n", currentText)
            flusher.Flush()
        case <-r.Context().Done():
            return
        }
    }
})
```

Open Chrome in **app mode** (no address bar, clean window):
```go
exec.Command("open", "-a", "Google Chrome", "--args",
    "--app=http://localhost:8642").Run()
```

### 5. Summary: Simplest Go Architecture

```
[User presses Ctrl+Shift+Z]
       |  (golang.design/x/hotkey)
       v
[screencapture -x /tmp/ezreader.png]
       |  (os/exec)
       v
[macOS Vision OCR via CGO or Swift helper]
       |
       v
[Generate HTML, push via SSE]
       |  (net/http)
       v
[Chrome app-mode tab updates instantly]
       |
       v
[User hovers text -> Yomitan popup -> Anki card]
```

**External Go dependencies: 1** (`golang.design/x/hotkey`). Everything else is stdlib or macOS frameworks.

---

## UX Analysis

### Core Principle: Two-Action Loop

The critical path is: **see text -> hotkey -> read in Yomitan**. The tool should be fire-and-forget:

1. Press global hotkey (captures, OCRs, pushes HTML)
2. Glance at Chrome (already open, auto-updates via SSE)

No window switching, no clicking, no region selection, no confirmation dialogs.

### Window Management

- Run game in **windowed/borderless-windowed mode** (most Steam games support this)
- Chrome sits on the other half of the screen, or on a second monitor
- macOS Split View (game left, Chrome right) is the natural arrangement
- **Do NOT auto-focus Chrome** -- stealing focus from the game is disruptive
- **Do NOT build an overlay for v1** -- adds complexity and wouldn't support Yomitan anyway

### HTML Design for Yomitan Compatibility

Yomitan scans text nodes in standard HTML elements. It does NOT work with canvas, SVG, or excessive nested spans.

```html
<!DOCTYPE html>
<html lang="ja">
<head>
    <meta charset="utf-8">
    <style>
        body {
            background: #1a1a2e;
            color: #e0e0e0;
            font-family: "Hiragino Kaku Gothic Pro", "Noto Sans JP", sans-serif;
            font-size: 28px;
            line-height: 1.8;
            padding: 20px;
        }
        .capture { margin-bottom: 1em; border-bottom: 1px solid #333; padding-bottom: 1em; }
        p { margin: 0 0 0.5em 0; }
    </style>
</head>
<body>
    <div id="text"></div>
    <script>
        const es = new EventSource("/events");
        es.onmessage = (e) => {
            document.getElementById("text").innerHTML = e.data;
        };
    </script>
</body>
</html>
```

Key decisions:
- **Dark background** -- user is gaming, likely in a dim room
- **Large font (28px)** -- readable at a glance from the side
- **`lang="ja"`** -- correct Japanese text rendering/line-breaking
- **No furigana** -- would interfere with Yomitan's text scanning
- **Plain `<p>` tags** -- Yomitan handles these perfectly

### Text Display: Append, Newest First

- Prepend new captures at the top (newest first, no scrolling needed)
- Visual separator (`<hr>` or border) between captures
- Rolling buffer of ~20 captures to prevent unbounded growth

### Hotkey Choice

**Recommended default: `Ctrl+Shift+Z`**

- Rarely used by games with modifiers
- No macOS system shortcut conflict
- No Steam conflict (`Shift+Tab` = overlay, `F12` = screenshot)
- Easy left-hand reach while right hand stays on mouse
- Should be configurable via config file

### Audio Feedback

- Play `Tink.aiff` on successful capture (short, unobtrusive macOS system sound)
- Play `Basso.aiff` if OCR returns empty (signals retry needed)
- No visual feedback (would require focus stealing)

```go
exec.Command("afplay", "/System/Library/Sounds/Tink.aiff").Start()
```

### What to Defer to v2+

- Region selection UI
- Interactive crop tool
- History browser / searchable captures
- Multi-monitor support
- Game-specific profiles
- Overlay window
- manga-ocr fallback engine

---

## Devil's Advocate: Risks and Alternatives

### Risk 1: Is Go the Right Language?

**Challenge:** Go + macOS APIs via CGO is painful. You end up writing Objective-C bridging code, losing Go's main advantages (fast compilation, easy cross-compilation, simple toolchain).

**Alternatives considered:**

| Language | Pros | Cons |
|---|---|---|
| **Swift** | Native macOS APIs, zero bridging, ~150 lines total | Less familiar to some developers, different ecosystem |
| **Python** | Best OCR ecosystem (manga-ocr), rapid prototyping | Slower, dependency management, not a compiled binary |
| **Go** | Good HTTP server, goroutines, single binary | CGO pain for macOS APIs, Objective-C bridging |
| **Go + Swift helper** | Go orchestrator + Swift for macOS APIs | Two languages, extra build step |

**Assessment:** Go is viable but not the path of least resistance. The CGO tax is real but manageable since `golang.design/x/hotkey` already requires it. The Swift helper approach (Go orchestrator + Swift binary for OCR) is a pragmatic middle ground.

### Risk 2: OCR Accuracy on Game Text (HIGH RISK)

This is the biggest technical risk. Game text varies enormously:

- **Clean dialogue boxes** (solid background, system-like font): Vision framework works well
- **Stylized fonts** (calligraphic, pixel-art, decorative): accuracy drops to ~60%
- **Text on complex backgrounds** (semi-transparent boxes, overlaid on art): OCR struggles
- **Furigana** (small ruby text above kanji): frequently misread or merged with kanji
- **Vertical text**: Vision handles it; Tesseract does not

**Mitigation:**
1. Test OCR accuracy on your target games BEFORE building anything
2. Support crop regions so OCR only processes the dialogue area
3. Have a cloud API fallback (Claude Vision) for when local OCR fails
4. manga-ocr (Python) is the state-of-the-art for this exact use case if accuracy is paramount

### Risk 3: Existing Tool -- Game2Text

**Game2Text** (https://game2text.com/) does almost exactly what ezreader proposes:
- OCR (Tesseract + manga-ocr)
- Yomitan integration via built-in browser
- macOS support

**Recommendation:** Try Game2Text before building anything. If it works for your games, building ezreader is unnecessary. If it falls short, you'll have concrete requirements for what to improve.

### Risk 4: Chrome Display is Disruptive

- Fullscreen games create a separate macOS Space; switching to Chrome triggers a ~0.7s animation
- Chrome is memory-heavy (~200-500MB with Yomitan)
- Chrome automation via AppleScript is fragile across Chrome updates

**Mitigations:**
- Recommend borderless-windowed mode (avoids Space switching)
- Use Chrome app mode (lighter, cleaner)
- Use SSE (no Chrome automation needed -- Chrome just stays open)

### Risk 5: macOS Permissions

Required permissions (one-time grants):
1. **Screen Recording** -- for `screencapture` (certain, unavoidable)
2. **Accessibility** -- only if using CGEventTap (avoidable with Carbon hotkey API)

Not a showstopper, but must be documented clearly.

### Risk Summary

| Risk | Severity | Likelihood | Mitigation |
|---|---|---|---|
| OCR accuracy on stylized game text | High | High | Test early; support crop regions; cloud fallback |
| Game2Text already solves this | High | High | Try it first |
| Chrome disrupts gameplay | Medium | High | Borderless windowed; SSE (no automation) |
| Go + CGO complexity | Medium | High | Swift helper or accept the CGO tax |
| macOS permissions friction | Low | Certain | Document clearly |
| Fullscreen capture issues | Medium | Medium | Recommend borderless windowed |

---

## Comparative Approaches

### Approach A: Pure Go (CGO for everything)

```
Go binary
├── golang.design/x/hotkey (global hotkey via Carbon, CGO)
├── screencapture CLI (screenshot, no CGO)
├── Vision framework via CGO/ObjC bridge (OCR)
├── net/http + SSE (HTML serving)
└── Chrome app mode (display)
```

- **Pros:** Single binary, single language (mostly), fast
- **Cons:** Must write ObjC bridging code for Vision, CGO debugging pain
- **Complexity:** Medium
- **Dependencies:** 1 Go module (`golang.design/x/hotkey`)

### Approach B: Go + Swift Helper

```
Go binary (orchestrator)
├── golang.design/x/hotkey (global hotkey)
├── screencapture CLI (screenshot)
├── exec.Command("./ocr-helper", image) → Swift binary for Vision OCR
├── net/http + SSE (HTML serving)
└── Chrome app mode (display)

Swift binary (ocr-helper, ~20 lines)
└── VNRecognizeTextRequest → stdout
```

- **Pros:** Clean separation, no ObjC-in-CGO, Swift binary is trivial
- **Cons:** Two binaries to build/distribute, two languages
- **Complexity:** Low-Medium
- **Dependencies:** 1 Go module, Swift compiler (ships with Xcode CLI tools)

### Approach C: Pure Swift

```
Swift binary
├── NSEvent.addGlobalMonitorForEvents (hotkey)
├── CGWindowListCreateImage (screenshot)
├── VNRecognizeTextRequest (OCR)
├── Write HTML file to disk
└── NSWorkspace.shared.open (Chrome)
```

- **Pros:** ~150 lines, zero dependencies, native macOS APIs, no bridging
- **Cons:** No built-in HTTP server (need SwiftNIO or file-based approach), different ecosystem
- **Complexity:** Low
- **Dependencies:** None

### Approach D: Python

```
Python script
├── pynput (global hotkey)
├── screencapture CLI (screenshot)
├── manga-ocr (best Japanese game text OCR)
├── Write HTML file + meta refresh
└── open -a Chrome (display)
```

- **Pros:** Best OCR accuracy (manga-ocr), rapid prototyping, ~100 lines
- **Cons:** Python runtime dependency, manga-ocr needs PyTorch (~400MB), not a compiled binary
- **Complexity:** Low
- **Dependencies:** pynput, manga-ocr, PyTorch

---

## Recommendation

### Before writing any code:

1. **Try Game2Text** on your target games. If it works, you're done.
2. **Test OCR accuracy manually.** Screenshot your game's dialogue, run it through:
   - macOS Preview > Markup > Text Selection (uses Vision framework)
   - If that fails, try manga-ocr from Python
   - If both fail, the project premise needs rethinking

### If building ezreader:

**Recommended: Approach B (Go + Swift Helper)**

This balances the user's preference for Go with macOS API simplicity:

- Go handles orchestration, HTTP server, hotkey, HTML generation
- Swift helper (single file, ~20 lines) handles OCR via Vision framework
- `screencapture` CLI handles screenshots
- Chrome in app mode with SSE handles display

**Why not pure Go?** Writing Objective-C Vision framework bindings in CGO is the most complex part of the whole project. A Swift helper eliminates that entirely.

**Why not pure Swift?** The user prefers Go. Go's `net/http` + SSE is more natural than Swift's networking options for a simple local server.

**Why not Python?** The user wants a Go application. However, if OCR accuracy proves insufficient with Vision framework, manga-ocr (Python) is the best fallback -- it could be called as a subprocess.

### v1 Scope

| Component | Choice |
|---|---|
| Language | Go + Swift helper |
| Hotkey | `golang.design/x/hotkey`, default Ctrl+Shift+Z |
| Screenshot | `screencapture -x` CLI |
| OCR | Swift helper using VNRecognizeTextRequest |
| Display | Go net/http + SSE, Chrome app mode |
| Config | TOML file (~/.config/ezreader/config.toml) |
| Feedback | macOS system sounds (Tink.aiff / Basso.aiff) |

### Architecture Diagram

```
┌─────────────────────────────────────────────┐
│                  ezreader (Go)              │
│                                             │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  │
│  │  Hotkey   │  │  HTTP     │  │  Config  │  │
│  │  Listener │  │  Server   │  │  Loader  │  │
│  │ (hotkey)  │  │ (net/http)│  │  (TOML)  │  │
│  └────┬─────┘  └────┬─────┘  └──────────┘  │
│       │              │                       │
│       v              │                       │
│  ┌──────────┐        │                       │
│  │Screenshot│        │ SSE push              │
│  │(screen-  │        │                       │
│  │ capture) │        v                       │
│  └────┬─────┘  ┌──────────┐                  │
│       │        │  Chrome   │                  │
│       v        │ App Mode  │                  │
│  ┌──────────┐  │ :8642    │                  │
│  │OCR Helper│  └──────────┘                  │
│  │ (Swift)  │                                │
│  └────┬─────┘                                │
│       │                                      │
│       v                                      │
│  ┌──────────┐                                │
│  │  HTML    │                                │
│  │Generator │                                │
│  └──────────┘                                │
└─────────────────────────────────────────────┘
```
