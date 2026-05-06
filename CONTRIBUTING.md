# Contributing to Emporion

Danke für dein Interesse! Emporion lebt von der Community. Hier steht alles, was du brauchst, um loszulegen.

## Inhaltsverzeichnis

- [Code of Conduct](#code-of-conduct)
- [Wie du beiträgst](#wie-du-beiträgst)
- [Entwicklungsumgebung](#entwicklungsumgebung)
- [Workflow](#workflow)
- [Code-Standards](#code-standards)
- [Tests](#tests)
- [Commit-Konventionen](#commit-konventionen)

---

## Code of Conduct

Wir erwarten respektvollen Umgang miteinander. Beiträge jeder Art — Bug-Reports, Dokumentation, Code — sind willkommen, unabhängig von Erfahrungslevel oder Hintergrund.

---

## Wie du beiträgst

| Was | Wie |
|---|---|
| Bug melden | [Bug Report](.github/ISSUE_TEMPLATE/bug_report.md) öffnen |
| Feature vorschlagen | [Feature Request](.github/ISSUE_TEMPLATE/feature_request.md) öffnen |
| Code beitragen | Fork → Branch → PR (siehe [Workflow](#workflow)) |
| Dokumentation verbessern | Direkt PR auf `main` für Tippfehler / Klarstellungen |

---

## Entwicklungsumgebung

### Voraussetzungen

- Python 3.11+
- [Poetry](https://python-poetry.org/docs/#installation) ≥ 1.8
- Docker & Docker Compose (für PostgreSQL)
- Git

### Setup

```bash
git clone https://github.com/your-org/emporion
cd emporion

# Dependencies installieren
poetry install

# PostgreSQL starten
docker compose up db -d

# Umgebungsvariablen
cp .env.example .env
# .env anpassen (DATABASE_URL ist für lokale Docker-DB bereits korrekt)

# Migrationen
poetry run alembic upgrade head

# Überprüfen ob alles läuft
poetry run pytest
```

---

## Workflow

```
main
 └── feature/my-feature     ← dein Branch
      └── (commits)
           └── Pull Request → main
```

1. **Fork** das Repository auf GitHub.
2. **Klone** deinen Fork lokal.
3. Erstelle einen **Feature-Branch** aus `main`:
   ```bash
   git checkout -b feature/kurze-beschreibung
   ```
4. Mache deine Änderungen (mit Tests).
5. Stelle sicher, dass CI lokal grün ist (siehe [Tests](#tests)).
6. **Push** deinen Branch und öffne einen **Pull Request** gegen `main`.
7. Adressiere Review-Kommentare; squash commits wenn nötig.

PRs werden in der Regel innerhalb von 48 Stunden reviewed.

---

## Code-Standards

Das Projekt nutzt automatisierte Checks — CI schlägt fehl wenn sie nicht bestehen.

```bash
# Linting + Import-Sortierung
poetry run ruff check .
poetry run ruff format .

# Type Checking
poetry run mypy emporion agents
```

**Wichtige Regeln:**
- Keine ungenutzten Imports.
- Alle öffentlichen Funktionen haben Typ-Annotierungen.
- Keine Kommentare die erklären *was* der Code tut — nur *warum*, wenn nicht offensichtlich.
- Kein `print()` in Bibliothekscode (nur in `agents/` und Scripts erlaubt).

---

## Tests

```bash
# Alle Tests
poetry run pytest

# Nur MCP-Tests
poetry run pytest tests/mcp/ -v

# Mit Coverage
poetry run pytest --cov=emporion --cov=agents --cov-report=term-missing
```

**Anforderungen für PRs:**
- Neue Features brauchen Tests.
- Bug-Fixes brauchen einen Regressionstest.
- Coverage darf nicht unter den aktuellen Stand fallen.
- Tests laufen gegen SQLite in-memory — kein laufender PostgreSQL-Server nötig für die Test-Suite.

---

## Commit-Konventionen

Wir nutzen [Conventional Commits](https://www.conventionalcommits.org/):

```
<type>(<scope>): <kurze Beschreibung>

[optionaler Body]
```

| Type | Wann |
|---|---|
| `feat` | Neues Feature |
| `fix` | Bug-Fix |
| `docs` | Nur Dokumentation |
| `test` | Tests hinzugefügt oder geändert |
| `refactor` | Kein Feature, kein Fix |
| `chore` | Build, Dependencies, CI |

**Beispiele:**
```
feat(mcp): add get_order_status tool
fix(repositories): handle zero-quantity orders correctly
docs(readme): add 5-minute quickstart
test(buyer_agent): cover MCP connection error path
```

---

## Fragen?

Öffne eine [Discussion](https://github.com/your-org/emporion/discussions) oder schreib in den Issue-Kommentaren.
