from collections import defaultdict
from config.settings import MAX_HISTORY


class SessionManager:
    """
    Speichert den Gesprächsverlauf pro Telegram-User im RAM.
    Beim Neustart des Bots wird der Verlauf zurückgesetzt.
    """

    def __init__(self):
        self._history: dict[int, list[dict]] = defaultdict(list)

    def add(self, user_id: int, role: str, content: str) -> None:
        self._history[user_id].append({"role": role, "content": content})
        # Bounded history — älteste Einträge entfernen
        if len(self._history[user_id]) > MAX_HISTORY * 2:
            self._history[user_id] = self._history[user_id][-MAX_HISTORY * 2:]

    def get_context(self, user_id: int) -> str:
        """Baut einen Kontext-String für den nächsten Claude-Aufruf."""
        history = self._history[user_id]
        if not history:
            return ""
        lines = []
        for msg in history:
            prefix = "User" if msg["role"] == "user" else "Claude"
            lines.append(f"{prefix}: {msg['content']}")
        return "\n".join(lines)

    def reset(self, user_id: int) -> None:
        self._history[user_id] = []

    def count(self, user_id: int) -> int:
        return len(self._history[user_id]) // 2


# Globale Instanz
sessions = SessionManager()
