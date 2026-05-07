# Emporion Database Options

Dieses Projekt bietet mehrere Optionen für die Datenbank-Integration:

## Option 1: In-Memory Server (Standalone) ⭐ Empfohlen für schnelle Tests

**Datei:** `mcp_standalone.py`

### Vorteile:
- ✅ Keine externe Datenbank erforderlich
- ✅ Funktioniert sofort mit Python 3.14
- ✅ Perfekt für Tests und Prototyping
- ✅ Einfache Bereitstellung

### Nachteile:
- ❌ Daten gehen verloren beim Neustart
- ❌ Nur In-Memory Storage

### Start:
```bash
python mcp_standalone.py
```

### Config (claude_desktop_config.json):
```json
{
    "mcpServers": {
        "emporion": {
            "command": "C:\\Users\\u500226\\AppData\\Local\\Python\\bin\\python.exe",
            "args": ["c:\\Projects\\emporion\\mcp_standalone.py"]
        }
    }
}
```

---

## Option 2: SQLite Database 💾 Für Persistenz ohne externe Dependencies

**Datei:** `db_sqlite.py` + modifizierter MCP Server

### Vorteile:
- ✅ Persistente Daten
- ✅ Keine externe Installation nötig (SQLite ist in Python integriert)
- ✅ Einfach zu verwenden
- ✅ Funktioniert mit Python 3.14

### Nachteile:
- ❌ Nicht ideal für hohen Concurrent-Zugriff
- ❌ Limited zu Single-File Database

### Verwendung:
```python
from db_sqlite import get_db

db = get_db()

# Search products
products = db.search_products("laptop")

# Get product
product = db.get_product("prod-001")

# Create order
order = db.create_order("prod-001", 2, "buyer-agent-123")

# Get order
order = db.get_order(order_id)
```

### Database File:
- Standard: `c:\Projects\emporion\emporion.db`
- Wird automatisch erstellt bei ersten Start
- Mit Sample-Daten initialisiert

---

## Option 3: PostgreSQL Database (Original Setup)

**Datei:** `emporion_mcp/postgres_server.py`

### Voraussetzungen:
- PostgreSQL Server läuft
- Python 3.11+ oder 3.13 (nicht 3.14 wegen asyncpg)
- Poetry oder pip install mit allen Dependencies

### Setup:
```bash
# Install dependencies
poetry install

# Run migrations (wenn nötig)
alembic upgrade head

# Start server
python -m emporion_mcp.postgres_server
```

### Vorteile:
- ✅ Production-ready
- ✅ Hohe Performance
- ✅ Unterstützt Concurrent Access
- ✅ Komplette Features

### Nachteile:
- ❌ Externe Datenbank erforderlich
- ❌ Komplexere Einrichtung
- ❌ Python 3.14 Kompatibilitätsprobleme mit asyncpg

---

## Empfehlungen

| Use Case | Option | Grund |
|----------|--------|-------|
| Quick Testing | **Standalone** | Sofort einsatzbereit, keine Dependencies |
| Development | **SQLite** | Persistente Daten, einfach zu debuggen |
| Production | **PostgreSQL** | Skalierbar, zuverlässig |
| Demo/Präsentation | **Standalone** | Keine Einrichtung nötig |

---

## Aktuelle Einrichtung

Derzeit ist das System so konfiguriert:

- **MCP Server:** `mcp_standalone.py` (In-Memory)
- **Python:** 3.14
- **Config:** `C:\Users倂26\AppData\Roaming\Claude\claude_desktop_config.json`

### Umschalten auf SQLite (Zukunft)

1. MCP-Server modifizieren, um `db_sqlite.py` zu verwenden
2. In `claude_desktop_config.json` weiterhin auf `mcp_standalone.py` zeigen
3. Database wird automatisch erstellt unter `emporion.db`

---

## Tools verfügbar

Alle drei Optionen bieten die gleiche MCP Tool API:

1. **search_products(query: str)** - Sucht nach Produkten
2. **get_product(product_id: int/str)** - Holt ein Produkt
3. **create_order(product_id, quantity, buyer_agent_id)** - Erstellt eine Bestellung
4. **get_order_status(order_id)** - Holt Order-Status (nur PostgreSQL)
