import sys
from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor, as_completed

from poly.handlers.platform_api import PlatformAPIHandler


def fetch_conversations(
    region: str,
    project_id: str,
    since: datetime,
    until: datetime | None = None,
    page_size: int = 50,
) -> list[dict]:
    """Fetch all conversations in the date range, paginating until past the window."""
    until = until or datetime.now(timezone.utc)
    all_convos = []
    offset = 0

    while True:
        page = PlatformAPIHandler.list_conversations(
            region=region, project_id=project_id, limit=page_size, offset=offset
        )
        convos = page.get("conversations", [])
        if not convos:
            break

        for c in convos:
            started = _parse_dt(c.get("startedAt", ""))
            if started is None:
                continue
            if started > until:
                continue
            if started < since:
                return all_convos
            all_convos.append(c)

        if len(convos) < page_size:
            break
        offset += page_size

    return all_convos


def fetch_conversation_details(
    region: str,
    project_id: str,
    conversations: list[dict],
    max_workers: int = 5,
) -> list[dict]:
    """Fetch full detail (including metrics) for each conversation, in parallel."""
    if not conversations:
        return []

    results = [None] * len(conversations)

    def _fetch(idx: int, conv_id: str) -> tuple[int, dict]:
        detail = PlatformAPIHandler.get_conversation(
            region=region, project_id=project_id, conversation_id=conv_id
        )
        return idx, detail

    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futures = {
            pool.submit(_fetch, i, c["conversationId"]): i
            for i, c in enumerate(conversations)
        }
        for future in as_completed(futures):
            idx, detail = future.result()
            results[idx] = detail

    return results


def resolve_projects(region: str, account_id: str, project_filter) -> dict[str, str]:
    """Resolve 'all' or a list of project IDs to {id: name} dict."""
    all_projects = PlatformAPIHandler.get_projects(region=region, account_id=account_id)
    if project_filter == "all":
        return all_projects
    return {pid: all_projects.get(pid, pid) for pid in project_filter}


def _parse_dt(s: str) -> datetime | None:
    if not s:
        return None
    try:
        s = s.replace("Z", "+00:00")
        return datetime.fromisoformat(s)
    except (ValueError, TypeError):
        return None
