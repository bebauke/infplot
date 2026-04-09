# infplot

Python-Library mit Rust-Core (egui), um interaktive Plots performant und plattformuebergreifend darzustellen.

Der Fokus liegt auf einem projektbasierten Workflow:

- Plot-Strukturen sind versionierbar (mini-git in der Projektdatei)
- Plotdata ist separat gespeichert und kann jederzeit geloescht werden
- Achsenlabels koennen Markdown/LaTeX-light enthalten (z. B. `$x^2$`)

## Ziel

- Python API fuer Plot-Aufrufe
- Native Rendering-Engine in Rust mit `egui`
- Interaktive Plot-Ansicht mit Zoom/Pan
- Laeuft auf Windows, Linux und macOS

## Setup mit uv

Voraussetzungen:

- `uv`
- Rust Toolchain (`cargo`, `rustc`)

Installation und lokaler Build:

```powershell
# Schnell: Python deps ohne erneuten Projekt-Build
uv sync --no-install-project

# Toolchain-Check vor dem nativen Build
$env:PYTHONPATH='h:/infplot/src'; h:/infplot/.venv/Scripts/python.exe -c "from infplot.doctor import main; raise SystemExit(main())"

# Native Extension bauen (erstes Mal kann mehrere Minuten dauern)
# dev profile reduziert die Build-Zeit in der Entwicklung.
uv run maturin develop -m rust-core/Cargo.toml --profile dev
```

Hinweis zur Build-Zeit:

- Der erste Rust-Build von `eframe/egui` laedt und kompiliert viele Crates.
- Danach sind Rebuilds durch Cargo-Cache deutlich schneller.

## Beispiel

```python
import math
import infplot

project = infplot.init_project("./demo_project", name="Demo")

structure = infplot.default_line_structure(
		title="Signal",
		x_label="$t$ [s]",
		y_label="$\alpha^2$",
)

project.commit_structure(structure, message="baseline axes + line trace")

x = [i * 0.01 for i in range(1000)]
y = [math.sin(v) for v in x]
project.write_plotdata("run-001", {"x": x, "y": y})

project.render_line(data_name="run-001")

# Plotdata kann entfernt werden, Strukturhistorie bleibt erhalten.
project.clear_plotdata()
```

## Projektdateien

Nach `init_project()` entsteht diese Struktur:

```text
demo_project/
	infplot.project.json            # Projekt-Metadaten + HEAD
	.infplot/
		structures/                   # versionierte Struktur-Snapshots
		history.jsonl                 # Commit-Historie (mini-git)
		plotdata/                     # fluechtige Daten (optional loeschbar)
```

## Windows Troubleshooting

Wenn `maturin develop` mit Linker-Fehlern endet:

- Installiere "Microsoft C++ Build Tools" inkl. Windows 10/11 SDK.
- Starte VS Code danach aus einer "Developer PowerShell for VS" oder einem Terminal mit gesetzter MSVC-Umgebung.
- In diesem Projekt liegt zusaetzlich eine Konfiguration in `.cargo/config.toml`, die den Git-`link.exe`-Konflikt umgeht.
- Fuehre vor dem Build den Doctor-Check aus: `$env:PYTHONPATH='h:/infplot/src'; h:/infplot/.venv/Scripts/python.exe -c "from infplot.doctor import main; raise SystemExit(main())"`

Typisches Symptom fuer fehlende Build Tools:

- `could not open 'kernel32.lib'`
- `where cl` liefert keinen Treffer

## Ohne Adminrechte

Wenn du keine Adminrechte hast, gibt es zwei praktikable Wege:

1. Python-Seite ohne nativen Build entwickeln/testen:

```powershell
h:/infplot/.venv/Scripts/python.exe -m unittest discover -s tests -v
```

2. Nativer Build mit GNU-Toolchain (ohne MSVC Build Tools):

```powershell
# Falls noetig, GNU Toolchain im User-Scope
winget install --id Rustlang.Rust.GNU.LLVM --scope user --accept-source-agreements --accept-package-agreements

# Build mit GNU-Target
$env:RUSTUP_TOOLCHAIN='stable-x86_64-pc-windows-gnu'
$env:CARGO_BUILD_TARGET='x86_64-pc-windows-gnu'
uv run maturin develop -m rust-core/Cargo.toml --profile dev
```

Wichtig:

- Bei Netzwerkpfaden/UNC mit Sonderzeichen (z. B. `...\F&E\...`) kann GNU `ld` beim Linken scheitern.
- In dem Fall das Projekt lokal in ein Verzeichnis ohne Sonderzeichen kopieren (z. B. `C:\Users\<name>\infplot`) und dort bauen.

## Entwicklungsrichtung

- Datamodel nahe Plotly-Figure (Traces, Layout, Style)
- Mehr Plot-Typen (scatter, bar, heatmap)
- WebGL- oder GPU-optimierte Pfade fuer sehr grosse Datenmengen