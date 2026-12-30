from __future__ import annotations

import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def replace_once(path: Path, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    count = text.count(old)
    if count != 1:
        raise SystemExit(f"{path.name}: expected one patch point, found {count}: {old[:100]!r}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


def main() -> None:
    reader_path = ROOT / "wms_reader.py"
    app_path = ROOT / "app.py"
    test_path = ROOT / "test_wms_reader.py"

    old_auth = '''def _page_is_authenticated(page: Any) -> bool:
    """Check both the URL and common embedded login forms used by WMS/SSO."""
    try:
        if _is_login_url(page.url):
            return False
        has_login_form = page.evaluate("""() => {
          const visible = el => {
            const r = el.getBoundingClientRect();
            const s = getComputedStyle(el);
            return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none';
          };
          const password = Array.from(document.querySelectorAll('input[type=password]')).some(visible);
          const loginAction = Array.from(document.forms || []).some(f => /login|signin|sso|auth/i.test(f.action || ''));
          return password || loginAction;
        }""")
        return not bool(has_login_form)
    except Exception:
        return not _is_login_url(getattr(page, "url", ""))
'''
    new_auth = '''def _page_is_authenticated(page: Any) -> bool:
    """Require a live HTTPS page on the approved corporate WMS host."""
    try:
        parsed = urlparse(page.url)
        if parsed.scheme.lower() != "https" or parsed.hostname != ALLOWED_HOST:
            return False
        if _is_login_url(page.url):
            return False
        has_login_form = page.evaluate("""() => {
          const visible = el => {
            const r = el.getBoundingClientRect();
            const s = getComputedStyle(el);
            return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none';
          };
          const password = Array.from(document.querySelectorAll('input[type=password]')).some(visible);
          const loginAction = Array.from(document.forms || []).some(f => /login|signin|sso|auth/i.test(f.action || ''));
          return password || loginAction;
        }""")
        return not bool(has_login_form)
    except Exception:
        # A closed popup, an unfinished navigation or an unavailable document is
        # not evidence of a valid session.
        return False


def _is_dashboard_url(url: str) -> bool:
    try:
        parsed = urlparse(url)
        target = urlparse(DEFAULT_DASHBOARD_URL)
        return (
            parsed.scheme.lower() == "https"
            and parsed.hostname == ALLOWED_HOST
            and parsed.path.rstrip("/") == target.path.rstrip("/")
        )
    except Exception:
        return False



def _is_system_busy(page: Any) -> bool:
    """Detect the transient server-side 'System Busy' page."""
    try:
        return bool(page.evaluate("""() => {
          const text = (document.body?.innerText || "").toLowerCase().replace(/\\s+/g, " ");
          return /system busy/.test(text) || /please try again later/.test(text);
        }"""))
    except Exception:
        return False


def _recover_system_busy(page: Any, attempts: int = 6) -> bool:
    """Retry temporary WMS overload with conservative, increasing wait intervals."""
    delays_ms = (5000, 10000, 20000, 30000, 45000, 60000)
    for attempt in range(min(max(1, attempts), len(delays_ms))):
        if not _is_system_busy(page):
            return True
        try:
            page.wait_for_timeout(delays_ms[attempt])
            page.reload(wait_until="domcontentloaded", timeout=90000)
            # Some WMS builds render the busy banner after initial HTML is ready.
            page.wait_for_timeout(5000)
        except Exception:
            if attempt + 1 >= attempts:
                break
    return not _is_system_busy(page)


def _select_wms_page(pages: list[Any], require_authenticated: bool = False) -> Any | None:
    """Choose a live authenticated WMS tab, not a closed SSO popup left in the list."""
    live: list[Any] = []
    for candidate in pages:
        try:
            if candidate.is_closed():
                continue
        except Exception:
            pass
        live.append(candidate)

    authenticated = [candidate for candidate in live if _page_is_authenticated(candidate)]
    if authenticated:
        dashboard = [candidate for candidate in authenticated if _is_dashboard_url(candidate.url)]
        return (dashboard or authenticated)[-1]
    if require_authenticated:
        return None
    return live[-1] if live else None
'''
    replace_once(reader_path, old_auth, new_auth)
    replace_once(
        reader_path,
        '            self.profile_dir.mkdir(parents=True, exist_ok=True)\n',
        '            # Use a dedicated Chrome profile; do not reuse an Edge profile.\n'
        '            self.profile_dir = self.profile_dir.parent / "TemuWMS_Chrome_Profile"\n'
        '            self.profile_dir.mkdir(parents=True, exist_ok=True)\n',
    )
    replace_once(
        reader_path,
        '                        context = p.chromium.launch_persistent_context(channel="msedge", **launch_options)\n',
        '                        context = p.chromium.launch_persistent_context(channel="chrome", ignore_default_args=["--no-sandbox"], **launch_options)\n',
    )
    replace_once(
        reader_path,
        '                            "Не удалось запустить Microsoft Edge. Проверь, что Edge установлен и не занят другим процессом. "\n',
        '                            "Не удалось запустить Google Chrome. Проверь, что Chrome установлен и не занят другим процессом. "\n',
    )

    replace_once(
        reader_path,
        '                page.wait_for_timeout(1200 * (2 ** attempt))',
        '                page.wait_for_timeout(800 * (2 ** attempt))',
    )
    replace_once(
        reader_path,
        '        page.wait_for_timeout(1800)\n        return result',
        '        page.wait_for_timeout(900)\n        return result',
    )

    replace_once(
        reader_path,
        '''                            pages.append(page)
                            page.on("response", on_response)
                            page.on("framenavigated", lambda frame: self._on_navigation(frame, page))
''',
        '''                            pages.append(page)
                            page.on("response", on_response)
                            page.on("framenavigated", lambda frame: self._on_navigation(frame, page))
                            page.on("close", lambda closed=page: pages.remove(closed) if closed in pages else None)
''',
    )
    replace_once(
        reader_path,
        '''                        page = pages[-1] if pages else context.new_page()
                        if not pages:
                            attach_page(page)

                        if not page.url or page.url == "about:blank":
''',
        '''                        page = _select_wms_page(pages)
                        if page is None:
                            page = context.new_page()
                            attach_page(page)

                        if not page.url or page.url == "about:blank":
''',
    )
    replace_once(
        reader_path,
        '''                        authenticated_at_start = _page_is_authenticated(page)
                        self._emit("ready", url=page.url, headless=mode, authenticated=authenticated_at_start)
''',
        '''                        # Retry transient WMS capacity errors before checking the saved session.
                        if _is_system_busy(page):
                            self._emit("warning", message="WMS временно занята. Повторяю загрузку страницы…")
                            if not _recover_system_busy(page):
                                self._emit("warning", message="WMS всё ещё занята после нескольких попыток. Проверь позже или нажми «Обновить».")

                        # A persisted Chrome session may finish its SSO redirect after
                        # DOMContentLoaded. Give it a short grace period before showing login.
                        authenticated_page = _select_wms_page(pages, require_authenticated=True)
                        if mode and authenticated_page is None:
                            for _ in range(24):
                                if self.stop_event.is_set():
                                    break
                                page.wait_for_timeout(500)
                                authenticated_page = _select_wms_page(pages, require_authenticated=True)
                                if authenticated_page is not None:
                                    break
                        authenticated_at_start = authenticated_page is not None
                        if authenticated_page is not None:
                            page = authenticated_page
                        self._emit("ready", url=page.url, headless=mode, authenticated=authenticated_at_start)
''',
    )

    replace_once(
        reader_path,
        '''                                    if not mode and not candidate_sent and pages:
                                        try:
                                            current_url = pages[-1].url
                                            if _page_is_authenticated(pages[-1]):
                                                candidate_sent = True
                                                self._emit("auth_candidate", url=current_url)
                                        except Exception:
                                            pass
''',
        '''                                    if not mode and not candidate_sent:
                                        authenticated_page = _select_wms_page(pages, require_authenticated=True)
                                        if authenticated_page is not None:
                                            candidate_sent = True
                                            self._emit("auth_candidate", url=authenticated_page.url)
''',
    )
    replace_once(
        reader_path,
        '''                                            current = pages[-1] if pages else page
                                            current.goto(target, wait_until="domcontentloaded", timeout=60000)
                                            self._emit("navigation", url=current.url)
''',
        '''                                            current = _select_wms_page(pages) or page
                                            try:
                                                current.bring_to_front()
                                            except Exception:
                                                pass
                                            current.goto(target, wait_until="domcontentloaded", timeout=60000)
                                            self._emit("navigation", url=current.url)
''',
    )
    replace_once(
        reader_path,
        '''                                current = pages[-1] if pages else page
                                try:
                                    if urlparse(current.url).hostname != ALLOWED_HOST:
                                        if mode:
                                            self._emit("auth_required", message="Сессия WMS перенаправлена на страницу повторного входа.")
                                            transition = False
                                            break
                                        self._emit("warning", message="Открой корпоративную WMS перед чтением.")
                                        continue
                                    with self._json_lock:
''',
        '''                                current = _select_wms_page(pages, require_authenticated=True)
                                if current is None:
                                    if mode:
                                        self._emit("auth_required", message="Сессия WMS истекла. Требуется повторный вход.")
                                        transition = False
                                        break
                                    candidate_sent = False
                                    self._emit("auth_wait", message="Ожидаю завершения корпоративного входа в WMS…")
                                    continue
                                if _is_system_busy(current):
                                    self._emit("warning", message="Сервер WMS временно занят. Повторяю чтение после паузы…")
                                    if not _recover_system_busy(current):
                                        self._emit("warning", message="WMS всё ещё недоступна. Последние сохранённые данные не удалены; попробую ещё раз.")
                                        continue
                                try:
                                    if urlparse(current.url).hostname != ALLOWED_HOST:
                                        if mode:
                                            self._emit("auth_required", message="Сессия WMS перенаправлена на страницу повторного входа.")
                                            transition = False
                                            break
                                        candidate_sent = False
                                        self._emit("auth_wait", message="Ожидаю возврата из корпоративной авторизации…")
                                        continue
                                    with self._json_lock:
''',
    )
    # Keep one Chrome process for login and reading. Match the transition block
    # structurally because the verified source archive can vary in whitespace.
    reader_source = reader_path.read_text(encoding="utf-8")
    transition_pattern = re.compile(
        r"(?ms)^(?P<indent>[ \t]*)if not mode and authenticated:\n"
        r"(?P<body>.*?)(?=^(?P=indent)if mode and not authenticated:)"
    )
    transition_match = transition_pattern.search(reader_source)
    if not transition_match:
        raise SystemExit("Could not locate the authenticated Chrome transition block")
    indent = transition_match.group("indent")
    single_browser_block = (
        f"{indent}if not mode and authenticated:\\n"
        f"{indent}    # Keep the existing authenticated Chrome context; do not relaunch.\\n"
        f"{indent}    # Stay in the worker command loop for the next capture.\\n"
        f"{indent}    continue\\n"
    )
    reader_source = (
        reader_source[:transition_match.start()]
        + single_browser_block
        + reader_source[transition_match.end():]
    )
    reader_path.write_text(reader_source, encoding="utf-8")

    replace_once(
        reader_path,
        '''            if not self.headless and not _is_login_url(url):
                self._emit("auth_candidate", url=url)
''',
        '',
    )

    replace_once(
        app_path,
        '''        if self.worker.thread and self.worker.thread.is_alive():
            if self.connected:
                self.capture_now()
            else:
                self.message_var.set(self._t("connecting"))
            return
''',
        '''        if self.worker.thread and self.worker.thread.is_alive():
            if self.connected and self.session_valid:
                self.capture_now()
            elif self.connected:
                self.session_valid = False
                self.worker.start(self.config.get("login_url", DEFAULT_LOGIN_URL), headless=False)
                self._set_status(self._t("sign_in"), PALETTE["yellow_fg"])
                self.message_var.set(self._t("login"))
            else:
                self.message_var.set(self._t("connecting"))
            return
''',
    )
    replace_once(
        app_path,
        '''            elif event.kind == "navigation":
                # Navigation text is intentionally not exposed in the main UI.
                pass
''',
        '''            elif event.kind == "auth_wait":
                self.session_valid = False
                self.capture_pending = False
                self.refresh_button.configure(state="normal")
                self._set_status(self._t("sign_in"), PALETTE["yellow_fg"])
                self.message_var.set(str(data.get("message", self._t("login")))[:240])
            elif event.kind == "navigation":
                # Navigation text is intentionally not exposed in the main UI.
                pass
''',
    )

    replace_once(
        test_path,
        '        self.assertEqual(page.waits, [1200, 2400])',
        '        self.assertEqual(page.waits, [800, 1600])',
    )
    replace_once(
        test_path,
        'from wms_reader import DEFAULT_LOGIN_URL, DEFAULT_DASHBOARD_URL, WMSBrowserWorker, _is_login_url, _page_is_authenticated',
        'from wms_reader import DEFAULT_LOGIN_URL, DEFAULT_DASHBOARD_URL, WMSBrowserWorker, _is_login_url, _page_is_authenticated, _select_wms_page',
    )
    test_append = '''

class WmsPageSelectionTests(unittest.TestCase):
    class FakePage:
        def __init__(self, url, authenticated=True, closed=False, fail=False):
            self.url = url
            self.authenticated = authenticated
            self.closed = closed
            self.fail = fail

        def is_closed(self):
            return self.closed

        def evaluate(self, _script):
            if self.fail:
                raise RuntimeError("document is not available")
            return not self.authenticated

        def bring_to_front(self):
            pass

    def test_external_page_is_not_mistaken_for_authenticated_wms(self):
        page = self.FakePage("https://example.com/", authenticated=True)
        self.assertFalse(_page_is_authenticated(page))
        self.assertIsNone(_select_wms_page([page], require_authenticated=True))

    def test_selects_live_dashboard_instead_of_closed_sso_popup(self):
        dashboard = self.FakePage(DEFAULT_DASHBOARD_URL, authenticated=True)
        popup = self.FakePage("https://login.example.com/sso", authenticated=False, closed=True)
        self.assertIs(_select_wms_page([dashboard, popup], require_authenticated=True), dashboard)

    def test_prefers_dashboard_to_newer_login_tab(self):
        dashboard = self.FakePage(DEFAULT_DASHBOARD_URL, authenticated=True)
        login = self.FakePage(DEFAULT_LOGIN_URL, authenticated=False)
        self.assertIs(_select_wms_page([dashboard, login], require_authenticated=True), dashboard)

    def test_waits_when_only_sso_page_is_open(self):
        login = self.FakePage("https://login.example.com/sso", authenticated=False)
        self.assertIsNone(_select_wms_page([login], require_authenticated=True))

    def test_document_error_is_not_treated_as_authenticated(self):
        page = self.FakePage(DEFAULT_DASHBOARD_URL, fail=True)
        self.assertFalse(_page_is_authenticated(page))
        self.assertIsNone(_select_wms_page([page], require_authenticated=True))

    def test_selects_latest_live_login_page_when_auth_is_not_required(self):
        old = self.FakePage(DEFAULT_LOGIN_URL, authenticated=False)
        current = self.FakePage("https://login.example.com/sso", authenticated=False)
        closed = self.FakePage("about:blank", authenticated=False, closed=True)
        self.assertIs(_select_wms_page([old, current, closed]), current)


if __name__ == "__main__":
    unittest.main()
'''
    with test_path.open("a", encoding="utf-8") as stream:
        stream.write(test_append)

    patched_reader = reader_path.read_text(encoding="utf-8")
    if 'launch_persistent_context(channel="chrome"' not in patched_reader or 'channel="msedge"' in patched_reader:
        raise SystemExit("Chrome browser switch could not be verified in wms_reader.py")
    if 'ignore_default_args=["--no-sandbox"]' not in patched_reader:
        raise SystemExit("Chrome sandbox flag override could not be verified")
    if "TemuWMS_Chrome_Profile" not in patched_reader:
        raise SystemExit("Dedicated Chrome profile could not be verified")
    if "Close the visible login browser and reopen the same profile hidden" in patched_reader:
        raise SystemExit("Unexpected second-browser login transition remains")
    if "Keep the existing authenticated Chrome context; do not relaunch." not in patched_reader:
        raise SystemExit("Single-browser login flow could not be verified")
    patched_transition = transition_pattern.search(patched_reader)
    if (
        not patched_transition
        or "continue" not in patched_transition.group("body")
        or "transition = False" in patched_transition.group("body")
    ):
        raise SystemExit("Authenticated Chrome context would still be closed after capture")

    print("Temu WMS auth optimization patch applied: one persistent Google Chrome context.")


if __name__ == "__main__":
    main()
