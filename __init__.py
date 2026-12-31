"""Anki add-on entry point: gives the selected notes a voice, offline."""
import re

from .kanti_anki import DEFAULT_SEED, KantiAnkiEngine, KantiEmptyTextError

_ENGINE = None
_KANTI_TAG_RE = re.compile(r"\s*\[sound:kanti_[0-9a-f]+\.wav\]")


def _get_engine():
    global _ENGINE
    if _ENGINE is None:
        _ENGINE = KantiAnkiEngine()
    return _ENGINE


def add_audio(col, note_ids, config, on_progress=lambda done, total: True):
    """Make the audio and save it in the notes as one step that Undo takes back.

    Returns (changes, number done, number with no text). An on_progress that
    returns False stops early and keeps what is done.
    """
    src_name = config.get("source_field", "Front")
    dst_name = config.get("target_field", "Audio")
    seed = int(config.get("seed", DEFAULT_SEED))
    engine = _get_engine()
    undo = col.add_custom_undo_entry("Kanti Tiny audio")
    changed, empty = [], 0
    for i, nid in enumerate(note_ids):
        if not on_progress(i, len(note_ids)):
            break
        note = col.get_note(nid)
        # Other note types have other names, so fall back to their first field.
        src = src_name if src_name in note else note.keys()[0]
        text = _KANTI_TAG_RE.sub("", note[src]).rstrip()
        try:
            name, wav = engine.card_audio(text, seed)
        except KantiEmptyTextError:
            empty += 1
            continue
        tag = f"[sound:{col.media.write_data(name, wav)}]"
        if dst_name in note and dst_name != src:
            note[dst_name] = f"{_KANTI_TAG_RE.sub('', note[dst_name]).rstrip()} {tag}".strip()
        else:
            note[src] = f"{text} {tag}"
        changed.append(note)
    col.update_notes(changed)
    return col.merge_undo_entries(undo), len(changed), empty


def _run(browser):
    from aqt import mw
    from aqt.operations import CollectionOp
    from aqt.utils import showWarning, tooltip

    note_ids = list(browser.selected_notes())
    if not note_ids:
        tooltip("Select at least one note first.", parent=browser)
        return
    config = mw.addonManager.getConfig(__name__) or {}
    counts = {}

    def progress(done, total):
        mw.taskman.run_on_main(lambda: mw.progress.update(label=f"Making audio: {done} of {total}", value=done, max=total))
        return not mw.progress.want_cancel()

    def op(col):
        changes, counts["done"], counts["empty"] = add_audio(col, note_ids, config, progress)
        return changes

    def success(_changes):
        text = f"Kanti Tiny made audio for {counts['done']} note(s)."
        if counts["empty"]:
            text += f" {counts['empty']} had no text to read."
        tooltip(text, parent=browser)

    def failure(error):
        showWarning(f"Kanti Tiny could not make the audio.\n\n{error}", parent=browser)

    CollectionOp(browser, op).success(success).failure(failure).run_in_background()


def _on_browser_menus_init(browser):
    from aqt.qt import QAction, qconnect

    action = QAction("Generate Kanti Tiny Audio for Selected Notes", browser)
    qconnect(action.triggered, lambda _checked=False: _run(browser))
    browser.form.menuEdit.addAction(action)


try:
    from aqt import gui_hooks
except ImportError:
    pass
else:
    gui_hooks.browser_menus_did_init.append(_on_browser_menus_init)
